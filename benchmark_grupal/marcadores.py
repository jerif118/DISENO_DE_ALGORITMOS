"""Cifras del informe y de las diapositivas, calculadas desde resultados_grupales/.

Escribe latex/generado/marcadores.tex; en LaTeX se usan con \\dato{clave} y en generar_pptx.py con «clave».
  t-M4-D1-10   mediana de tiempo (ms), n = 10^5       m-M4-D1-10   mediana de ΔM (MiB), n = 10^5
  adv-M5-80000 mediana del caso adverso (ms)          azar-M5-80000 lo mismo con permutación uniforme
"""
import json

import pandas as pd

import graficos as g

T, M = g.T.mediana_ms, g.Mem
N = g.N
c = pd.read_csv(g.RES / "conteos.csv")
c["comp"] = c.comparaciones_m2 / c.n
C = c.groupby(["n", "k", "datos"])[["comp", "reemplazos_m4", "esperado_reemplazos_d1"]].median()
x = pd.read_csv(g.RES / "caso_adverso_m5.csv").groupby(["metodo", "entrada", "n"]).tiempo_ms.median()
t5 = pd.read_csv(g.RES / "tiempo.csv")
env = json.loads((g.RES / "entorno.json").read_text(encoding="utf-8"))


def dec(v, d=1):
    return f"{v:.{d}f}".replace(".", ",")


def t(m, d="D1", k=10, n=N):
    return T[(m, n, k, d)]


D = {f"t-{m}-{d}-{k}": g.es(v) for (m, n, k, d), v in T.items() if n == N}
D |= {f"m-{m}-{d}-{k}": g.es(v) for (m, n, k, d), v in M.items() if n == N}
D |= {f"{'adv' if e == 'adversa' else 'azar'}-{m}-{n}": g.es(v) for (m, e, n), v in x.items()}
D |= {f"s-{m}": dec(t("M1") / t(m)) if m != "M1" else "1,0" for m in g.M}
peor = g.rt[(g.rt.n == N) & (g.rt.metodo != "M6")]
D |= {
    "m-M4-menor-n": g.es(M[("M4", 10**4, 10, "D1")]),
    "lento-M2": dec(t("M2") / t("M1")), "lento-M3": dec(t("M3") / t("M1")),
    "s-M4-1pct": dec(t("M1", k=1000) / t("M4", k=1000)),
    "lento-M4-50pct": dec(t("M4", k=50000) / t("M1", k=50000)),
    "lento-M4-D3": dec(t("M4", "D3") / t("M1", "D3")),
    "M3-D1-D2": dec(t("M3") / t("M3", "D2")),
    "M2-M5": dec(t("M2") / t("M5"), 0), "fijo-M5": dec(t("M5", n=1000)),
    "pend-M2": dec(g.pendiente("M2"), 2), "pend-M5": dec(g.pendiente("M5"), 2),
    "comp-D1": dec(C.comp[(N, 10, "D1")], 2), "comp-D4": dec(C.comp[(N, 10, "D4")], 2),
    "reemp": dec(C.reemplazos_m4[(N, 10, "D1")], 0), "reemp-esp": dec(C.esperado_reemplazos_d1[(N, 10, "D1")]),
    "reemp-50pct": f"{C.reemplazos_m4[(N, 50000, 'D1')]:,.0f}".replace(",", " "),
    "reemp-D3": f"{C.reemplazos_m4[(N, 10, 'D3')]:,.0f}".replace(",", " "),
    "adv-crece": dec(x["M5", "adversa", 80000] / x["M5", "adversa", 10000], 0),
    "carga": dec(t5.carga_cpu_pct.mean(), 0), "carga-inicial": dec(env["carga_cpu_inicial_pct"], 0),
    "ric-max": dec((peor.ric_ms / peor.mediana_ms).max() * 100, 0),
}
e30 = g.re30.set_index(g.CLAVES)
for (m, n, k, d), f in e30.iterrows():
    c_ = f"{m}-{d}-{k}" + ("-n4" if n == 10**4 else "")
    D[f"e-{c_}"] = g.es(f.mediana_ms)
    D[f"ic-{c_}"] = f"[{g.es(f.ic_inf)}; {g.es(f.ic_sup)}]"
ganador = lambda s: s[s.index.get_level_values("metodo") != "M6"].unstack("metodo").idxmin(axis=1)
nucleo = T[T.index.get_level_values("n") >= 10**4]
medio = e30.mediana_ms.reindex(nucleo.index)
ric = lambda r: ((r.q3_ms - r.q1_ms) / r.mediana_ms).reindex(nucleo.index).median() * 100
D |= {"est-n": f"{len(g.estab):,}".replace(",", " "), "est-casos": str(len(ganador(nucleo))),
      "est-iguales": str((ganador(nucleo) == ganador(medio)).sum()),
      "est-dif": dec((medio / nucleo - 1).abs().median() * 100, 0),
      "est-ric5": dec(ric(g.T), 0), "est-ric30": dec(ric(e30), 0),
      "est-carga": dec(g.estab.drop_duplicates("rep").carga_cpu_pct.mean(), 0),
      "est-s-M4": dec(medio["M1", N, 10, "D1"] / medio["M4", N, 10, "D1"]),
      "est-M2-M5": dec(medio["M2", N, 10, "D1"] / medio["M5", N, 10, "D1"], 0)}
lineas = ["% Generado por benchmark_grupal/marcadores.py. No editar a mano.",
          r"\newcommand{\dato}[1]{\ifcsname dato@#1\endcsname\csname dato@#1\endcsname\else"
          r"\errmessage{Marcador desconocido: #1}\fi}"]
for k, v in D.items():
    v = v.replace(",", "{,}").replace(" ", r"\,")
    lineas.append(rf"\expandafter\def\csname dato@{k}\endcsname{{{v}}}")
(g.GEN / "marcadores.tex").write_text("\n".join(lineas) + "\n", encoding="utf-8")
if __name__ == "__main__":
    print(len(D), "marcadores")
