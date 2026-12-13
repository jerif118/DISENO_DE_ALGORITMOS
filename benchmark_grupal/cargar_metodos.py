"""Carga los métodos del grupo desde sus carpetas, sin copiar ni modificar su código.

M1 y M3 están implementados dentro de sus cuadernos: se ejecuta solo la celda que define la función.
"""
import ast
import json
import sys
from functools import partial
from pathlib import Path

import numpy as np

ALGORITMOS = Path(__file__).resolve().parent.parent / "algoritmos"


EN_CUADERNO = {"M1": ("m1_sorted/m1_sorted.ipynb", "m1_sorted"),
               "M3": ("m3_min_heap/m3_min_heap.ipynb", "m3_min_heap")}


def fuente(metodo):
    """Devuelve el texto de la celda del cuaderno que implementa el método."""
    ruta, funcion = ALGORITMOS / EN_CUADERNO[metodo][0], EN_CUADERNO[metodo][1]
    celdas = json.loads(ruta.read_text(encoding="utf-8"))["cells"]
    fuentes = ["".join(c["source"]) for c in celdas if c["cell_type"] == "code"]
    # Solo definiciones de primer nivel: en el cuaderno de M3 hay otra copia dentro de una cadena de texto
    candidatas = [f for f in fuentes if f"def {funcion}(" in f and "NotImplementedError" not in f
                  and any(isinstance(x, ast.FunctionDef) and x.name == funcion for x in ast.parse(f).body)]
    if len(candidatas) != 1:
        raise RuntimeError(f"{ruta.name}: se esperaba una celda con {funcion}, hay {len(candidatas)}")
    return candidatas[0]


def ejecutar(metodo, codigo):
    espacio = {"np": np}
    exec(compile(codigo, EN_CUADERNO[metodo][0], "exec"), espacio)
    return espacio[EN_CUADERNO[metodo][1]]


def cargar(semilla_pivote=None, con_m6=False, fuentes=None):
    """Devuelve {"M1": f, ..., "M5": f}; cada f(a, k) cumple el contrato común.

    `fuentes` evita leer los cuadernos: al medir memoria, los JSON ya liberados dejarían
    páginas reutilizables que ocultarían parte del consumo del método.
    """
    fuentes = fuentes or {m: fuente(m) for m in EN_CUADERNO}
    for carpeta in ("m2_quickselect", "m4_max_heap_k", "m5_pandas", "m6_numpy_partition"):
        ruta = str(ALGORITMOS / carpeta)
        if ruta not in sys.path:
            sys.path.insert(0, ruta)
    from m2_impl import m2_quickselect
    from m4_max_heap_k import m4_max_heap_k
    from m5_pandas import m5_pandas

    metodos = {
        "M1": ejecutar("M1", fuentes["M1"]),
        "M2": partial(m2_quickselect, semilla=semilla_pivote),
        "M3": ejecutar("M3", fuentes["M3"]),
        "M4": m4_max_heap_k,
        "M5": m5_pandas,
    }
    if con_m6:
        from m6_impl import m6_numpy_partition
        metodos["M6"] = m6_numpy_partition
    return metodos
