"""Consolida los CSV de M1-M5 en las figuras y tablas del artículo.

Uso (desde cualquier carpeta):  python latex/generar_figuras.py
Lee algoritmos/m*/resultados/{tiempo,memoria}.csv y escribe
latex/figuras/*.pdf y latex/secciones/tabla_*.tex.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
ALG = RAIZ / "algoritmos"
FIG = RAIZ / "latex" / "figuras"
SEC = RAIZ / "latex" / "secciones"
FIG.mkdir(exist_ok=True)

CARPETAS = {"M1": "m1_sorted", "M2": "m2_quickselect", "M3": "m3_min_heap",
            "M4": "m4_max_heap_k", "M5": "m5_pandas"}
ESTILO = {"M1": ("#4C72B0", "o"), "M2": ("#DD8452", "s"), "M3": ("#55A868", "^"),
          "M4": ("#C44E52", "D"), "M5": ("#8172B3", "v")}

plt.rcParams.update({"font.size": 7, "axes.titlesize": 7, "legend.fontsize": 6,
                     "figure.dpi": 150, "axes.grid": True, "grid.alpha": 0.3})


def cargar(nombre, col_mem=("delta_mib", "delta_rss_mib")):
    partes = []
    for m, c in CARPETAS.items():
        df = pd.read_csv(ALG / c / "resultados" / f"{nombre}.csv")
        df["metodo"] = m
        if nombre == "memoria":
            col = next(x for x in col_mem if x in df.columns)
            df = df.rename(columns={col: "delta_mib"})
        partes.append(df[["metodo", "n", "k", "datos",
                          "tiempo_ms" if nombre == "tiempo" else "delta_mib"]
                         + (["correcto"] if "correcto" in df.columns else [])])
    return pd.concat(partes, ignore_index=True)


t = cargar("tiempo")
mem = cargar("memoria")
assert t["correcto"].all(), "Hay ejecuciones de tiempo incorrectas"
assert set(t["metodo"]) == set(CARPETAS)

res = (t.groupby(["metodo", "n", "k", "datos"])["tiempo_ms"]
       .agg(mediana="median", q1=lambda s: s.quantile(.25), q3=lambda s: s.quantile(.75),
            reps="size").reset_index())
res["ric"] = res["q3"] - res["q1"]
res_m = mem.groupby(["metodo", "n", "k", "datos"])["delta_mib"].median().reset_index()


def linea(ax, g, x):
    for m, gm in g.groupby("metodo"):
        gm = gm.sort_values(x)
        col, mk = ESTILO[m]
        ax.errorbar(gm[x], gm["mediana"], yerr=[gm["mediana"] - gm["q1"], gm["q3"] - gm["mediana"]],
                    color=col, marker=mk, ms=3, lw=1, capsize=2, label=m)


def guardar(fig, nombre):
    fig.tight_layout(pad=0.3)
    fig.savefig(FIG / nombre, bbox_inches="tight")
    plt.close(fig)


# (1) Tiempo frente a n, k = 10, D1 y D4
fig, axs = plt.subplots(1, 2, figsize=(3.5, 1.9), sharey=True)
for ax, d in zip(axs, ["D1", "D4"]):
    linea(ax, res[(res.k == 10) & (res.datos == d)], "n")
    ax.set(xscale="log", yscale="log", title=f"k = 10, {d}", xlabel="n")
axs[0].set_ylabel("Tiempo mediano (ms)")
axs[0].legend(ncol=1, frameon=False)
guardar(fig, "tiempo_vs_n.pdf")

# (2) Tiempo frente a k/n, n = 10^5, D1
fig, ax = plt.subplots(figsize=(3.5, 2.0))
g = res[(res.n == 100_000) & (res.datos == "D1")].copy()
g["kn"] = g["k"] / g["n"]
linea(ax, g, "kn")
ax.set(xscale="log", yscale="log", xlabel="Proporción k/n (n = $10^5$, D1)", ylabel="Tiempo mediano (ms)")
ax.legend(ncol=5, frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0))
guardar(fig, "tiempo_vs_kn.pdf")

# (3) Pico de memoria frente a n (mediana de 3 procesos), D1
fig, axs = plt.subplots(1, 2, figsize=(3.5, 1.9), sharey=True)
for ax, (etq, cond) in zip(axs, [("k = 10", res_m.k == 10), ("k = ⌊0.5n⌋", res_m.k == res_m.n // 2)]):
    g = res_m[cond & (res_m.datos == "D1")]
    for m, gm in g.groupby("metodo"):
        gm = gm.sort_values("n")
        col, mk = ESTILO[m]
        ax.plot(gm["n"], gm["delta_mib"], color=col, marker=mk, ms=3, lw=1, label=m)
    ax.set(xscale="log", yscale="symlog", title=f"{etq}, D1", xlabel="n")
    ax.set_yscale("symlog", linthresh=0.1)
axs[0].set_ylabel("ΔM mediano (MiB)")
axs[0].legend(frameon=False)
guardar(fig, "memoria_vs_n.pdf")

# (4) Cajas para el escenario común n = 10^4, k = 100, D1
fig, ax = plt.subplots(figsize=(3.5, 1.9))
esc = t[(t.n == 10_000) & (t.k == 100) & (t.datos == "D1")]
metodos = sorted(CARPETAS)
ax.boxplot([esc.loc[esc.metodo == m, "tiempo_ms"] for m in metodos], widths=0.5)
ax.set_xticks(range(1, 6), metodos)
ax.set(yscale="log", ylabel="Tiempo (ms)", title="n = $10^4$, k = 100, D1 (5 repeticiones)")
guardar(fig, "cajas.pdf")



# Tablas LaTeX
def f(x, d=2):
    return f"{x:.{d}f}".replace(".", "{,}")


# Tabla 1: n = 10^5, k = 10, por distribución (mediana ms)
esc = res[(res.n == 100_000) & (res.k == 10)].pivot(index="metodo", columns="datos", values="mediana")
mm = res_m[(res_m.n == 100_000) & (res_m.k == 10) & (res_m.datos == "D1")].set_index("metodo")["delta_mib"]
filas = [f"{m} & " + " & ".join(f(esc.loc[m, d]) for d in ["D1", "D2", "D3", "D4"])
         + f" & {f(mm[m])} \\\\" for m in metodos]
(SEC / "tabla_resumen.tex").write_text(
    "% Generado por latex/generar_figuras.py; no editar a mano.\n"
    "\\begin{table}[!t]\n\\centering\n"
    "\\caption{Mediana del tiempo (ms) con $n=10^5$ y $k=10$ por distribución, y $\\Delta M$ mediano (MiB) en D1."
    " Cada método se midió en su propio equipo (Tabla~\\ref{tab:equipos}).}\n"
    "\\label{tab:resumen}\n\\setlength{\\tabcolsep}{4pt}\n"
    "\\begin{tabular}{lrrrrr}\n\\toprule\nMétodo & D1 & D2 & D3 & D4 & $\\Delta M$ \\\\\n\\midrule\n"
    + "\n".join(filas) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")

# Valores citados en el texto
print("\n== Mediana (RIC) n=1e4, k=100, D1")
print(res[(res.n == 10_000) & (res.k == 100) & (res.datos == "D1")][["metodo", "mediana", "ric"]].to_string(index=False))
print("\n== n=1e5, D1 por k")
print(res[(res.n == 100_000) & (res.datos == "D1")].pivot(index="metodo", columns="k", values="mediana").round(3))
print("\n== Pendiente log-log, k=10, D1 (1e3 -> 1e5)")
for m in metodos:
    g = res[(res.k == 10) & (res.datos == "D1")].sort_values("n")
    g = g[g.metodo == m]
    print(m, round(np.polyfit(np.log10(g.n), np.log10(g.mediana), 1)[0], 2))
print("\n== Memoria mediana (MiB)")
print(res_m.pivot_table(index="metodo", columns=["n", "k", "datos"], values="delta_mib").round(3).T)
print("\n== Ejecuciones:", t.groupby("metodo").size().to_dict(), "| memoria:", mem.groupby("metodo").size().to_dict())

# Tabla 2: memoria en un mismo equipo (corrida comparativa de M4: M1, M4, M5)
cm = pd.read_csv(ALG / "m4_max_heap_k" / "resultados" / "memoria_comparativa_m1_m4_m5.csv")
assert cm["correcto"].all()
cm = cm.groupby(["n", "k", "datos", "metodo_id"])["delta_mib"].median().unstack("metodo_id")
filas = []
for (n, k, d), r in cm.iterrows():
    kk = "10" if k == 10 else "$\\lfloor 0{,}5n\\rfloor$"
    filas.append(f"$10^{len(str(n)) - 1}$ & {kk} & {d} & {f(r['m1'], 3)} & {f(r['m4'], 3)} & {f(r['m5'], 3)} \\\\")
(SEC / "tabla_memoria.tex").write_text(
    "% Generado por latex/generar_figuras.py; no editar a mano.\n"
    "\\begin{table}[!t]\n\\centering\n"
    "\\caption{$\\Delta M$ mediano (MiB, 3 procesos) de M1, M4 y M5 medidos en el mismo equipo (corrida de M4).}\n"
    "\\label{tab:memoria}\n\\setlength{\\tabcolsep}{4pt}\n"
    "\\begin{tabular}{lllrrr}\n\\toprule\n$n$ & $k$ & Dist. & M1 & M4 & M5 \\\\\n\\midrule\n"
    + "\n".join(filas) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")
