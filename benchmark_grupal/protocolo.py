"""Protocolo común: entradas D1-D4, valores de k, validación y medición de tiempo."""
from time import perf_counter_ns

import numpy as np
import pandas as pd
import psutil

from cargar_metodos import cargar

SEMILLA = 2026
TAMANOS = (10**3, 10**4, 10**5)
DATOS = ("D1", "D2", "D3", "D4")
REPETICIONES = 5


def generar(n, datos, semilla):
    rng = np.random.default_rng(semilla)
    if datos == "D1": return rng.permutation(n).astype(np.int64, copy=False)   # permutación uniforme
    if datos == "D2": return np.arange(n, dtype=np.int64)               # ordenado
    if datos == "D3": return np.arange(n - 1, -1, -1, dtype=np.int64)   # inverso
    if datos == "D4": return rng.integers(0, 100, n, dtype=np.int64)    # muchos duplicados
    raise ValueError(datos)


def valores_k(n):
    return sorted({10, max(1, n // 100), n // 2})


def es_correcto(a, original, k, b):
    """Compara con un oráculo independiente y comprueba el contrato."""
    return bool(isinstance(b, np.ndarray) and b.dtype == np.int64 and b.shape == (k,)
                and np.array_equal(b, np.sort(original)[:k]) and np.array_equal(a, original)
                and not np.shares_memory(a, b))


def medir_tiempo(tamanos=TAMANOS, avisar=print):
    """Todos los métodos reciben la misma entrada; su orden se baraja en cada repetición."""
    baraja = np.random.default_rng(SEMILLA)
    filas = []
    psutil.cpu_percent()
    for n in tamanos:
        for datos in DATOS:
            for rep in range(1, REPETICIONES + 1):
                semilla = SEMILLA + rep
                a = generar(n, datos, semilla)
                original = a.copy()
                metodos = cargar(semilla_pivote=semilla, con_m6=True)
                nombres = list(metodos)
                bloque = []
                for k in valores_k(n):
                    if rep == 1:                                # calentamiento no contabilizado
                        for f in metodos.values():
                            f(a, k)
                    for orden, i in enumerate(baraja.permutation(len(nombres)), 1):
                        f = metodos[nombres[i]]
                        t0 = perf_counter_ns()
                        b = f(a, k)
                        ns = perf_counter_ns() - t0
                        bloque.append({"metodo": nombres[i], "n": n, "k": k, "datos": datos, "rep": rep,
                                       "semilla": semilla, "orden_en_rep": orden, "tiempo_ns": ns,
                                       "tiempo_ms": ns / 1e6, "correcto": es_correcto(a, original, k, b)})
                carga = psutil.cpu_percent()                    # carga total del equipo en el bloque
                filas += [{**f, "carga_cpu_pct": carga} for f in bloque]
        avisar(f"n = {n:>6}: terminado")
    return pd.DataFrame(filas).sort_values(["metodo", "n", "k", "datos", "rep"], ignore_index=True)
