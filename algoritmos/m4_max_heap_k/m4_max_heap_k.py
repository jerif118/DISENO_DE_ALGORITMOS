"""M4. Max-Heap de tamaño k (implementación propia sin heapq).

Contrato:
    Recibe `a` (numpy.ndarray 1-D int64, sin modificarlo) y `k` (1 <= k <= len(a)).
    Devuelve un nuevo numpy.ndarray 1-D int64 con los k menores elementos en orden ascendente.
"""

from __future__ import annotations

import numpy as np


def _hundir_max(heap: list[int], idx: int, tam: int) -> None:
    """Restaura la propiedad de Max-Heap desde `idx` hacia abajo en `heap[0:tam]`."""
    val = heap[idx]
    while True:
        izq = 2 * idx + 1
        if izq >= tam:
            break
        mayor = izq
        der = izq + 1
        if der < tam and heap[der] > heap[izq]:
            mayor = der
        if heap[mayor] <= val:
            break
        heap[idx] = heap[mayor]
        idx = mayor
    heap[idx] = val


def m4_max_heap_k_detalle(a: np.ndarray, k: int) -> tuple[np.ndarray, int]:
    """Selecciona los k menores elementos de `a` usando un Max-Heap de tamaño k.

    Retorna:
        (resultado, reemplazos)
        - resultado: np.ndarray 1-D de tipo np.int64 y forma (k,), ordenado ascendentemente.
        - reemplazos: cantidad de elementos en a[k:] estrictamente menores que la raíz
          del Max-Heap que provocaron un reemplazo y reajuste.
    """
    if not isinstance(a, np.ndarray) or a.ndim != 1 or a.dtype != np.int64:
        raise TypeError("Se esperaba un numpy.ndarray unidimensional de tipo int64.")
    n = a.shape[0]
    if n < 1:
        raise ValueError("El arreglo de entrada debe tener al menos un elemento (n >= 1).")
    if not (1 <= k <= n):
        raise ValueError(f"Se requiere 1 <= k <= n (recibido k={k}, n={n}).")

    # 1. Copiar únicamente los primeros k elementos: memoria de trabajo O(k).
    heap: list[int] = a[:k].tolist()

    # 2. Construcción bottom-up del Max-Heap en O(k).
    for i in range(k // 2 - 1, -1, -1):
        _hundir_max(heap, i, k)

    # 3. Recorrer a[k:] sin copiar los n elementos restantes (vista/memoryview O(1)).
    raiz = heap[0]
    reemplazos = 0
    resto = memoryview(a)[k:] if a.flags["C_CONTIGUOUS"] else (int(v) for v in a[k:])
    for x in resto:
        if x < raiz:
            heap[0] = x
            _hundir_max(heap, 0, k)
            raiz = heap[0]
            reemplazos += 1

    # 4. Ordenar los k elementos en el mismo arreglo usando HeapSort in-place: O(k log k), O(1) extra.
    for fin in range(k - 1, 0, -1):
        heap[0], heap[fin] = heap[fin], heap[0]
        _hundir_max(heap, 0, fin)

    return np.asarray(heap, dtype=np.int64), reemplazos


def m4_max_heap_k(a: np.ndarray, k: int) -> np.ndarray:
    """Devuelve los k menores elementos de `a` en orden ascendente (sin modificar `a`)."""
    resultado, _ = m4_max_heap_k_detalle(a, k)
    return resultado
