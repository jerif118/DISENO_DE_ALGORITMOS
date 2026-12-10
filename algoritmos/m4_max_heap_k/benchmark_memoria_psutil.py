"""Benchmark de memoria con psutil en procesos independientes (protocolo Sección 5.1).

Uso para M4 (24 mediciones: n in {10^4, 10^5}, k in {10, 0.5n}, D1 y D4, 3 reps):
    python benchmark_memoria_psutil.py --metodos m4 --salida resultados/memoria.csv

Uso grupal completo (120 mediciones: M1..M5 x 24):
    python benchmark_memoria_psutil.py --metodos m1 m2 m3 m4 m5 --salida resultados/memoria_120.csv
"""

from __future__ import annotations

import argparse
import gc
import json
import random
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
import psutil

SEMILLA_BASE = 2026
MIB = 1024 * 1024
INTERVALO_MUESTREO_S = 0.001  # 1 ms

REPO_ROOT = Path(__file__).resolve().parents[2]
ALGORITMOS_DIR = REPO_ROOT / "algoritmos"


def generar_entrada(n: int, tipo: str, rng: np.random.Generator) -> np.ndarray:
    """Genera las entradas D1–D4 del protocolo."""
    if tipo == "D1":
        return rng.permutation(n).astype(np.int64)
    if tipo == "D2":
        return np.arange(n, dtype=np.int64)
    if tipo == "D3":
        return np.arange(n - 1, -1, -1, dtype=np.int64)
    if tipo == "D4":
        return rng.integers(0, 100, n).astype(np.int64)
    raise ValueError(f"Tipo de entrada desconocido: {tipo}")


def semilla_instancia(n: int, datos: str, repeticion: int) -> int:
    """Semilla determinista y común para todos los métodos en (n, datos, repeticion)."""
    mapa_datos = {"D1": 1, "D2": 2, "D3": 3, "D4": 4}
    return SEMILLA_BASE * 1_000_000 + n * 10 + mapa_datos[datos] * 100 + repeticion


def _cargar_desde_notebook(nb_path: Path, nombre_funcion: str) -> Callable[[np.ndarray, int], np.ndarray]:
    """Extrae y evalúa la función desde el notebook de un compañero si está implementada."""
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    ns: dict[str, object] = {"np": np, "pd": pd}
    for cell in nb.get("cells", []):
        if cell.get("cell_type") != "code":
            continue
        src = "".join(cell.get("source", []))
        if f"def {nombre_funcion}" in src or "import " in src:
            # Evitar ejecutar bloques de verificación o benchmarks del notebook.
            if "verificar(" in src or "to_csv(" in src or "casos =" in src:
                continue
            exec(src, ns)
    fn = ns.get(nombre_funcion)
    if not callable(fn):
        raise RuntimeError(f"No se encontró `{nombre_funcion}` en {nb_path}.")
    return fn  # type: ignore[return-value]


def obtener_metodo(codigo: str) -> tuple[str, Callable[[np.ndarray, int], np.ndarray]]:
    """Devuelve (etiqueta, funcion) para m1..m6."""
    codigo = codigo.lower()
    if codigo == "m1":
        def m1_sorted(a: np.ndarray, k: int) -> np.ndarray:
            return np.asarray(sorted(a.tolist())[:k], dtype=np.int64)
        return "M1. Ordenamiento completo", m1_sorted

    if codigo == "m2":
        fn = _cargar_desde_notebook(ALGORITMOS_DIR / "m2_quickselect" / "m2_quickselect.ipynb", "m2_quickselect")
        return "M2. QuickSelect aleatorizado", fn

    if codigo == "m3":
        fn = _cargar_desde_notebook(ALGORITMOS_DIR / "m3_min_heap" / "m3_min_heap.ipynb", "m3_min_heap")
        return "M3. Min-Heap parcial", fn

    if codigo == "m4":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from m4_max_heap_k import m4_max_heap_k
        return "M4. Max-Heap de tamaño k", m4_max_heap_k

    if codigo == "m5":
        def m5_pandas(a: np.ndarray, k: int) -> np.ndarray:
            s = pd.Series(a)
            return s.nsmallest(k, keep="first").to_numpy(copy=True)
        return "M5. Pandas", m5_pandas

    if codigo == "m6":
        def m6_numpy_partition(a: np.ndarray, k: int) -> np.ndarray:
            b = np.partition(a, k - 1)[:k].copy()
            b.sort()
            return np.asarray(b, dtype=np.int64)
        return "M6. numpy.partition", m6_numpy_partition

    raise ValueError(f"Método no reconocido: {codigo}")


def medir_en_proceso_actual(
    codigo_metodo: str,
    n: int,
    k: int,
    datos: str,
    semilla: int,
    intervalo_s: float = INTERVALO_MUESTREO_S,
) -> dict[str, object]:
    """Ejecuta una medición única de RSS dentro de un proceso recién iniciado."""
    etiqueta, fn = obtener_metodo(codigo_metodo)
    rng = np.random.default_rng(semilla)
    a = generar_entrada(n, datos, rng)
    original = a.copy()

    proc = psutil.Process()
    gc.collect()

    m0 = proc.memory_info().rss
    muestras = [m0]
    detener = threading.Event()

    def muestrear() -> None:
        while not detener.is_set():
            muestras.append(proc.memory_info().rss)
            detener.wait(intervalo_s)

    hilo = threading.Thread(target=muestrear, daemon=True)
    hilo.start()
    try:
        b = fn(a, k)
        # Muestrear con el resultado `b` aún vivo en memoria.
        muestras.append(proc.memory_info().rss)
    finally:
        detener.set()
        hilo.join(timeout=1.0)

    mpico = max(muestras)
    delta_bytes = max(0, mpico - m0)
    delta_mib = delta_bytes / MIB

    # Validación fuera de la ventana de medición de memoria.
    esperado = np.sort(original)[:k]
    correcto = bool(
        isinstance(b, np.ndarray)
        and b.dtype == np.int64
        and b.shape == (k,)
        and np.array_equal(b, esperado)
        and np.array_equal(a, original)
    )

    return {
        "metodo_id": codigo_metodo,
        "metodo": etiqueta,
        "n": n,
        "k": k,
        "datos": datos,
        "semilla": semilla,
        "m0_bytes": int(m0),
        "mpico_bytes": int(mpico),
        "delta_bytes": int(delta_bytes),
        "delta_mib": round(delta_mib, 6),
        "muestras": len(muestras),
        "intervalo_ms": round(intervalo_s * 1000.0, 3),
        "correcto": correcto,
    }


def ejecutar_benchmark_memoria(
    metodos: list[str],
    tamanos: tuple[int, ...] = (10_000, 100_000),
    distribuciones: tuple[str, ...] = ("D1", "D4"),
    repeticiones: int = 3,
    intervalo_s: float = INTERVALO_MUESTREO_S,
    alternar_orden: bool = True,
) -> pd.DataFrame:
    """Lanza un subproceso independiente por cada ejecución de memoria."""
    tareas: list[tuple[str, int, int, str, int, int]] = []
    for n in tamanos:
        ks = sorted({10, n // 2})
        for k in ks:
            for datos in distribuciones:
                for rep in range(1, repeticiones + 1):
                    sem = semilla_instancia(n, datos, rep)
                    orden_metodos = list(metodos)
                    if alternar_orden and len(orden_metodos) > 1:
                        random.Random(sem + k).shuffle(orden_metodos)
                    for m in orden_metodos:
                        tareas.append((m, n, k, datos, rep, sem))

    filas: list[dict[str, object]] = []
    script_path = str(Path(__file__).resolve())

    for idx, (m, n, k, datos, rep, sem) in enumerate(tareas, start=1):
        cmd = [
            sys.executable,
            script_path,
            "--worker",
            "--metodo", m,
            "--n", str(n),
            "--k", str(k),
            "--datos", datos,
            "--semilla", str(sem),
            "--intervalo", str(intervalo_s),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            err = res.stderr.strip() or res.stdout.strip()
            filas.append({
                "metodo_id": m,
                "metodo": m.upper(),
                "n": n,
                "k": k,
                "datos": datos,
                "repeticion": rep,
                "semilla": sem,
                "m0_bytes": None,
                "mpico_bytes": None,
                "delta_bytes": None,
                "delta_mib": None,
                "muestras": 0,
                "intervalo_ms": round(intervalo_s * 1000.0, 3),
                "correcto": False,
                "error": err.splitlines()[-1] if err else "Error desconocido",
            })
            continue

        registro = json.loads(res.stdout.strip().splitlines()[-1])
        registro["repeticion"] = rep
        registro["error"] = ""
        filas.append(registro)

    cols = [
        "metodo_id", "metodo", "n", "k", "datos", "repeticion", "semilla",
        "m0_bytes", "mpico_bytes", "delta_bytes", "delta_mib",
        "muestras", "intervalo_ms", "correcto", "error",
    ]
    return pd.DataFrame(filas)[cols]


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark de memoria aislado con psutil.")
    parser.add_argument("--worker", action="store_true", help="Modo interno de proceso único.")
    parser.add_argument("--metodo", type=str, help="Código de método para --worker (m1..m6).")
    parser.add_argument("--n", type=int, help="Tamaño n para --worker.")
    parser.add_argument("--k", type=int, help="Valor k para --worker.")
    parser.add_argument("--datos", type=str, help="Distribución D1..D4 para --worker.")
    parser.add_argument("--semilla", type=int, help="Semilla para --worker.")
    parser.add_argument("--intervalo", type=float, default=INTERVALO_MUESTREO_S, help="Intervalo en segundos.")
    parser.add_argument(
        "--metodos",
        nargs="+",
        default=["m4"],
        help="Lista de métodos a medir (ej. m4 o m1 m2 m3 m4 m5).",
    )
    parser.add_argument(
        "--salida",
        type=Path,
        default=Path(__file__).resolve().parent / "resultados" / "memoria.csv",
        help="Ruta del archivo CSV de salida.",
    )
    args = parser.parse_args()

    if args.worker:
        resultado = medir_en_proceso_actual(
            codigo_metodo=args.metodo,
            n=args.n,
            k=args.k,
            datos=args.datos,
            semilla=args.semilla,
            intervalo_s=args.intervalo,
        )
        print(json.dumps(resultado))
        return

    df = ejecutar_benchmark_memoria(metodos=args.metodos, intervalo_s=args.intervalo)
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.salida, index=False)
    ok_count = int(df["correcto"].sum())
    print(f"Guardado {args.salida} ({len(df)} mediciones, {ok_count}/{len(df)} válidas).")


if __name__ == "__main__":
    main()
