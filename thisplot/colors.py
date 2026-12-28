from __future__ import annotations

import random
from typing import List, Optional, Sequence, Tuple, Union

from matplotlib.colors import to_rgb, to_rgba
import numpy as np


def _rgb_to_hex(rgb: Sequence[float]) -> str:
    r, g, b = (int(round(max(0.0, min(1.0, float(c))) * 255)) for c in rgb[:3])
    return f"#{r:02X}{g:02X}{b:02X}"


def col2hex(cname: Union[str, Sequence[object]]) -> Union[str, List[str]]:
    single = isinstance(cname, str) or (
        isinstance(cname, tuple)
        and len(cname) in (3, 4)
        and all(isinstance(v, (int, float)) for v in cname)
    )
    items = [cname] if single else list(cname)
    out = [_rgb_to_hex(to_rgb(c)) for c in items]
    return out[0] if single else out


def rgba_to_rgb(
    rgba: Tuple[Sequence[float], float],
    background: Sequence[float] = (1.0, 1.0, 1.0),
) -> np.ndarray:
    rgb = np.asarray(rgba[0], dtype=float)
    alpha = float(rgba[1])
    bg = np.asarray(background, dtype=float)
    return rgb * alpha + bg * (1.0 - alpha)


def adjust_colors(
    colors: Union[str, Sequence[object]],
    alpha: float,
    background: Sequence[float] = (1.0, 1.0, 1.0),
) -> Union[str, List[str]]:
    single = isinstance(colors, str)
    items = [colors] if single else list(colors)
    out = [
        _rgb_to_hex(rgba_to_rgb((to_rgb(c), alpha), background=background))
        for c in items
    ]
    return out[0] if single else out


def blend_two_colors(
    c1: Tuple[Sequence[float], float],
    c2: Tuple[Sequence[float], float],
    mode: str = "blend",
) -> Tuple[np.ndarray, float]:
    rgb1 = np.asarray(c1[0], dtype=float)
    a1 = float(c1[1])
    rgb2 = np.asarray(c2[0], dtype=float)
    a2 = float(c2[1])
    a_out = 1.0 - (1.0 - a1) * (1.0 - a2)
    if a_out < 1.0e-6:
        return np.zeros(3, dtype=float), 1.0
    if mode == "blend":
        out = (rgb1 * a1 + rgb2 * a2 * (1.0 - a1)) / a_out
        a_out = 1.0
    elif mode == "average":
        out = np.minimum((rgb1 + rgb2) / 2.0, 1.0)
    elif mode == "screen":
        out = 1.0 - (1.0 - rgb1) * (1.0 - rgb2)
    elif mode == "multiply":
        out = rgb1 * rgb2
    else:
        raise ValueError("mode must be one of 'blend', 'average', 'screen', 'multiply'")
    return out, a_out


def blend_rgb_list(
    clist: Sequence[Tuple[Sequence[float], float]],
    mode: str = "blend",
    rgb_background: Sequence[float] = (1.0, 1.0, 1.0),
) -> np.ndarray:
    work = [(np.asarray(c[0], dtype=float), float(c[1])) for c in clist]
    n = len(work)
    while n > 1:
        next_work = []
        last_rgb, last_a = work[-1]
        for rgb_i, a_i in work[:-1]:
            next_work.append(
                blend_two_colors(
                    (rgb_i, a_i * (1.0 - 1.0 / n)),
                    (last_rgb, last_a * (1.0 / n)),
                    mode=mode,
                )
            )
        work = next_work
        n = len(work)
    return rgba_to_rgb(work[0], background=rgb_background)


def blend_colors(
    colors: Sequence[Optional[object]],
    mode: str = "blend",
) -> Optional[str]:
    if mode not in ("blend", "average", "screen", "multiply"):
        raise ValueError("mode must be one of 'blend', 'average', 'screen', 'multiply'")
    valid = [
        c
        for c in colors
        if c is not None and not (isinstance(c, float) and np.isnan(c))
    ]
    if not valid:
        return None
    if len(valid) == 1:
        return str(col2hex(valid[0]))
    clist = [(to_rgba(c)[:3], 1.0) for c in valid]
    blended = blend_rgb_list(clist, mode=mode)
    return _rgb_to_hex(blended)


def simple_colors(
    n: int = 10,
    palette: Optional[str] = None,
    seed: Optional[int] = None,
) -> List[str]:
    if not isinstance(n, int) or n < 1:
        raise ValueError("n must be a positive integer")
    rng = random.Random(seed) if seed is not None else random
    if palette is None:
        from .chinese_colors import ChineseColors

        pool = [str(r["hex"]) for r in ChineseColors().colors]
    else:
        from .palettes import chinese_palettes

        pals = chinese_palettes()
        if palette not in pals:
            raise ValueError(
                f"Invalid palette {palette!r}; choose from {sorted(pals.keys())}"
            )
        pool = list(pals[palette])
    if n >= len(pool):
        out = list(pool)
        rng.shuffle(out)
        return out
    return rng.sample(pool, n)
