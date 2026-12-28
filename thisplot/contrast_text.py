from __future__ import annotations

from typing import List, Optional, Sequence, Union

from matplotlib.axes import Axes
from matplotlib.colors import to_rgba
import matplotlib.patheffects as pe
from matplotlib.text import Text
import numpy as np

from .themes import SLATE, theme_tokens


def contrast_text(
    colors: Union[str, Sequence[object]],
    *,
    alpha: Optional[Union[float, Sequence[float]]] = None,
    background: str = "white",
    dark: Optional[str] = None,
    light: str = "white",
) -> Union[str, List[str]]:
    dark_col = SLATE["ink"] if dark is None else dark
    bg_rgba = np.asarray(to_rgba(background), dtype=float)
    if bg_rgba[3] != 1.0:
        raise ValueError("background must be an opaque color")

    single = isinstance(colors, str) or (
        isinstance(colors, tuple)
        and len(colors) in (3, 4)
        and all(isinstance(v, (int, float)) for v in colors)
    )
    seq = [colors] if single else list(colors)
    if not seq:
        return []

    rgba = np.asarray(
        [to_rgba(c) if c is not None else (0.0, 0.0, 0.0, 0.0) for c in seq],
        dtype=float,
    )
    if alpha is None:
        op = rgba[:, 3:4]
    else:
        arr = np.asarray(alpha, dtype=float)
        if arr.ndim == 0:
            arr = np.full(len(seq), float(arr), dtype=float)
        if (
            arr.shape != (len(seq),)
            or np.any(~np.isfinite(arr))
            or np.any((arr < 0) | (arr > 1))
        ):
            raise ValueError(
                "alpha must be finite in [0, 1] with length 1 or matching colors"
            )
        op = arr[:, None]

    comp = rgba[:, :3] * op + bg_rgba[:3][None, :] * (1.0 - op)
    linear = np.where(comp <= 0.04045, comp / 12.92, ((comp + 0.055) / 1.055) ** 2.4)
    lum = 0.2126 * linear[:, 0] + 0.7152 * linear[:, 1] + 0.0722 * linear[:, 2]

    def _lum_one(col: str) -> float:
        rgb = np.asarray(to_rgba(col)[:3], dtype=float)
        lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
        return float(0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2])

    lum_light = _lum_one(light)
    lum_dark = _lum_one(dark_col)
    c_light = (np.maximum(lum_light, lum) + 0.05) / (np.minimum(lum_light, lum) + 0.05)
    c_dark = (np.maximum(lum_dark, lum) + 0.05) / (np.minimum(lum_dark, lum) + 0.05)
    out = [light if cl >= cd else dark_col for cl, cd in zip(c_light, c_dark)]
    return out[0] if single else out


def halo_text(
    ax: Axes,
    x: float,
    y: float,
    text: str,
    *,
    facecolor: Optional[object] = None,
    color: Optional[str] = None,
    stroke_color: Optional[str] = None,
    lw: float = 1.3,
    fontsize: float = 6.2,
    fontweight: str = "bold",
    palette: str = "slate",
    **kwargs,
) -> Text:
    tok = theme_tokens(palette)
    if color is None:
        if facecolor is not None:
            color = str(contrast_text(facecolor, dark=tok["ink"], light="white"))
        else:
            color = "white"
    if stroke_color is None:
        stroke_color = (
            tok["ink"] if color.lower() in ("white", "#ffffff", "#fff") else "white"
        )

    t = ax.text(
        x, y, text, color=color, fontsize=fontsize, fontweight=fontweight, **kwargs
    )
    t.set_path_effects(
        [pe.withStroke(linewidth=lw, foreground=stroke_color), pe.Normal()]
    )
    return t
