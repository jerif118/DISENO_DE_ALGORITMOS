"""M2. QuickSelect aleatorizado: iterativo, pivote uniforme y partición ternaria."""
import random

import numpy as np


def m2_quickselect(a: np.ndarray, k: int, semilla=None, contar=False):
    """Devuelve un nuevo ndarray int64 con los k menores de `a`, en orden ascendente."""
    n = len(a)
    if not 1 <= k <= n:
        raise ValueError("Se requiere 1 <= k <= n")

    b = a.tolist()                 # copia de la entrada
    rng = random.Random(semilla)   # generador propio del pivote
    lo, hi = 0, n - 1              # subarreglo activo b[lo..hi]
    t = k - 1                      # posición objetivo (0-indexada)
    comparaciones = 0

    while lo < hi:
        p = b[rng.randint(lo, hi)]          # pivote uniforme en [lo, hi]

        # Partición ternaria (Dijkstra): < p | == p | sin revisar | > p
        lt, i, gt = lo, lo, hi
        while i <= gt:
            x = b[i]
            if x < p:
                b[lt], b[i] = b[i], b[lt]
                lt += 1
                i += 1
                comparaciones += 1
            elif x > p:
                b[i], b[gt] = b[gt], b[i]
                gt -= 1
                comparaciones += 2
            else:
                i += 1
                comparaciones += 2

        if t < lt:
            hi = lt - 1        # el objetivo está entre los menores
        elif t > gt:
            lo = gt + 1        # el objetivo está entre los mayores
        else:
            break              # el objetivo cae en la zona de iguales

    salida = np.asarray(sorted(b[:k]), dtype=np.int64)   # ordenar los k elegidos
    if contar:
        return salida, comparaciones
    return salida


def generar(n, tipo, rng):
    if tipo == "D1": return rng.permutation(n).astype(np.int64)          # permutación uniforme
    if tipo == "D2": return np.arange(n, dtype=np.int64)                 # ordenado
    if tipo == "D3": return np.arange(n - 1, -1, -1, dtype=np.int64)     # inverso
    if tipo == "D4": return rng.integers(0, 100, n).astype(np.int64)     # muchos duplicados
