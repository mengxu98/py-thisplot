from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import re
import shutil
import subprocess
from typing import Dict, Iterable, List, Optional, Sequence, Tuple, Union

import matplotlib as mpl
from matplotlib import font_manager
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import FancyArrowPatch, Rectangle
from matplotlib.ticker import FixedLocator, MaxNLocator
import numpy as np

SLATE: Dict[str, str] = {
    "ink": "#162739",
    "muted": "#354961",
    "axis": "#64748b",
    "grid": "#e6ebf1",
    "strip": "#e9eef3",
    "card": "#f5f8fb",
    "card_border": "#d5dde6",
    "line": "#cfd8e1",
    "zero": "#354961",
}

R_SLATE: Dict[str, str] = {
    "ink": "#142334",
    "muted": "#354961",
    "axis": "#6b798e",
    "grid": "#eaeef1",
    "strip": "#eaeef1",
    "card": "#f5f8fb",
    "card_border": "#d5dde6",
    "line": "#cfd8e1",
    "zero": "#354961",
}

BLACK_TOKENS: Dict[str, str] = {
    "ink": "#000000",
    "muted": "#333333",
    "axis": "#000000",
    "grid": "#ebebeb",
    "strip": "#f0f0f0",
    "card": "#f7f7f7",
    "card_border": "#d0d0d0",
    "line": "#cccccc",
    "zero": "#333333",
}

ARIAL_FONT_FILES: Tuple[str, ...] = (
    "Arial.ttf",
    "Arial Bold.ttf",
    "Arial Italic.ttf",
    "Arial Bold Italic.ttf",
)

_DEFAULT_FONT_DIRS: Tuple[Path, ...] = (
    Path.home() / ".local" / "share" / "fonts",
    Path.home() / ".local" / "share" / "fonts" / "arial",
    Path("/System/Library/Fonts/Supplemental"),
    Path("/Library/Fonts"),
    Path("/usr/share/fonts/truetype/msttcorefonts"),
    Path("/usr/share/fonts/truetype"),
)

_NUM_TICK_RE = re.compile(
    r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?(?:[%kKmM])?$"
)


def theme_tokens(palette: str = "slate") -> Dict[str, str]:
    key = palette.lower()
    if key == "slate":
        return dict(SLATE)
    if key in ("r_slate", "thisplot_r"):
        return dict(R_SLATE)
    if key == "black":
        return dict(BLACK_TOKENS)
    raise ValueError(
        f"Unknown theme palette {palette!r}; choose 'slate', 'r_slate', or 'black'."
    )


def register_arial(
    extra_dirs: Optional[Iterable[Union[str, Path]]] = None,
    strict: bool = False,
) -> List[str]:
    dirs: List[Path] = []
    if extra_dirs is not None:
        dirs.extend(Path(d) for d in extra_dirs)
    dirs.extend(_DEFAULT_FONT_DIRS)

    loaded: List[str] = []
    seen_names: set[str] = set()
    for base in dirs:
        if not base.is_dir():
            continue
        for fname in ARIAL_FONT_FILES:
            if fname in seen_names:
                continue
            fp = base / fname
            if fp.is_file():
                try:
                    font_manager.fontManager.addfont(str(fp))
                    loaded.append(str(fp))
                    seen_names.add(fname)
                except Exception:
                    continue
        if len(seen_names) == len(ARIAL_FONT_FILES):
            break

    if strict and not loaded:
        raise RuntimeError(
            "Authentic Arial TrueType fonts (Arial.ttf) not found. "
            "Install Arial TTF files into ~/.local/share/fonts/ on Linux."
        )
    return loaded


def build_rc_params(
    base_size: float = 7.2,
    palette: str = "slate",
    use_stix_math: bool = False,
    dpi: int = 300,
    unicode_minus: bool = False,
    axis_linewidth: float = 0.58,
    grid_linewidth: float = 0.45,
    tick_length: float = 2.6,
    extra_rc: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    tok = theme_tokens(palette)
    scale = base_size / 7.2
    rc: Dict[str, object] = {
        "font.size": base_size,
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial"],
        "text.color": tok["ink"],
        "axes.labelcolor": tok["ink"],
        "axes.edgecolor": tok["axis"],
        "axes.labelsize": round(6.9 * scale, 2),
        "axes.titlesize": round(7.3 * scale, 2),
        "axes.titleweight": "normal",
        "axes.titlepad": 3.2,
        "xtick.color": tok["axis"],
        "ytick.color": tok["axis"],
        "xtick.labelcolor": tok["ink"],
        "ytick.labelcolor": tok["ink"],
        "xtick.labelsize": round(6.3 * scale, 2),
        "ytick.labelsize": round(6.3 * scale, 2),
        "legend.fontsize": round(6.1 * scale, 2),
        "legend.title_fontsize": round(6.4 * scale, 2),
        "legend.frameon": False,
        "lines.linewidth": 1.25,
        "figure.dpi": dpi,
        "savefig.dpi": dpi,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.grid": False,
        "grid.color": tok["grid"],
        "grid.linewidth": grid_linewidth,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": axis_linewidth,
        "xtick.major.width": axis_linewidth,
        "ytick.major.width": axis_linewidth,
        "xtick.major.size": tick_length,
        "ytick.major.size": tick_length,
        "xtick.minor.size": 0.0,
        "ytick.minor.size": 0.0,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "axes.unicode_minus": unicode_minus,
    }
    if use_stix_math:
        rc["mathtext.fontset"] = "stix"
    else:
        rc.update(
            {
                "mathtext.fontset": "custom",
                "mathtext.rm": "Arial",
                "mathtext.it": "Arial:italic",
                "mathtext.bf": "Arial:bold",
                "mathtext.sf": "Arial",
                "mathtext.cal": "Arial",
                "mathtext.default": "regular",
            }
        )
    if extra_rc:
        rc.update(extra_rc)
    return rc


def configure_style(
    base_size: float = 7.2,
    palette: str = "slate",
    use_stix_math: bool = False,
    dpi: int = 300,
    unicode_minus: bool = False,
    strict_arial: bool = False,
    extra_font_dirs: Optional[Sequence[Union[str, Path]]] = None,
    extra_rc: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    register_arial(extra_dirs=extra_font_dirs, strict=strict_arial)
    rc = build_rc_params(
        base_size=base_size,
        palette=palette,
        use_stix_math=use_stix_math,
        dpi=dpi,
        unicode_minus=unicode_minus,
        extra_rc=extra_rc,
    )
    mpl.rcParams.update(rc)
    return rc


apply_style = configure_style


@contextmanager
def style_context(
    base_size: float = 7.2,
    palette: str = "slate",
    use_stix_math: bool = False,
    dpi: int = 300,
    unicode_minus: bool = False,
    strict_arial: bool = False,
    extra_rc: Optional[Dict[str, object]] = None,
):
    register_arial(strict=strict_arial)
    rc = build_rc_params(
        base_size=base_size,
        palette=palette,
        use_stix_math=use_stix_math,
        dpi=dpi,
        unicode_minus=unicode_minus,
        extra_rc=extra_rc,
    )
    with mpl.rc_context(rc):
        yield rc


def verify_pdf_fonts(
    pdf_path: Union[str, Path],
    allow_math: bool = True,
) -> Dict[str, object]:
    exe = shutil.which("pdffonts")
    if exe is None:
        return {
            "status": "unchecked",
            "ok": False,
            "skipped": True,
            "reason": "pdffonts not installed; PDF font compliance was not checked",
            "has_arial": False,
            "fonts": [],
            "non_arial": [],
        }
    proc = subprocess.run(
        [exe, str(pdf_path)], capture_output=True, text=True, check=True
    )
    fonts: List[str] = []
    for line in proc.stdout.splitlines()[2:]:
        parts = line.split()
        if parts:
            fonts.append(parts[0])

    math_tokens = ("stix", "cmr", "cmmi", "cmsy", "cmex", "latinmodern", "lmmath")
    non_arial: List[str] = []
    has_arial = False
    for name in fonts:
        low = name.lower()
        if "arial" in low:
            has_arial = True
            continue
        if allow_math and any(tok in low for tok in math_tokens):
            continue
        non_arial.append(name)

    if non_arial:
        return {
            "status": "failed",
            "ok": False,
            "skipped": False,
            "reason": f"Non-Arial or fallback fonts detected: {', '.join(non_arial)}",
            "has_arial": has_arial,
            "fonts": fonts,
            "non_arial": non_arial,
        }
    if fonts and not has_arial:
        return {
            "status": "failed",
            "ok": False,
            "skipped": False,
            "reason": "No embedded Arial font detected in PDF",
            "has_arial": False,
            "fonts": fonts,
            "non_arial": [],
        }
    return {
        "status": "passed",
        "ok": True,
        "skipped": False,
        "reason": "",
        "has_arial": has_arial,
        "fonts": fonts,
        "non_arial": [],
    }


def _normalize_axis_mode(
    value: Union[bool, str, None], allowed: Tuple[str, ...], name: str
) -> str:
    if value is None or value is False:
        return "none"
    if value is True:
        return "both"
    if isinstance(value, str):
        v = value.lower()
        if v in allowed:
            return v
    raise ValueError(
        f"{name} must be a bool, None, or one of {allowed}; got {value!r}."
    )


def _pretty_enclosing_ticks(lo: float, hi: float, n_breaks: int = 5) -> np.ndarray:
    if not (np.isfinite(lo) and np.isfinite(hi)):
        return np.array([], dtype=float)
    a, b = (lo, hi) if lo <= hi else (hi, lo)
    if b <= a:
        return np.array([], dtype=float)
    locator = MaxNLocator(nbins=max(int(n_breaks), 2), steps=[1, 2, 2.5, 5, 10])
    ticks = np.asarray(locator.tick_values(a, b), dtype=float)
    if ticks.size < 2:
        return ticks
    step = float(np.median(np.diff(ticks)))
    if step > 0 and np.isfinite(step):
        while ticks[0] > a + 1e-9 * step:
            ticks = np.insert(ticks, 0, ticks[0] - step)
        while ticks[-1] < b - 1e-9 * step:
            ticks = np.append(ticks, ticks[-1] + step)
    return ticks


def _is_manual_axis(ax: Axes, which: str) -> bool:
    if which == "x":
        return (not ax.get_autoscalex_on()) or isinstance(
            ax.xaxis.get_major_locator(), FixedLocator
        )
    return (not ax.get_autoscaley_on()) or isinstance(
        ax.yaxis.get_major_locator(), FixedLocator
    )


def _enclose_one_axis(
    ax: Axes,
    which: str,
    n_breaks: int,
    pad_frac: float,
    respect_manual: bool,
) -> None:
    is_x = which == "x"
    scale = ax.get_xscale() if is_x else ax.get_yscale()
    if scale != "linear":
        return
    locator = ax.xaxis.get_major_locator() if is_x else ax.yaxis.get_major_locator()
    if respect_manual and isinstance(locator, FixedLocator):
        return

    manual_lim = (not ax.get_autoscalex_on()) if is_x else (not ax.get_autoscaley_on())
    has_data = ax.has_data()
    if is_x:
        d_lo, d_hi = (
            (float(ax.dataLim.x0), float(ax.dataLim.x1)) if has_data else ax.get_xlim()
        )
        cur_lo, cur_hi = ax.get_xlim()
        inverted = ax.xaxis_inverted()
    else:
        d_lo, d_hi = (
            (float(ax.dataLim.y0), float(ax.dataLim.y1)) if has_data else ax.get_ylim()
        )
        cur_lo, cur_hi = ax.get_ylim()
        inverted = ax.yaxis_inverted()

    if not (np.isfinite(d_lo) and np.isfinite(d_hi) and d_hi > d_lo):
        return
    a_cur, b_cur = (cur_lo, cur_hi) if cur_lo <= cur_hi else (cur_hi, cur_lo)

    # Even when xlim/ylim was set manually (without FixedLocator ticks), ensure
    # the major ticks used for spine capping strictly enclose the plotted data span.
    if respect_manual and manual_lim:
        cur_ticks = np.asarray(
            ax.get_xticks() if is_x else ax.get_yticks(), dtype=float
        )
        vis = _visible_ticks(cur_ticks, cur_lo, cur_hi, False)
        eps = 1e-6 * max(d_hi - d_lo, 1.0)
        if (
            vis.size >= 2
            and float(vis.min()) <= d_lo + eps
            and float(vis.max()) >= d_hi - eps
        ):
            return
        ticks = _pretty_enclosing_ticks(d_lo, d_hi, n_breaks=n_breaks)
        if ticks.size < 2:
            return
        span = float(ticks[-1] - ticks[0])
        pad_lo = (
            0.0
            if (d_lo >= 0.0 and ticks[0] == 0.0 and len(ax.patches) > 0)
            else pad_frac * span
        )
        pad_hi = pad_frac * span
        new_lo = min(a_cur, float(ticks[0]) - pad_lo)
        new_hi = max(b_cur, float(ticks[-1]) + pad_hi)
        if is_x:
            ax.set_xticks(ticks)
            ax.set_xlim(new_hi, new_lo) if inverted else ax.set_xlim(new_lo, new_hi)
        else:
            ax.set_yticks(ticks)
            ax.set_ylim(new_hi, new_lo) if inverted else ax.set_ylim(new_lo, new_hi)
        return

    ticks = _pretty_enclosing_ticks(d_lo, d_hi, n_breaks=n_breaks)
    if ticks.size < 2:
        return
    span = float(ticks[-1] - ticks[0])
    pad_lo = (
        0.0
        if (d_lo >= 0.0 and ticks[0] == 0.0 and len(ax.patches) > 0)
        else pad_frac * span
    )
    pad_hi = pad_frac * span
    if is_x:
        ax.set_xticks(ticks)
        ax.set_xlim(ticks[-1] + pad_hi, ticks[0] - pad_lo) if inverted else ax.set_xlim(
            ticks[0] - pad_lo, ticks[-1] + pad_hi
        )
    else:
        ax.set_yticks(ticks)
        ax.set_ylim(ticks[-1] + pad_hi, ticks[0] - pad_lo) if inverted else ax.set_ylim(
            ticks[0] - pad_lo, ticks[-1] + pad_hi
        )


def enclose_limits(
    ax: Axes,
    axis: Union[bool, str] = "both",
    n_breaks: int = 5,
    pad_frac: float = 0.04,
    respect_manual: bool = False,
) -> Axes:
    mode = _normalize_axis_mode(axis, ("both", "x", "y", "none"), "axis")
    if mode == "none":
        return ax
    if mode in ("both", "x"):
        _enclose_one_axis(
            ax, "x", n_breaks=n_breaks, pad_frac=pad_frac, respect_manual=respect_manual
        )
    if mode in ("both", "y"):
        _enclose_one_axis(
            ax, "y", n_breaks=n_breaks, pad_frac=pad_frac, respect_manual=respect_manual
        )
    return ax


def _visible_ticks(ticks: np.ndarray, lo: float, hi: float, is_log: bool) -> np.ndarray:
    a, b = (lo, hi) if lo <= hi else (hi, lo)
    if is_log:
        mask = (ticks > 0) & (ticks >= a * (1.0 - 1e-6)) & (ticks <= b * (1.0 + 1e-6))
    else:
        eps = 1e-7 * max(abs(b - a), 1.0)
        mask = (ticks >= a - eps) & (ticks <= b + eps)
    return ticks[mask]


def _apply_cap(spine, ticks: np.ndarray, lim: Tuple[float, float], cap: str) -> None:
    if cap == "none" or ticks.size < 2:
        return
    a, b = (lim[0], lim[1]) if lim[0] <= lim[1] else (lim[1], lim[0])
    lo_t, hi_t = float(ticks.min()), float(ticks.max())
    if cap == "both":
        spine.set_bounds(lo_t, hi_t)
    elif cap == "lower":
        spine.set_bounds(lo_t, b)
    elif cap == "upper":
        spine.set_bounds(a, hi_t)
    else:
        raise ValueError(
            f"Unknown cap mode {cap!r}; choose 'both', 'lower', 'upper', or 'none'."
        )


def theme_this(
    ax: Axes,
    *,
    aspect_ratio: Optional[float] = None,
    base_size: float = 8.0,
    border_color: str = "black",
    border_linewidth: float = 0.85,
) -> Axes:
    ax.set_facecolor("white")
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color(border_color)
        sp.set_linewidth(border_linewidth)
    ax.grid(False)
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        colors="black",
        labelcolor="black",
        labelsize=base_size * 0.9,
        width=0.65,
        length=2.8,
    )
    ax.xaxis.label.set_size(base_size)
    ax.yaxis.label.set_size(base_size)
    ax.xaxis.label.set_color("black")
    ax.yaxis.label.set_color("black")
    ax.title.set_size(base_size * 1.1)
    ax.title.set_color("black")
    if aspect_ratio is not None:
        ax.set_box_aspect(aspect_ratio)
    return ax


def theme_capped(
    ax: Axes,
    *,
    x_cont: bool = True,
    y_cont: bool = True,
    palette: str = "slate",
    cap: str = "both",
    cap_x: Optional[str] = None,
    cap_y: Optional[str] = None,
    discrete_axis: str = "line",
    grid: Union[bool, str, None] = None,
    enclose: Union[bool, str] = True,
    n_breaks: int = 5,
    respect_manual: bool = True,
    x_ticks: Optional[Sequence[float]] = None,
    y_ticks: Optional[Sequence[float]] = None,
    x_bounds: Optional[Tuple[float, float]] = None,
    y_bounds: Optional[Tuple[float, float]] = None,
    hide_x: bool = False,
    hide_y: bool = False,
    axis_linewidth: float = 0.58,
    grid_linewidth: float = 0.45,
    tick_length: float = 2.6,
    pad_frac: float = 0.05,
    aspect_ratio: Optional[float] = None,
) -> Axes:
    tok = theme_tokens(palette)
    cx = cap if cap_x is None else cap_x
    cy = cap if cap_y is None else cap_y
    if discrete_axis not in ("line", "none"):
        raise ValueError("discrete_axis must be 'line' or 'none'")

    enc_mode = _normalize_axis_mode(enclose, ("both", "x", "y", "none"), "enclose")
    if enc_mode != "none":
        eff_x = enc_mode in ("both", "x") and x_cont and x_ticks is None
        eff_y = enc_mode in ("both", "y") and y_cont and y_ticks is None
        if eff_x and eff_y:
            enclose_limits(
                ax,
                axis="both",
                n_breaks=n_breaks,
                pad_frac=pad_frac,
                respect_manual=respect_manual,
            )
        elif eff_x:
            enclose_limits(
                ax,
                axis="x",
                n_breaks=n_breaks,
                pad_frac=pad_frac,
                respect_manual=respect_manual,
            )
        elif eff_y:
            enclose_limits(
                ax,
                axis="y",
                n_breaks=n_breaks,
                pad_frac=pad_frac,
                respect_manual=respect_manual,
            )

    if x_ticks is not None:
        xt = np.asarray(x_ticks, dtype=float)
        ax.set_xticks(xt)
        if xt.size >= 2:
            span = float(xt[-1] - xt[0])
            pad_lo = 0.0 if (xt[0] == 0.0 and len(ax.patches) > 0) else pad_frac * span
            ax.set_xlim(xt[0] - pad_lo, xt[-1] + pad_frac * span)
    if y_ticks is not None:
        yt = np.asarray(y_ticks, dtype=float)
        ax.set_yticks(yt)
        if yt.size >= 2:
            span = float(yt[-1] - yt[0])
            pad_lo = 0.0 if (yt[0] == 0.0 and len(ax.patches) > 0) else pad_frac * span
            ax.set_ylim(yt[0] - pad_lo, yt[-1] + pad_frac * span)

    ax.set_facecolor("white")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_color(tok["axis"])
    ax.spines["left"].set_color(tok["axis"])
    ax.spines["bottom"].set_linewidth(axis_linewidth)
    ax.spines["left"].set_linewidth(axis_linewidth)
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        colors=tok["axis"],
        labelcolor=tok["ink"],
        width=axis_linewidth,
        length=tick_length,
        pad=2.0,
    )
    ax.minorticks_off()

    drop_x = hide_x or ((not x_cont) and discrete_axis == "none")
    if drop_x:
        ax.spines["bottom"].set_visible(False)
        ax.tick_params(axis="x", length=0)
    else:
        ax.spines["bottom"].set_visible(True)
        if x_bounds is not None:
            ax.spines["bottom"].set_bounds(float(x_bounds[0]), float(x_bounds[1]))
        elif x_cont:
            vis = _visible_ticks(
                np.asarray(ax.get_xticks(), dtype=float),
                *ax.get_xlim(),
                ax.get_xscale() == "log",
            )
            _apply_cap(ax.spines["bottom"], vis, ax.get_xlim(), cx)

    drop_y = hide_y or ((not y_cont) and discrete_axis == "none")
    if drop_y:
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
    else:
        ax.spines["left"].set_visible(True)
        if y_bounds is not None:
            ax.spines["left"].set_bounds(float(y_bounds[0]), float(y_bounds[1]))
        elif y_cont:
            vis = _visible_ticks(
                np.asarray(ax.get_yticks(), dtype=float),
                *ax.get_ylim(),
                ax.get_yscale() == "log",
            )
            _apply_cap(ax.spines["left"], vis, ax.get_ylim(), cy)

    grid_mode = _normalize_axis_mode(grid, ("both", "x", "y", "none"), "grid")
    if grid_mode != "none":
        ax.set_axisbelow(True)
        ax.grid(False)
        ax.grid(
            True,
            axis=grid_mode,
            color=tok["grid"],
            linewidth=grid_linewidth,
            linestyle="-",
            zorder=0,
        )
    else:
        ax.grid(False)

    if aspect_ratio is not None:
        ax.set_box_aspect(aspect_ratio)

    return ax


style_capped_axes = theme_capped


def _is_numeric_labels(tick_labels) -> bool:
    texts = [t.get_text().strip() for t in tick_labels if t.get_text().strip()]
    if len(texts) < 2:
        return False
    cleaned = [
        s.replace("\u2212", "-").replace("\u2013", "-").replace("$", "") for s in texts
    ]
    return all(_NUM_TICK_RE.match(s) for s in cleaned)


def cap_figure_axes(
    fig: Figure,
    *,
    palette: str = "slate",
    axis_color: Optional[str] = None,
    discrete_axis: str = "line",
    hide_discrete_y: bool = False,
    hide_both_discrete: bool = False,
    preserve_colored_y: bool = True,
    grid: Union[bool, str, None] = None,
    enclose: Union[bool, str] = True,
    n_breaks: int = 5,
    pad_frac: float = 0.04,
    respect_manual: bool = True,
    axis_linewidth: float = 0.58,
    grid_linewidth: float = 0.45,
    tick_length: float = 2.6,
    tick_pad: float = 2.2,
) -> Figure:
    tok = theme_tokens(palette)
    acol = axis_color or tok["axis"]
    neutral_inks = {
        tok["ink"],
        tok["ink"].lower(),
        tok["ink"].upper(),
        "black",
        "#000000",
        "#24323D",
        "#24323d",
        "#162739",
        "#142334",
        (0.0, 0.0, 0.0, 1.0),
    }
    grid_mode = _normalize_axis_mode(grid, ("both", "x", "y", "none"), "grid")
    enc_mode = _normalize_axis_mode(enclose, ("both", "x", "y", "none"), "enclose")
    fig.canvas.draw()
    for ax in fig.axes:
        if getattr(ax, "_colorbar", None) is not None or ax.get_label() == "<colorbar>":
            continue
        if ax.spines["top"].get_visible() and ax.spines["right"].get_visible():
            continue

        if ax.yaxis.get_ticks_position() == "right" and not ax.xaxis.get_visible():
            if enc_mode in ("both", "y") and ax.has_data():
                enclose_limits(
                    ax,
                    axis="y",
                    n_breaks=n_breaks,
                    pad_frac=pad_frac,
                    respect_manual=respect_manual,
                )
            ax.spines["top"].set_visible(False)
            ax.spines["bottom"].set_visible(False)
            ax.spines["left"].set_visible(False)
            ax.spines["right"].set_visible(True)
            ax.spines["right"].set_linewidth(axis_linewidth)
            rticks = _visible_ticks(
                np.asarray(ax.get_yticks(), dtype=float),
                *ax.get_ylim(),
                ax.get_yscale() == "log",
            )
            if rticks.size >= 2:
                ax.spines["right"].set_bounds(float(rticks.min()), float(rticks.max()))
            ax.tick_params(
                axis="y",
                which="major",
                length=tick_length,
                width=axis_linewidth,
                pad=tick_pad,
            )
            ax.tick_params(axis="y", which="minor", length=0)
            continue

        if (
            not ax.spines["bottom"].get_visible()
            and not ax.spines["left"].get_visible()
            and not ax.spines["right"].get_visible()
        ):
            continue

        x_vis = ax.spines["bottom"].get_visible()
        y_vis = ax.spines["left"].get_visible()
        x_num = _is_numeric_labels(ax.get_xticklabels()) if x_vis else False
        y_num = _is_numeric_labels(ax.get_yticklabels()) if y_vis else False
        has_x_lbls = any(t.get_text().strip() for t in ax.get_xticklabels())
        has_y_lbls = any(t.get_text().strip() for t in ax.get_yticklabels())

        if (
            hide_both_discrete
            and x_vis
            and y_vis
            and has_x_lbls
            and has_y_lbls
            and (not x_num)
            and (not y_num)
        ):
            ax.spines["bottom"].set_visible(False)
            ax.spines["left"].set_visible(False)
            ax.tick_params(axis="both", which="both", length=0, pad=tick_pad + 0.3)
            continue

        if x_vis:
            if has_x_lbls and not x_num:
                if discrete_axis == "none":
                    ax.spines["bottom"].set_visible(False)
                    ax.tick_params(axis="x", which="both", length=0, pad=tick_pad + 0.4)
                else:
                    ax.spines["bottom"].set_color(acol)
                    ax.spines["bottom"].set_linewidth(axis_linewidth)
                    ax.tick_params(
                        axis="x",
                        which="major",
                        color=acol,
                        length=0,
                        pad=tick_pad + 0.4,
                    )
            else:
                if enc_mode in ("both", "x") and ax.has_data():
                    enclose_limits(
                        ax,
                        axis="x",
                        n_breaks=n_breaks,
                        pad_frac=pad_frac,
                        respect_manual=respect_manual,
                    )
                ax.spines["bottom"].set_color(acol)
                ax.spines["bottom"].set_linewidth(axis_linewidth)
                xticks = _visible_ticks(
                    np.asarray(ax.get_xticks(), dtype=float),
                    *ax.get_xlim(),
                    ax.get_xscale() == "log",
                )
                if xticks.size >= 2:
                    ax.spines["bottom"].set_bounds(
                        float(xticks.min()), float(xticks.max())
                    )
                ax.tick_params(
                    axis="x",
                    which="major",
                    color=acol,
                    length=tick_length,
                    width=axis_linewidth,
                    pad=tick_pad,
                )
                if ax.get_xscale() == "log":
                    ax.tick_params(axis="x", which="minor", length=0)

        if y_vis:
            if has_y_lbls and not y_num:
                if hide_discrete_y or discrete_axis == "none":
                    ax.spines["left"].set_visible(False)
                    ax.tick_params(axis="y", which="both", length=0, pad=tick_pad + 0.4)
                else:
                    ax.spines["left"].set_color(acol)
                    ax.spines["left"].set_linewidth(axis_linewidth)
                    ax.tick_params(
                        axis="y",
                        which="major",
                        color=acol,
                        length=0,
                        pad=tick_pad + 0.4,
                    )
            else:
                if enc_mode in ("both", "y") and ax.has_data():
                    enclose_limits(
                        ax,
                        axis="y",
                        n_breaks=n_breaks,
                        pad_frac=pad_frac,
                        respect_manual=respect_manual,
                    )
                yticks = _visible_ticks(
                    np.asarray(ax.get_yticks(), dtype=float),
                    *ax.get_ylim(),
                    ax.get_yscale() == "log",
                )
                if yticks.size >= 2:
                    ax.spines["left"].set_bounds(
                        float(yticks.min()), float(yticks.max())
                    )
                ax.spines["left"].set_linewidth(axis_linewidth)
                y_lbl_color = ax.yaxis.label.get_color()
                if (not preserve_colored_y) or (y_lbl_color in neutral_inks):
                    ax.spines["left"].set_color(acol)
                    ax.tick_params(
                        axis="y",
                        which="major",
                        color=acol,
                        length=tick_length,
                        width=axis_linewidth,
                        pad=tick_pad,
                    )
                else:
                    ax.tick_params(
                        axis="y",
                        which="major",
                        length=tick_length,
                        width=axis_linewidth,
                        pad=tick_pad,
                    )
                if ax.get_yscale() == "log":
                    ax.tick_params(axis="y", which="minor", length=0)

        if ax.spines["right"].get_visible():
            rticks = _visible_ticks(
                np.asarray(ax.get_yticks(), dtype=float),
                *ax.get_ylim(),
                ax.get_yscale() == "log",
            )
            if rticks.size >= 2:
                ax.spines["right"].set_bounds(float(rticks.min()), float(rticks.max()))
            ax.spines["right"].set_linewidth(axis_linewidth)
            ax.tick_params(
                axis="y",
                which="major",
                length=tick_length,
                width=axis_linewidth,
                pad=tick_pad,
            )
            if ax.get_yscale() == "log":
                ax.tick_params(axis="y", which="minor", length=0)

        if grid_mode != "none":
            ax.set_axisbelow(True)
            ax.grid(False)
            ax.grid(
                True,
                axis=grid_mode,
                color=tok["grid"],
                linewidth=grid_linewidth,
                linestyle="-",
                zorder=0,
            )
    return fig


def theme_blank(
    ax: Axes,
    *,
    add_coord: bool = True,
    xlen_npc: float = 0.18,
    ylen_npc: float = 0.18,
    xlab: str = "UMAP 1",
    ylab: str = "UMAP 2",
    lab_size: float = 6.0,
    lwd: float = 0.80,
    show_y: bool = True,
    palette: str = "slate",
    line_color: Optional[str] = None,
    label_color: Optional[str] = None,
    square_coords: bool = True,
) -> Axes:
    tok = theme_tokens(palette)
    col = line_color or tok["ink"]
    lab_col = label_color or tok["ink"]
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.grid(False)
    if not add_coord:
        return ax

    dx, dy = float(xlen_npc), float(ylen_npc)
    ox, oy = 0.038, 0.038
    if square_coords and ax.figure is not None:
        if ax.get_aspect() != "auto":
            ax.apply_aspect()
        pos = ax.get_position()
        fw, fh = ax.figure.get_size_inches()
        pw = max(float(pos.width * fw), 1e-6)
        ph = max(float(pos.height * fh), 1e-6)
        side = min(pw, ph)
        dx = float(xlen_npc) * side / pw
        dy = float(ylen_npc) * side / ph
        ox = 0.038 * side / pw
        oy = 0.038 * side / ph

    x0, y0 = 0.02, 0.02
    for end in ((x0 + dx, y0), (x0, y0 + dy)):
        ax.add_patch(
            FancyArrowPatch(
                (x0, y0),
                end,
                transform=ax.transAxes,
                arrowstyle="-|>",
                color=col,
                linewidth=lwd,
                mutation_scale=6.2,
                shrinkA=0.0,
                shrinkB=0.0,
                capstyle="projecting",
                joinstyle="miter",
                clip_on=False,
            )
        )
    if xlab:
        ax.text(
            x0 + dx * 0.5,
            y0 - oy,
            xlab,
            transform=ax.transAxes,
            fontsize=lab_size,
            color=lab_col,
            ha="center",
            va="top",
            clip_on=False,
        )
    if show_y and ylab:
        ax.text(
            x0 - ox,
            y0 + dy * 0.5,
            ylab,
            transform=ax.transAxes,
            fontsize=lab_size,
            color=lab_col,
            ha="right",
            va="center",
            rotation=90,
            clip_on=False,
        )
    return ax


draw_embedding_axes = theme_blank


def style_strip(
    ax: Axes,
    title: str,
    *,
    palette: str = "slate",
    fill: Optional[str] = None,
    height: float = 0.13,
    fontsize: float = 6.8,
    fontweight: str = "bold",
) -> Axes:
    tok = theme_tokens(palette)
    rect = Rectangle(
        (0.0, 1.02),
        1.0,
        height,
        transform=ax.transAxes,
        facecolor=fill or tok["strip"],
        edgecolor="none",
        clip_on=False,
        zorder=2,
    )
    ax.add_patch(rect)
    ax.text(
        0.5,
        1.02 + height * 0.5,
        title,
        transform=ax.transAxes,
        ha="center",
        va="center",
        fontsize=fontsize,
        fontweight=fontweight,
        color=tok["ink"],
        clip_on=False,
        zorder=3,
    )
    return ax


def no_legend(target: Union[Axes, Figure]) -> Union[Axes, Figure]:
    axes = target.axes if isinstance(target, Figure) else [target]
    for ax in axes:
        leg = ax.get_legend()
        if leg is not None:
            leg.remove()
    if isinstance(target, Figure):
        for leg in list(target.legends):
            leg.remove()
    return target


def no_margin(target: Union[Axes, Figure]) -> Union[Axes, Figure]:
    if isinstance(target, Figure):
        target.subplots_adjust(left=0.0, right=1.0, bottom=0.0, top=1.0)
    else:
        target.margins(x=0.0, y=0.0)
    return target


def no_x_text(ax: Axes) -> Axes:
    ax.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)
    return ax


def no_y_text(ax: Axes) -> Axes:
    ax.tick_params(axis="y", which="both", left=False, right=False, labelleft=False)
    return ax
