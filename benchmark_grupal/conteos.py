"""Conteos independientes del hardware, con las mismas entradas y semillas de la corrida de tiempo:
comparaciones de clave de M2 (partición) y reemplazos de raíz de M4."""
from pathlib import Path

import pandas as pd

from cargar_metodos import cargar
from protocolo import DATOS, REPETICIONES, SEMILLA, TAMANOS, generar, valores_k

cargar()   # añade las carpetas de los métodos a sys.path
from m2_impl import m2_quickselect
from m4_max_heap_k import m4_max_heap_k_detalle

filas = []
for n in TAMANOS:
    for datos in DATOS:
        for rep in range(1, REPETICIONES + 1):
            semilla = SEMILLA + rep
            a = generar(n, datos, semilla)
            for k in valores_k(n):
                _, c = m2_quickselect(a, k, semilla=semilla, contar=True)
                _, r = m4_max_heap_k_detalle(a, k)
                filas.append({"n": n, "k": k, "datos": datos, "rep": rep, "semilla": semilla,
                              "comparaciones_m2": c, "reemplazos_m4": r,
                              "esperado_reemplazos_d1": k * sum(1 / i for i in range(k + 1, n + 1))})
t = pd.DataFrame(filas)
t.to_csv(Path(__file__).resolve().parent.parent / "resultados_grupales" / "conteos.csv", index=False)
t["comp_por_n"] = t.comparaciones_m2 / t.n
print(t.groupby(["n", "k", "datos"])[["comp_por_n", "reemplazos_m4", "esperado_reemplazos_d1"]].median().round(2).to_string())
