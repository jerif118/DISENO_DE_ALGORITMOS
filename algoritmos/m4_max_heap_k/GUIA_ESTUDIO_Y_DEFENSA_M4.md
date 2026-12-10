# Guía paso a paso — Rol 4: M4 (Max-Heap de tamaño $k$) y Benchmark de Memoria (`psutil`)

**Integrante:** Liz Dianela  
**Carpeta de trabajo:** `algoritmos/m4_max_heap_k/`

---

## 1. ¿De qué trata tu tema explicado desde cero?

El problema general del grupo es: dado un arreglo grande de $n$ números enteros $A$ y un número $k$ (por ejemplo $n = 100\,000$ y $k = 10$), queremos devolver **los $k$ números más pequeños**, ordenados de menor a mayor, **sin modificar el arreglo original $A$**.

### ¿Por qué usar un **Max-Heap de tamaño $k$** si queremos los $k$ *menores*?
Esta es la pregunta más importante (¡seguro la hace el docente en la sustentación!):
- Imagina que solo tienes una caja donde caben **$k$ tarjetas** (por ejemplo, $k = 10$).
- Metes las primeras $10$ tarjetas. De esas $10$, la tarjeta que más te estorba si aparece un número aún más pequeño es **la más grande de las 10** (el *máximo* de tu caja).
- Un **Max-Heap** es una estructura en forma de árbol (guardada en un arreglo) donde el **elemento más grande siempre está arriba en la raíz (`heap[0]`)**, accesible en $O(1)$.
- Luego miras el resto del arreglo, uno por uno, sin copiar todo el arreglo:
  - Si el nuevo número $x$ es **mayor o igual** que la raíz (`x >= heap[0]`), seguro que NO entra en los $k$ menores (porque ya tienes $k$ números menores o iguales que él). Lo ignoras en $O(1)$.
  - Si el nuevo número $x$ es **estrictamente menor** que la raíz (`x < heap[0]`), sacas a la raíz (el más grande de los $k$ actuales), pones $x$ en `heap[0]` y lo **hundes** (`_hundir_max`) hasta su posición correcta en $O(\log k)$.
- Al terminar de recorrer los $n$ números, tu caja de tamaño $k$ contiene **exactamente los $k$ menores**. Como además sigue siendo un Max-Heap, aplicas **HeapSort *in-place*** sobre esa misma caja de tamaño $k$ para dejarlos ordenados de menor a mayor.

**¿Por qué es especial M4?**  
Porque nunca guarda los $n$ números en memoria auxiliar: solo guarda **$k$ elementos** ($\Theta(k)$ de memoria de trabajo). Si $n = 100\,000$ y $k = 10$, ¡tu heap solo usa espacio para 10 números!

---

## 2. Qué archivos se crearon en tu carpeta

1. **`m4_max_heap_k.py`**: Tu implementación propia (sin `heapq`) con:
   - `_hundir_max(heap, idx, tam)`: hunde un elemento para mantener la propiedad de Max-Heap (iterativo, sin recursión).
   - `m4_max_heap_k_detalle(a, k)`: devuelve `(resultado, reemplazos)`.
   - `m4_max_heap_k(a, k)`: la función con el contrato estándar del grupo.
2. **`benchmark_memoria_psutil.py`**: Tu pieza compartida para **todo el grupo** (soporta `m1`..`m6` y ejecuta las **120 mediciones** en procesos Python independientes con `psutil`).
3. **`m4_max_heap_k.ipynb`**: Tu notebook completo ya ejecutado con casos borde, benchmark de tiempo (160 ejecuciones), benchmark de memoria (24 ejecuciones de M4 + comparativa de 72 ejecuciones M1 vs M4 vs M5) y gráficos.
4. **`resultados/`**:
   - `tiempo.csv` (160 ejecuciones de M4, 160/160 válidas)
   - `memoria.csv` (24 ejecuciones de M4 en procesos aislados, 24/24 válidas)
   - `memoria_comparativa_m1_m4_m5.csv` (72 ejecuciones comparando M1, M4 y M5)
   - `resumen_tiempo_m4.csv` y `resumen_memoria_m4.csv`
5. **`graficos/`**:
   - `tiempo_vs_n.pdf` (y `.png`)
   - `tiempo_vs_kn.pdf` (y `.png`)
   - `memoria_vs_n.pdf` (y `.png`)
   - `cajas.pdf` (y `.png`)
   - `reemplazos_m4.pdf` (y `.png`)
6. **`seccion_m4_memoria.tex`**: El texto en LaTeX con toda tu fundamentación matemática, protocolo de memoria y resultados reales listo para que el Coordinador lo pegue en `latex/main.tex`.

---

## 3. Cómo correr las 120 mediciones de memoria para todo el grupo

Cuando tus compañeros suban sus implementaciones de **M2 (`m2_quickselect.ipynb`)** y **M3 (`m3_min_heap.ipynb`)** al repositorio y se corra todo en la **misma máquina** (como exige la Sección 4.1 del PDF), solo tienes que hacer `git pull` y ejecutar desde `algoritmos/m4_max_heap_k`:

```powershell
..\..\.venv\Scripts\python.exe benchmark_memoria_psutil.py --metodos m1 m2 m3 m4 m5 --salida resultados/memoria_120.csv
```

Eso lanzará **120 procesos independientes** ($5 \text{ métodos} \times 2 \text{ tamaños } (10^4, 10^5) \times 2 \text{ valores de } k \ (10, \lfloor 0.5n \rfloor) \times 2 \text{ entradas } (D1, D4) \times 3 \text{ repeticiones} = 120$), medirá $M_0$ y $M_{\text{pico}}$ con `psutil` cada $1\text{ ms}$ más la lectura con el resultado aún vivo, validará cada salida contra `np.sort(a)[:k]` y guardará el CSV completo para la tabla del artículo.

---

## 4. Tus resultados reales resumidos (para exponer con seguridad)

### A. Tiempo y número de reemplazos ($R$)
Fórmula de costo de M4:
$$T(n, k) = \Theta(n + R \log k + k \log k)$$
- **D2 (ordenado):** $R = 0$ reemplazos siempre. Los primeros $k$ elementos ya son los menores. Para $n = 100\,000, k = 10$ tardó **$3.40\text{ ms}$**.
- **D3 (orden inverso — caso adverso):** Cada nuevo elemento es menor que la raíz, así que $R = n - k$ (ej. $99\,990$ reemplazos para $n = 100\,000, k = 10$). Cada reemplazo hunde la raíz en $O(\log k)$, por eso sube a **$45.47\text{ ms}$** (peor caso $\Theta(n \log k)$).
- **D1 (permutación uniforme):** El valor esperado teórico es $\mathbb{E}[R] = k(H_n - H_k) \approx k \ln(n/k)$. Para $n = 100\,000$:
  - $k = 10$: teoría $\approx 92.1$, observado **$96$** reemplazos ($2.76\text{ ms}$).
  - $k = 1\,000$: teoría $\approx 4\,605$, observado **$4\,648$** reemplazos ($11.07\text{ ms}$).
  - $k = 50\,000$: teoría $\approx 34\,657$, observado **$34\,655$** reemplazos ($214.83\text{ ms}$).
- **D4 (muchos duplicados en `[0, 99]`):** Cuando los $k$ elementos del heap se llenan de ceros (muy rápido cuando $k=10$), la condición `x < heap[0]` ya nunca se cumple (`0 < 0` es falso). Por eso los reemplazos se quedan cerca de **$39$--$43$** sin importar si $n$ es $10^3$, $10^4$ o $10^5$ ($1.94\text{ ms}$ en $n = 100\,000, k = 10$).

### B. Memoria en procesos aislados ($\Delta M$ con `psutil`)
- Para **$k = 10$ en D1**:
  - En $n = 10\,000$: M4 usó **$0.082\text{ MiB}$** ($0.043\text{ MiB}$ en la comparativa).
  - En $n = 100\,000$ (10 veces más datos): M4 siguió usando **$0.086\text{ MiB}$** ($0.043\text{ MiB}$ en la comparativa, ¡prácticamente constante!), mientras que M1 (`sorted`) subió a **$5.063\text{ MiB}$** ($\sim 118\times$ más) y M5 (`Pandas`) usó **$0.449\text{ MiB}$** ($\sim 10\times$ más).
  - Esto respalda directamente la **Hipótesis H2**: *un montículo acotado requiere mucha menos memoria de trabajo cuando $k \ll n$*.
- Para **$k = 50\,000$ ($0.5n$) en $n = 100\,000$**:
  - M4 en D1 usó **$2.426\text{ MiB}$**, pero en D4 bajó a **$0.797\text{ MiB}$** porque Python reutiliza en caché los enteros pequeños (`[-5, 256]`) en lugar de crear $50\,000$ objetos `int` nuevos.

---

## 5. Preguntas probables del docente en la defensa (Rúbrica B) y cómo responderlas

1. **¿Por qué usaste un Max-Heap y no un Min-Heap para hallar los $k$ *menores*?**  
   *Respuesta:* Porque si quiero mantener solo los $k$ menores, necesito descartar rápidamente el elemento **más grande** entre mis $k$ candidatos actuales cada vez que llega uno nuevo más pequeño. En un Max-Heap de tamaño $k$, ese umbral máximo está siempre en `heap[0]` ($O(1)$), y su reemplazo cuesta $O(\log k)$, usando solo $\Theta(k)$ de memoria en lugar de $\Theta(n)$ como el Min-Heap parcial (M3).

2. **¿Por qué reemplazas solo cuando `x < heap[0]` y no cuando `x <= heap[0]`?**  
   *Respuesta:* Porque el contrato solo pide los $k$ valores ordenados preservando multiplicidades (no pide estabilidad de índices). Si `x == heap[0]`, el multiconjunto de los $k$ menores no cambia y evitamos un `sift-down` innecesario, lo cual es clave en entradas con muchos duplicados como `D4` o `todos iguales`.

3. **¿Cómo ordenas al final sin gastar memoria extra?**  
   *Respuesta:* Como el arreglo `heap` ya es un Max-Heap válido de tamaño $k$, aplicamos **HeapSort *in-place***: intercambiamos `heap[0]` con el último elemento y hundimos en el prefijo decreciente. Eso ordena los $k$ elementos en $O(k \log k)$ usando $O(1)$ espacio adicional.

4. **¿Por qué mediste la memoria en procesos separados y con `psutil` en vez de `tracemalloc`?**  
   *Respuesta:* Porque si mides en el mismo proceso, Python y el sistema operativo retienen páginas ya reservadas de ejecuciones anteriores y falsean $M_0$. Además, `tracemalloc` solo rastrea asignaciones del asignador de Python y no mide toda la memoria nativa en C de NumPy/Pandas. Con `psutil` medimos el RSS del proceso completo en subprocesos limpios, muestreando cada $1\text{ ms}$ y asegurando una lectura justo antes de liberar la salida `b`.

5. **¿Cuál es una limitación del RSS muestreado y qué viste en tus datos?**  
   *Respuesta:* El RSS mide páginas del SO y depende del asignador; además, si una operación dura menos de $1\text{ ms}$, un pico intermedio transitorio (como la lista de $n$ elementos dentro de M1 antes de hacer `[:k]`) puede liberarse entre muestras y subestimarse. De hecho, lo observamos en M1 ($n=10^5, k=50\,000, D1$), donde dos repeticiones marcaron $\sim 1.9\text{ MiB}$ y una capturó el pico completo de $5.05\text{ MiB}$.

6. **¿Cuándo recomendarías M4 y cuándo NO?**  
   *Respuesta:* Recomendaría M4 cuando **$k \ll n$ y el presupuesto de memoria es ajustado** (incluso en flujos de datos o arreglos enormes que no conviene duplicar), porque solo usa $\Theta(k)$ de memoria de trabajo y tiempo esperado $\Theta(n)$. No lo recomendaría cuando $k \approx n/2$ (ahí $k \log k$ y $n \log k$ pierden ventaja frente a QuickSelect o métodos compilados en C como `np.partition`) ni en Python puro si solo importa la velocidad bruta en datos que caben holgadamente en RAM.

---

## 6. Cómo subir tu trabajo al repositorio de GitHub

Abre la terminal en `C:\Users\danys\.gemini\antigravity\scratch\DISENO_DE_ALGORITMOS` y ejecuta:

```powershell
git status
git add algoritmos/m4_max_heap_k/
git commit -m "Implementación M4 (Max-Heap k), benchmark memoria psutil y resultados"
git push
```
*(Nota: `.venv/` ya está en `.gitignore`, así que no se subirá el entorno virtual.)*
