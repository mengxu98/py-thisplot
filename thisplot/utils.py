from __future__ import annotations

from typing import Sequence, Tuple, Union

import numpy as np


def to_percent(
    x: Union[float, Sequence[float]], digits: int = 1
) -> Union[str, list[str]]:
    if isinstance(x, (int, float, np.number)):
        return f"{float(x) * 100:.{digits}f}%"
    return [f"{float(v) * 100:.{digits}f}%" for v in x]


def standardise(data: np.ndarray) -> np.ndarray:
    arr = np.asarray(data, dtype=float)
    mean = np.nanmean(arr, axis=-1, keepdims=True)
    std = np.nanstd(arr, axis=-1, ddof=1, keepdims=True)
    return np.where(std > 0, (arr - mean) / std, np.nan)


def clip_symmetric_range(
    values: Sequence[float], quantile: float = 0.99
) -> Tuple[float, float]:
    arr = np.asarray(values, dtype=float)
    finite = arr[np.isfinite(arr)]
    if finite.size == 0:
        return (-1.0, 1.0)
    lim = float(np.quantile(np.abs(finite), quantile))
    if lim <= 0.0:
        lim = float(np.max(np.abs(finite))) or 1.0
    return (-lim, lim)


def wilson_ci(
    k: int, n: int, z: float = 1.959963984540054
) -> Tuple[float, float, float]:
    if n <= 0:
        return 0.0, 0.0, 0.0
    p = float(k) / float(n)
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = (z * np.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n)) / denom
    return p, max(0.0, float(center - half)), min(1.0, float(center + half))


def p_stars(p: float) -> str:
    if p is None or not np.isfinite(p):
        return ""
    if p < 1e-3:
        return "***"
    if p < 1e-2:
        return "**"
    if p < 5e-2:
        return "*"
    return "ns"


def fmt_p(p: float) -> str:
    if p is None or not np.isfinite(p):
        return "NA"
    if p < 1e-4:
        return f"{p:.1e}"
    if p < 1e-2:
        return f"{p:.4f}"
    return f"{p:.3f}"
