"""Corrida definitiva: tiempo (800 de M1-M5 + 160 de M6) y después memoria (120 + 24)."""
import json
import platform
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import psutil

from protocolo import REPETICIONES, SEMILLA, medir_tiempo

SALIDA = Path(__file__).resolve().parent.parent / "resultados_grupales"
AQUI = Path(__file__).resolve().parent


def cpu():
    if platform.system() == "Windows":
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as c:
            return winreg.QueryValueEx(c, "ProcessorNameString")[0].strip()
    return platform.processor()


def correr_memoria():
    baraja, filas = np.random.default_rng(SEMILLA), []
    for n in (10**4, 10**5):
        for k in (10, n // 2):
            for datos in ("D1", "D4"):
                for rep in (1, 2, 3):
                    for i in baraja.permutation(6):
                        r = subprocess.run([sys.executable, str(AQUI / "medir_memoria.py"), f"M{i + 1}",
                                            str(n), str(k), datos, str(rep)],
                                           capture_output=True, text=True, check=True)
                        filas.append(json.loads(r.stdout))
    return pd.DataFrame(filas).sort_values(["metodo", "n", "k", "datos", "rep"], ignore_index=True)


def main():
    SALIDA.mkdir(exist_ok=True)
    carga = float(np.mean([psutil.cpu_percent(interval=2) for _ in range(5)]))
    if carga >= 30:
        raise SystemExit(f"Carga de CPU de {carga:.0f} %: cierre otros programas.")
    bateria = psutil.sensors_battery()
    info = {"fecha": datetime.now().isoformat(timespec="seconds"), "sistema": platform.platform(), "cpu": cpu(),
            "nucleos_fisicos": psutil.cpu_count(logical=False), "nucleos_logicos": psutil.cpu_count(),
            "ram_gib": round(psutil.virtual_memory().total / 2**30, 2), "python": platform.python_version(),
            "numpy": np.__version__, "pandas": pd.__version__, "psutil": psutil.__version__,
            "semilla": SEMILLA, "semillas_por_repeticion": [SEMILLA + r for r in range(1, REPETICIONES + 1)],
            "carga_cpu_inicial_pct": round(carga, 1), "enchufado": bateria.power_plugged if bateria else None}
    proceso = psutil.Process()
    normal = proceso.nice()
    if psutil.WINDOWS:
        proceso.nice(psutil.HIGH_PRIORITY_CLASS)     # igual para todos los métodos
    t0 = time.time()
    tiempo = medir_tiempo()
    info["duracion_tiempo_s"] = round(time.time() - t0, 1)
    proceso.nice(normal)
    t0 = time.time()
    memoria = correr_memoria()
    info["duracion_memoria_s"] = round(time.time() - t0, 1)
    for nombre, t, esperado in (("tiempo", tiempo, 800), ("memoria", memoria, 120)):
        extra = t.metodo == "M6"
        assert (~extra).sum() == esperado and t.correcto.all(), f"{nombre}: verificación fallida"
        t[~extra].to_csv(SALIDA / f"{nombre}.csv", index=False)
        t[extra].to_csv(SALIDA / f"{nombre}_m6.csv", index=False)
    (SALIDA / "entorno.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
