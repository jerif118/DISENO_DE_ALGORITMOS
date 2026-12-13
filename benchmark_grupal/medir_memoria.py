"""Mide el pico de RSS de UNA ejecución en un proceso independiente y lo imprime como JSON.

Uso: python medir_memoria.py METODO n k DATOS rep

Este proceso lanza otro (--hijo) que carga bibliotecas, crea la entrada y ejecuta el método. Un hilo
de aquí muestrea el RSS del hijo. Se muestrea desde fuera porque `sorted` y Pandas retienen el GIL:
un hilo dentro del mismo proceso no podría tomar muestras mientras trabajan.
"""
import json
import subprocess
import sys
import threading
from time import perf_counter_ns

import psutil

from cargar_metodos import EN_CUADERNO, fuente
from protocolo import SEMILLA, es_correcto, generar

MIB = 2**20


def hijo(metodo, n, k, datos, semilla):
    from cargar_metodos import cargar
    fuentes = json.loads(sys.stdin.readline())
    f = cargar(semilla_pivote=semilla, con_m6=True, fuentes=fuentes)[metodo]
    a = generar(n, datos, semilla)
    print("listo", flush=True)
    sys.stdin.readline()
    b = f(a, k)
    print("terminado", flush=True)
    sys.stdin.readline()                       # el resultado sigue vivo hasta la última lectura
    print(es_correcto(a, generar(n, datos, semilla), k, b), flush=True)


def medir(metodo, n, k, datos, rep):
    semilla = SEMILLA + rep
    p = subprocess.Popen([sys.executable, __file__, "--hijo", metodo, str(n), str(k), datos, str(semilla)],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    p.stdin.write(json.dumps({m: fuente(m) for m in EN_CUADERNO}) + "\n"); p.stdin.flush()
    assert p.stdout.readline().strip() == "listo"
    rss = lambda m=psutil.Process(p.pid): m.memory_info().rss
    m0 = rss()
    estado = {"pico": m0, "muestras": 0}
    fin = threading.Event()

    def muestrear():
        while not fin.is_set():
            estado["pico"] = max(estado["pico"], rss())
            estado["muestras"] += 1

    hilo = threading.Thread(target=muestrear)
    t0 = perf_counter_ns()
    hilo.start()
    p.stdin.write("medir\n"); p.stdin.flush()
    assert p.stdout.readline().strip() == "terminado"
    fin.set(); hilo.join()
    ms = (perf_counter_ns() - t0) / 1e6
    pico = max(estado["pico"], rss())
    correcto = p.communicate("validar\n")[0].strip() == "True"
    return {"metodo": metodo, "n": n, "k": k, "datos": datos, "rep": rep, "semilla": semilla,
            "m0_bytes": m0, "mpico_bytes": pico, "delta_mib": max(0, pico - m0) / MIB,
            "muestras": estado["muestras"], "intervalo_medio_ms": round(ms / max(1, estado["muestras"]), 4),
            "correcto": correcto}


if __name__ == "__main__":
    if sys.argv[1] == "--hijo":
        _, _, m, n, k, d, s = sys.argv
        hijo(m, int(n), int(k), d, int(s))
    else:
        _, m, n, k, d, r = sys.argv
        print(json.dumps(medir(m, int(n), int(k), d, int(r))))
