"""Matriz y mediciones de extremo a extremo para los métodos Top-k."""

import json
import multiprocessing as mp
import platform
import subprocess
from time import monotonic, perf_counter_ns

import numpy as np
import pandas as pd
import psutil

SEMILLA = 2026
TAMANOS = (1_000, 10_000, 100_000)
PATRONES = ("D1", "D2", "D3", "D4")
TAMANOS_MEMORIA = (10_000, 100_000)
PATRONES_MEMORIA = ("D1", "D4")
REPETICIONES_TIEMPO = 5
REPETICIONES_MEMORIA = 3
INTERVALO_RSS_S = 0.001
MIB = 2**20
TIEMPO_LIMITE_S = 60


def _modelo_cpu():
    if platform.system() == "Darwin":
        try:
            salida = subprocess.check_output(
                ["system_profiler", "-json", "SPHardwareDataType"],
                stderr=subprocess.DEVNULL, timeout=20,
            )
            hardware = json.loads(salida)["SPHardwareDataType"][0]
            return hardware.get("chip_type") or hardware["cpu_type"]
        except (OSError, subprocess.SubprocessError, ValueError, KeyError, IndexError):
            pass
    return platform.processor() or platform.machine()


def entorno(metodos):
    return {
        "cpu": _modelo_cpu(),
        "arquitectura": platform.machine(),
        "ram_bytes": psutil.virtual_memory().total,
        "sistema": platform.platform(),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "pandas_copy_on_write": pd.options.mode.copy_on_write,
        "psutil": psutil.__version__,
        "metodos": list(metodos),
        "semilla_base": SEMILLA,
        "semilla_orden_metodos": SEMILLA,
        "n_tiempo": TAMANOS,
        "n_memoria": TAMANOS_MEMORIA,
        "repeticiones_tiempo": REPETICIONES_TIEMPO,
        "repeticiones_memoria": REPETICIONES_MEMORIA,
        "intervalo_rss_ms": INTERVALO_RSS_S * 1000,
    }


def generar(n, datos, semilla):
    """La misma pareja (n, datos) y semilla reproduce la misma entrada."""
    rng = np.random.default_rng(semilla)
    if datos == "D1":
        return rng.permutation(n).astype(np.int64, copy=False)
    if datos == "D2":
        return np.arange(n, dtype=np.int64)
    if datos == "D3":
        return np.arange(n - 1, -1, -1, dtype=np.int64)
    if datos == "D4":
        return rng.integers(0, 100, n, dtype=np.int64)
    raise ValueError(f"Patrón desconocido: {datos}")


def valores_k(n):
    return sorted({10, max(1, n // 100), n // 2})


def validar(a, original, k, salida):
    if not isinstance(salida, np.ndarray) or salida.dtype != np.int64 or salida.shape != (k,):
        raise AssertionError("La salida debe ser un ndarray int64 de forma (k,).")
    if not np.array_equal(a, original):
        raise AssertionError("El método modificó la entrada.")
    if not np.array_equal(salida, np.sort(original)[:k]):
        raise AssertionError("La salida difiere de los k menores del oráculo.")
    if np.shares_memory(a, salida):
        raise AssertionError("La salida debe ser independiente de la entrada.")


def _identificadores(n, k, datos, repeticion, metodo):
    return {
        "metodo": metodo,
        "n": n,
        "k": k,
        "datos": datos,
        "repeticion": repeticion,
        "semilla": SEMILLA + repeticion - 1,
    }


def medir_tiempo(metodos):
    orden = np.random.default_rng(SEMILLA)
    nombres = list(metodos)
    filas = []
    for n in TAMANOS:
        for datos in PATRONES:
            calentamiento = generar(n, datos, SEMILLA)
            for k in valores_k(n):
                for funcion in metodos.values():
                    funcion(calentamiento.copy(), k)
            for repeticion in range(1, REPETICIONES_TIEMPO + 1):
                a = generar(n, datos, SEMILLA + repeticion - 1)
                original = a.copy()
                for k in valores_k(n):
                    for turno, indice in enumerate(orden.permutation(len(nombres)), 1):
                        metodo = nombres[indice]
                        funcion = metodos[metodo]
                        inicio = perf_counter_ns()
                        salida = funcion(a, k)
                        tiempo_ms = (perf_counter_ns() - inicio) / 1e6
                        validar(a, original, k, salida)
                        del salida
                        filas.append({
                            **_identificadores(n, k, datos, repeticion, metodo),
                            "orden_metodo": turno,
                            "tiempo_ms": tiempo_ms,
                            "correcto": True,
                        })
    return pd.DataFrame(filas)


def _proceso_memoria(funcion, n, k, datos, semilla, comandos, estado):
    with comandos, estado:
        a = generar(n, datos, semilla)
        estado.send_bytes(b"listo")
        comandos.recv_bytes()
        salida = funcion(a, k)
        estado.send_bytes(b"terminado")
        comandos.recv_bytes()  # Conserva viva la salida hasta la última lectura del RSS.
        validar(a, generar(n, datos, semilla), k, salida)


def _rss_en_proceso_nuevo(funcion, n, k, datos, semilla):
    contexto = mp.get_context("spawn")
    comandos_hijo, comandos_padre = contexto.Pipe(duplex=False)
    estado_padre, estado_hijo = contexto.Pipe(duplex=False)
    proceso = contexto.Process(
        target=_proceso_memoria,
        args=(funcion, n, k, datos, semilla, comandos_hijo, estado_hijo),
    )
    with comandos_hijo, comandos_padre, estado_padre, estado_hijo:
        proceso.start()
        comandos_hijo.close()
        estado_hijo.close()
        try:
            if not estado_padre.poll(TIEMPO_LIMITE_S):
                raise TimeoutError("El proceso de memoria no generó la entrada a tiempo.")
            estado_padre.recv_bytes()
            monitor = psutil.Process(proceso.pid)
            inicial = pico = monitor.memory_info().rss
            comandos_padre.send_bytes(b"medir")
            limite = monotonic() + TIEMPO_LIMITE_S
            muestras = 0
            while not estado_padre.poll(INTERVALO_RSS_S):
                pico = max(pico, monitor.memory_info().rss)
                muestras += 1
                if monotonic() > limite:
                    raise TimeoutError("El método excedió el tiempo límite de medición RSS.")
            estado_padre.recv_bytes()
            pico = max(pico, monitor.memory_info().rss)
            comandos_padre.send_bytes(b"validar")
            proceso.join(TIEMPO_LIMITE_S)
            if proceso.exitcode != 0:
                raise RuntimeError(f"El proceso de memoria terminó con código {proceso.exitcode}.")
            return inicial, pico, muestras
        except EOFError as error:
            raise RuntimeError("El proceso de memoria se cerró durante la medición.") from error
        finally:
            if proceso.is_alive():
                proceso.kill()
            proceso.join()
            proceso.close()


def medir_memoria(metodos):
    orden = np.random.default_rng(SEMILLA)
    nombres = list(metodos)
    filas = []
    for n in TAMANOS_MEMORIA:
        for k in (10, n // 2):
            for datos in PATRONES_MEMORIA:
                for repeticion in range(1, REPETICIONES_MEMORIA + 1):
                    for indice in orden.permutation(len(nombres)):
                        metodo = nombres[indice]
                        fila = _identificadores(n, k, datos, repeticion, metodo)
                        inicial, pico, muestras = _rss_en_proceso_nuevo(
                            metodos[metodo], n, k, datos, fila["semilla"],
                        )
                        filas.append({
                            **fila,
                            "rss_inicial_bytes": inicial,
                            "rss_pico_bytes": pico,
                            "delta_rss_mib": max(0, pico - inicial) / MIB,
                            "muestras_durante": muestras,
                            "correcto": True,
                        })
    return pd.DataFrame(filas)
