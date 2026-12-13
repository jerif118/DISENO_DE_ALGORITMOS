"""Prueba de estabilidad: 30 repeticiones con n = 10^4 y 10^5, más el cruce entre M4 y M1.

No reemplaza la corrida obligatoria (800 tiempos, 5 repeticiones): comprueba si sus conclusiones se
mantienen con más repeticiones y semillas distintas (2032-2061). En cada ronda se barajan las
configuraciones y los métodos, de modo que la carga de fondo se reparta entre todos.
"""
import json
from datetime import datetime
from time import perf_counter_ns, time

import numpy as np
import pandas as pd
import psutil

from cargar_metodos import cargar
from correr import SALIDA
from protocolo import DATOS, REPETICIONES, SEMILLA, es_correcto, generar, valores_k

RONDAS = 30
TAMANOS = (10**4, 10**5)
PROPORCIONES = (.02, .05, .1, .2)          # barrido adicional de k/n, solo D1


def main():
    baraja = np.random.default_rng(SEMILLA)
    todos = ("M1", "M2", "M3", "M4", "M5", "M6")
    casos = [("matriz", n, k, d, todos) for n in TAMANOS for k in valores_k(n) for d in DATOS]
    casos += [("cruce", n, int(p * n), "D1", ("M1", "M4", "M5")) for n in TAMANOS for p in PROPORCIONES]
    metodos = cargar(semilla_pivote=SEMILLA, con_m6=True)
    for _, n, k, d, ms in casos:                                   # calentamiento no contabilizado
        a = generar(n, d, SEMILLA)
        for m in ms:
            metodos[m](a, k)
    proceso, filas, t0 = psutil.Process(), [], time()
    normal = proceso.nice()
    if psutil.WINDOWS:
        proceso.nice(psutil.HIGH_PRIORITY_CLASS)
    psutil.cpu_percent()
    for ronda in range(1, RONDAS + 1):
        semilla = SEMILLA + REPETICIONES + ronda
        metodos, bloque = cargar(semilla_pivote=semilla, con_m6=True), []
        for c in baraja.permutation(len(casos)):
            parte, n, k, d, ms = casos[c]
            a = generar(n, d, semilla)
            original = a.copy()
            for orden, i in enumerate(baraja.permutation(len(ms)), 1):
                f = metodos[ms[i]]
                t = perf_counter_ns()
                b = f(a, k)
                ns = perf_counter_ns() - t
                bloque.append({"parte": parte, "metodo": ms[i], "n": n, "k": k, "datos": d, "rep": ronda,
                               "semilla": semilla, "orden_en_rep": orden, "tiempo_ms": ns / 1e6,
                               "correcto": es_correcto(a, original, k, b)})
        carga = psutil.cpu_percent()
        filas += [{**f, "carga_cpu_pct": carga} for f in bloque]
        print(f"ronda {ronda}/{RONDAS}: carga {carga:.0f} %", flush=True)
    proceso.nice(normal)
    t = pd.DataFrame(filas).sort_values(["parte", "metodo", "n", "k", "datos", "rep"], ignore_index=True)
    esperado = RONDAS * sum(len(c[4]) for c in casos)
    assert len(t) == esperado and t.correcto.all(), "verificación fallida"
    t.to_csv(SALIDA / "estabilidad.csv", index=False)
    info = {"fecha": datetime.now().isoformat(timespec="seconds"), "rondas": RONDAS, "mediciones": len(t),
            "semillas": [SEMILLA + REPETICIONES + 1, SEMILLA + REPETICIONES + RONDAS],
            "carga_cpu_media_pct": round(t.drop_duplicates("rep").carga_cpu_pct.mean(), 1),
            "duracion_s": round(time() - t0, 1)}
    (SALIDA / "estabilidad_entorno.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    print(info)


if __name__ == "__main__":
    main()
