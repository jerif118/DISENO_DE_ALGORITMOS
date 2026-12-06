# Selección Top-k: análisis y evaluación experimental

Investigación Algorítmica I — Maestría en Informática, UNSAAC.

## Distribución del equipo

| # | Rol | Método | Tarea adicional |
|---|-----|--------|-----------------|
| 1 | Coordinación | M1 `sorted` (Timsort) | Análisis del artículo SEA 2025, introducción, referencias y armado final del PDF |
| 2 | QuickSelect | M2 | Casos borde de los 5 métodos |
| 3 | Tiempo | M3 min-heap | Benchmark de tiempo (800 ejecuciones) y datos del equipo |
| 4 | Memoria | M4 max-heap k | Benchmark de memoria (120 mediciones con psutil) |
| 5 | Análisis | M5 Pandas (+ M6 opcional) | Gráficos, tablas y sección de resultados |

## Estructura

Cada integrante trabaja en **un notebook** dentro de la carpeta de su método; el artículo en LaTeX es compartido.

```
algoritmos/
  m1_sorted/ m2_quickselect/ m3_min_heap/ m4_max_heap_k/ m5_pandas/ m6_numpy_partition/
    ├── mX.ipynb       implementación, casos borde, benchmarks y gráficos
    ├── resultados/    CSV de tiempo y memoria
    └── graficos/      figuras
latex/                 artículo compartido (main.tex, referencias.bib, figuras/)
```

**Importante:** los benchmarks de todos los métodos deben usar las mismas semillas,
entradas D1–D4 y valores de n, k, y correr en el mismo equipo para que sean comparables.

## Uso

```bash
pip install -r requirements.txt
cd latex && latexmk -pdf main.tex
```
