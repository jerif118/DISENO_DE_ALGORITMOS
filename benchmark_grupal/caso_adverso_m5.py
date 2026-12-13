"""Extensión: entrada adversa [n, 1, 2, ..., n-1] con k = 1 para la partición interna de Pandas.

kth_smallest_c toma como pivote arr[k]; en esta entrada siempre es el máximo del segmento activo,
así que cada pasada descarta un solo elemento. Se compara con una permutación uniforme (D1).
"""
from pathlib import Path
from time import perf_counter_ns

import numpy as np
import pandas as pd

from cargar_metodos import cargar
from protocolo import SEMILLA

filas = []
for n in (10_000, 20_000, 40_000, 80_000):
    adversa = np.concatenate(([n], np.arange(1, n))).astype(np.int64)
    for rep in range(1, 6):
        azar = np.random.default_rng(SEMILLA + rep).permutation(n).astype(np.int64)
        fs = cargar(semilla_pivote=SEMILLA + rep)
        for metodo in ("M2", "M4", "M5"):
            for entrada, a in (("adversa", adversa), ("D1", azar)):
                t0 = perf_counter_ns()
                b = fs[metodo](a, 1)
                ms = (perf_counter_ns() - t0) / 1e6
                assert b[0] == a.min()
                filas.append({"metodo": metodo, "n": n, "k": 1, "entrada": entrada,
                              "rep": rep, "tiempo_ms": ms})
t = pd.DataFrame(filas)
t.to_csv(Path(__file__).resolve().parent.parent / "resultados_grupales" / "caso_adverso_m5.csv", index=False)
print(t.groupby(["metodo", "entrada", "n"]).tiempo_ms.median().unstack().round(2))
