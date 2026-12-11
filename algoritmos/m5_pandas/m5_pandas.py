"""M5: selección Top-k ascendente sobre un arreglo NumPy int64."""

import numpy as np
import pandas as pd


def m5_pandas(a: np.ndarray, k: int) -> np.ndarray:
    """Devuelve un nuevo ndarray con los k menores sin modificar a.

    Precondición: a es un ndarray 1-D int64 y 1 <= k <= len(a).
    """
    serie = pd.Series(a)
    return serie.nsmallest(k, keep="first").to_numpy(copy=True)
