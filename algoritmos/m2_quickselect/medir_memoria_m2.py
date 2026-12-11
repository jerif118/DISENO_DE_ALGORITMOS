"""Mide el pico de RSS de UNA ejecución de M2 en un proceso independiente."""
import gc, json, sys, threading, time

import numpy as np
import psutil

from m2_impl import m2_quickselect, generar

n, k, datos, rep, semilla_base = sys.argv[1:6]
n, k, rep, semilla_base = int(n), int(k), int(rep), int(semilla_base)

a = generar(n, datos, np.random.default_rng(semilla_base + rep))   # entrada creada ANTES de medir
proceso = psutil.Process()
gc.collect()

pico, activo, INTERVALO_S = 0, True, 0.001

def muestrear():
    global pico
    while activo:
        pico = max(pico, proceso.memory_info().rss)
        time.sleep(INTERVALO_S)

m0 = proceso.memory_info().rss
hilo = threading.Thread(target=muestrear, daemon=True)
hilo.start()

resultado = m2_quickselect(a, k, semilla=rep)    # el resultado sigue vivo
pico = max(pico, proceso.memory_info().rss)
activo = False
hilo.join()

print(json.dumps({"metodo": "M2", "n": n, "k": k, "datos": datos, "rep": rep,
                  "m0_mib": m0 / 2**20, "pico_mib": pico / 2**20,
                  "delta_mib": max(0, pico - m0) / 2**20,
                  "intervalo_ms": INTERVALO_S * 1000, "k_devueltos": len(resultado)}))
