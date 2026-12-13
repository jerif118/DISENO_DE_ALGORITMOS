"""Resúmenes, figuras (PNG a 300 dpi) y tabla LaTeX a partir de resultados_grupales/ (no mide nada)."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
RES = AQUI.parent / "resultados_grupales"
LATEX = AQUI.parent / "latex"
FIG, GEN = LATEX / "figuras", LATEX / "generado"
for c in (FIG, GEN):
    c.mkdir(exist_ok=True)

M = ["M1", "M2", "M3", "M4", "M5", "M6"]
ETIQ = {"M1": "M1 sorted", "M2": "M2 QuickSelect", "M3": "M3 Min-Heap", "M4": "M4 Max-Heap k",
        "M5": "M5 Pandas", "M6": "M6 NumPy (opc.)"}
COLOR = dict(zip(M, ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#6b6b6b"]))
MARCA = dict(zip(M, "osD^vX"))
N, TINTA = 100_000, "#333333"
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#999999", "axes.labelcolor": TINTA, "text.color": TINTA,
                     "xtick.color": TINTA, "ytick.color": TINTA, "grid.color": "#e4e4e4",
                     "axes.axisbelow": True, "pdf.fonttype": 42})

tiempo = pd.concat([pd.read_csv(RES / f) for f in ("tiempo.csv", "tiempo_m6.csv")], ignore_index=True)
memoria = pd.concat([pd.read_csv(RES / f) for f in ("memoria.csv", "memoria_m6.csv")], ignore_index=True)
CLAVES = ["metodo", "n", "k", "datos"]
rt = tiempo.groupby(CLAVES)["tiempo_ms"].agg(
    mediana_ms="median", q1_ms=lambda s: s.quantile(.25), q3_ms=lambda s: s.quantile(.75),
    ejecuciones="size").reset_index()
rt["ric_ms"] = rt.q3_ms - rt.q1_ms
rt = rt.merge(tiempo.groupby(CLAVES)["correcto"].sum().rename("correctas").reset_index(), on=CLAVES)
base = rt[rt.metodo == "M1"].set_index(["n", "k", "datos"]).mediana_ms
rt["aceleracion_vs_m1"] = [base[(f.n, f.k, f.datos)] / f.mediana_ms for f in rt.itertuples()]
rm = memoria.groupby(CLAVES)["delta_mib"].agg(
    mediana_mib="median", min_mib="min", max_mib="max", ejecuciones="size").reset_index()
rt.round(4).to_csv(RES / "resumen_tiempo.csv", index=False)
rm.round(4).to_csv(RES / "resumen_memoria.csv", index=False)

# Prueba de estabilidad (30 repeticiones, n = 10^4 y 10^5); no se mezcla con la matriz obligatoria
estab = pd.read_csv(RES / "estabilidad.csv")


def ic95(x, remuestreos=5000):
    """Intervalo de confianza del 95 % de la mediana (bootstrap percentil)."""
    x = np.asarray(x)
    med = np.median(np.random.default_rng(2026).choice(x, (remuestreos, len(x))), axis=1)
    return np.percentile(med, [2.5, 97.5])


re30 = pd.DataFrame([dict(zip(CLAVES, c), mediana_ms=g.median(), q1_ms=g.quantile(.25), q3_ms=g.quantile(.75),
                          ic_inf=ic95(g)[0], ic_sup=ic95(g)[1], ejecuciones=len(g))
                     for c, g in estab.groupby(CLAVES).tiempo_ms])
re30.round(4).to_csv(RES / "resumen_estabilidad.csv", index=False)


def pendiente(m, datos="D1", k=10):
    """Pendiente log-log del tiempo mediano frente a n."""
    s = rt[(rt.metodo == m) & (rt.k == k) & (rt.datos == datos)].sort_values("n")
    return np.polyfit(np.log10(s.n), np.log10(s.mediana_ms), 1)[0]


def curva(ax, d, x, y, lo, hi, m, etiqueta=None):
    d = d.sort_values(x)
    ax.errorbar(d[x], d[y], yerr=[d[y] - d[lo], d[hi] - d[y]], color=COLOR[m], marker=MARCA[m],
                ms=4.5, lw=1.4, capsize=2, ls="--" if m == "M6" else "-", label=etiqueta or ETIQ[m])


def loglog(ax, xl, yl, titulo):
    ax.set_xscale("log"); ax.set_yscale("log"); ax.grid(True)
    ax.set_xlabel(xl); ax.set_ylabel(yl); ax.set_title(titulo, fontsize=8.5, loc="left")


def p_tiempo_n(ax, datos, t="", con_pendiente=False):
    for m in M:
        curva(ax, rt[(rt.metodo == m) & (rt.k == 10) & (rt.datos == datos)],
              "n", "mediana_ms", "q1_ms", "q3_ms", m,
              f"{ETIQ[m]} ({pendiente(m, datos):.2f})" if con_pendiente else None)
    loglog(ax, "Tamaño n", "Tiempo (ms)", f"{t}Tiempo vs. n (k = 10, {datos})")


def p_tiempo_kn(ax, datos="D1", t=""):
    for m in M:
        d = rt[(rt.metodo == m) & (rt.n == N) & (rt.datos == datos)].assign(p=lambda x: x.k / x.n)
        curva(ax, d, "p", "mediana_ms", "q1_ms", "q3_ms", m)
    loglog(ax, "Proporción k/n", "Tiempo (ms)", f"{t}Tiempo vs. k/n (n = 10⁵, {datos})")


def p_memoria(ax, datos="D1", t=""):
    for m in M:
        curva(ax, rm[(rm.metodo == m) & (rm.k == 10) & (rm.datos == datos)],
              "n", "mediana_mib", "min_mib", "max_mib", m)
    loglog(ax, "Tamaño n", "ΔM pico (MiB)", f"{t}Memoria vs. n (k = 10, {datos})")
    ax.set_xticks([1e4, 1e5]); ax.minorticks_off(); ax.set_xlim(7e3, 1.4e5)


def p_cajas(ax, t=""):
    d = tiempo[(tiempo.n == 10_000) & (tiempo.k == 100) & (tiempo.datos == "D1")]
    cajas = ax.boxplot([d[d.metodo == m].tiempo_ms for m in M], tick_labels=M, patch_artist=True,
                       widths=.55, medianprops={"color": "black"}, flierprops={"ms": 3})
    for c, m in zip(cajas["boxes"], M):
        c.set_facecolor(COLOR[m]); c.set_edgecolor(TINTA); c.set_linewidth(.7)
    ax.set_yscale("log"); ax.grid(True, axis="y"); ax.set_ylabel("Tiempo (ms)"); ax.set_xlabel("Método")
    ax.set_title(f"{t}Dispersión (n = 10⁴, k = 100, D1)", fontsize=8.5, loc="left")


def modelo(m, n, k):
    """f(n,k) esperada en D1, sin constantes."""
    lg = np.log2
    return {"M1": n * lg(n), "M2": n + k * lg(k), "M3": n + k * lg(n),
            "M4": n + (k + k * np.log(n / k)) * lg(k), "M5": n + k * lg(k), "M6": n + k * lg(k)}[m]


def p_modelo(ax, t=""):
    for m in M:
        d = rt[(rt.metodo == m) & (rt.k == 10) & (rt.datos == "D1")].sort_values("n")
        y = d.mediana_ms.to_numpy() / modelo(m, d.n.to_numpy(float), 10.0)
        ax.plot(d.n, y / y[-1], color=COLOR[m], marker=MARCA[m], ms=4.5, lw=1.4,
                ls="--" if m == "M6" else "-", label=ETIQ[m])
    loglog(ax, "Tamaño n", "(T/f) / (T/f en 10⁵)", f"{t}T/f vs. n (k = 10, D1)")


def p_cruce(ax, n, t=""):
    """Dónde deja M4 de ganarle a M1: medianas de 30 repeticiones con IC del 95 %."""
    for m in ("M1", "M4", "M5"):
        d = re30[(re30.metodo == m) & (re30.n == n) & (re30.datos == "D1")].assign(p=lambda x: 100 * x.k / x.n)
        curva(ax, d, "p", "mediana_ms", "ic_inf", "ic_sup", m)
    ax.axvspan(2, 5, color="#eeeeee", zorder=0)
    loglog(ax, "k como % de n", "Tiempo (ms)", f"{t}Cruce M4–M1 (n = 10{'⁴' if n == 10_000 else '⁵'}, D1)")
    ax.set_xticks([x for x in (.01, .1, 1, 2, 5, 10, 50) if x >= 1e3 / n],
                  [str(x).replace(".", ",") for x in (.01, .1, 1, 2, 5, 10, 50) if x >= 1e3 / n])
    ax.minorticks_off()


def guardar(fig, nombre):
    fig.savefig(FIG / f"{nombre}.pdf"); fig.savefig(FIG / f"{nombre}.png", dpi=300); plt.close(fig)


# Panel único del artículo
fig, ej = plt.subplots(2, 3, figsize=(7.4, 4.55), layout="constrained")
p_tiempo_n(ej[0, 0], "D1", "(a) "); p_tiempo_n(ej[0, 1], "D4", "(b) "); p_tiempo_kn(ej[0, 2], "D1", "(c) ")
p_memoria(ej[1, 0], "D1", "(d) "); p_cajas(ej[1, 1], "(e) "); p_modelo(ej[1, 2], "(f) ")
h, l = ej[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc="outside lower center", ncols=6, frameon=False, fontsize=7.5)
guardar(fig, "panel_resultados")

# Figuras sueltas (diapositivas y anexos)
for nombre, dibujar in {
    "tiempo_vs_n_D1": lambda a: p_tiempo_n(a, "D1", con_pendiente=True), "tiempo_vs_n_D4": lambda a: p_tiempo_n(a, "D4", con_pendiente=True),
    "tiempo_vs_n_D2": lambda a: p_tiempo_n(a, "D2", con_pendiente=True), "tiempo_vs_n_D3": lambda a: p_tiempo_n(a, "D3", con_pendiente=True),
    "tiempo_vs_kn_D1": lambda a: p_tiempo_kn(a), "memoria_vs_n_D1": lambda a: p_memoria(a, "D1"),
    "memoria_vs_n_D4": lambda a: p_memoria(a, "D4"), "cajas": p_cajas, "T_sobre_f": p_modelo}.items():
    fig, ax = plt.subplots(figsize=(5.2, 3.4), layout="constrained")
    dibujar(ax)
    if nombre != "cajas":
        fig.legend(*ax.get_legend_handles_labels(), loc="outside lower center", ncols=3, frameon=False)
    fig.savefig(FIG / f"{nombre}.png", dpi=300); plt.close(fig)


def es(x):
    """Número con coma decimal y tres cifras significativas."""
    d = 0 if x >= 100 else 1 if x >= 10 else 2 if x >= 1 else 3
    return f"{x:.{d}f}".replace(".", ",")


T = rt.set_index(CLAVES)
Mem = rm.set_index(CLAVES).mediana_mib
filas = []
for m in M:
    c = []
    for k, d in [(10, "D1"), (10, "D2"), (10, "D3"), (10, "D4"), (1000, "D1"), (50000, "D1"), (50000, "D4")]:
        f = T.loc[(m, N, k, d)]
        c.append(f"{es(f.mediana_ms)} ({es(f.ric_ms)})")
    c += [es(Mem[(m, N, k, d)]) for k, d in [(10, "D1"), (10, "D4"), (50000, "D1")]]
    filas.append(f"{m} & " + " & ".join(c) + r" \\")
(GEN / "tabla_resultados.tex").write_text("\n".join(filas) + "\n\\bottomrule\n", encoding="utf-8")

fig, ej = plt.subplots(1, 2, figsize=(7.4, 2.35), layout="constrained")
p_cruce(ej[0], 10_000, "(a) "); p_cruce(ej[1], 100_000, "(b) ")
fig.legend(*ej[0].get_legend_handles_labels(), loc="outside lower center", ncols=3, frameon=False)
guardar(fig, "cruce")
fig, ej = plt.subplots(2, 1, figsize=(3.5, 4), layout="constrained")       # versión a dos columnas
p_cruce(ej[0], 10_000, "(a) "); p_cruce(ej[1], 100_000, "(b) ")
fig.legend(*ej[0].get_legend_handles_labels(), loc="outside lower center", ncols=3, frameon=False, fontsize=7)
guardar(fig, "cruce_columna")
fig, ax = plt.subplots(figsize=(5.2, 3.4), layout="constrained")
p_cruce(ax, 100_000)
fig.legend(*ax.get_legend_handles_labels(), loc="outside lower center", ncols=3, frameon=False)
guardar(fig, "cruce_n5")
