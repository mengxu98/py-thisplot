from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple, Union

from matplotlib.axes import Axes
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
from matplotlib.text import Text

from .themes import theme_tokens, verify_pdf_fonts

PRESETS: Dict[str, Tuple[float, float]] = {
    "single": (3.5, 3.2),
    "double": (7.1, 5.2),
    "overview": (7.1, 4.1),
    "fullpage": (7.1, 7.6),
}

_UNIT_FACTORS: Dict[str, float] = {"in": 1.0, "cm": 2.54, "mm": 25.4}


def resolve_dimensions(
    preset: Optional[str] = "double",
    width: Optional[float] = None,
    height: Optional[float] = None,
    units: str = "in",
) -> Tuple[float, float]:
    if units not in _UNIT_FACTORS:
        raise ValueError(f"units must be one of {tuple(_UNIT_FACTORS)}; got {units!r}")
    factor = _UNIT_FACTORS[units]
    base_w, base_h = PRESETS["double"]
    if preset is not None:
        if preset not in PRESETS:
            raise ValueError(f"Unknown preset {preset!r}; choose one of {tuple(PRESETS)}")
        base_w, base_h = PRESETS[preset]

    out_w = base_w if width is None else float(width) / factor
    out_h = base_h if height is None else float(height) / factor
    if out_w <= 0 or out_h <= 0:
        raise ValueError("Figure width and height must be positive")
    return out_w, out_h


def figure_preset(
    preset: Optional[str] = "double",
    *,
    width: Optional[float] = None,
    height: Optional[float] = None,
    units: str = "in",
    dpi: int = 300,
    facecolor: str = "white",
    **kwargs,
) -> Figure:
    w_in, h_in = resolve_dimensions(preset=preset, width=width, height=height, units=units)
    return plt.figure(figsize=(w_in, h_in), dpi=dpi, facecolor=facecolor, **kwargs)


def add_panel_label(
    ax: Axes,
    letter: str,
    *,
    x: float = -0.14,
    y: float = 1.05,
    fontsize: float = 10.0,
    fontweight: str = "bold",
    va: str = "bottom",
    palette: str = "slate",
    color: Optional[str] = None,
) -> Text:
    tok = theme_tokens(palette)
    return ax.text(
        x,
        y,
        letter,
        transform=ax.transAxes,
        fontsize=fontsize,
        fontweight=fontweight,
        va=va,
        ha="left",
        color=color or tok["ink"],
        clip_on=False,
    )


def add_fig_label(
    fig: Figure,
    x: float,
    y: float,
    letter: str,
    *,
    title: Optional[str] = None,
    dx: float = 0.022,
    fontsize: float = 10.0,
    fontweight: str = "bold",
    va: str = "baseline",
    title_size: float = 7.4,
    palette: str = "slate",
    color: Optional[str] = None,
) -> Text:
    tok = theme_tokens(palette)
    ink = color or tok["ink"]
    t = fig.text(x, y, letter, fontsize=fontsize, fontweight=fontweight, va=va, ha="left", color=ink)
    if title:
        fig.text(x + dx, y, title, fontsize=title_size, fontweight="normal", va=va, ha="left", color=ink)
    return t


def place_legend(
    target: Union[Axes, Figure],
    *,
    position: str = "bottom",
    ncol: Optional[int] = None,
    offset: Optional[float] = None,
    fontsize: float = 6.0,
    handles=None,
    labels=None,
    **kwargs,
):
    pos = position.lower()
    if pos not in ("bottom", "right"):
        raise ValueError("position must be 'bottom' or 'right' to avoid crowding panel letters above plots.")

    leg_kwargs = dict(frameon=False, fontsize=fontsize, handlelength=1.1, handletextpad=0.4)
    if pos == "bottom":
        off = -0.20 if offset is None else offset
        leg_kwargs.update(loc="upper center", bbox_to_anchor=(0.50, off), columnspacing=0.85)
        if ncol is not None:
            leg_kwargs["ncol"] = ncol
    else:
        off = 1.02 if offset is None else offset
        leg_kwargs.update(loc="center left", bbox_to_anchor=(off, 0.50), ncol=1 if ncol is None else ncol)

    leg_kwargs.update(kwargs)
    if handles is not None and labels is not None:
        return target.legend(handles, labels, **leg_kwargs)
    if handles is not None:
        return target.legend(handles=handles, **leg_kwargs)
    return target.legend(**leg_kwargs)


def _format_tag(idx: int, tag_levels: str, prefix: str, suffix: str) -> str:
    if tag_levels == "a":
        core = chr(ord("a") + idx)
    elif tag_levels == "A":
        core = chr(ord("A") + idx)
    elif tag_levels == "1":
        core = str(idx + 1)
    else:
        raise ValueError("tag_levels must be 'a', 'A', '1', or None")
    return f"{prefix}{core}{suffix}"


def style_patchwork(
    fig: Figure,
    *,
    axes: Optional[Sequence[Axes]] = None,
    tag_levels: Optional[str] = "a",
    tag_prefix: str = "",
    tag_suffix: str = "",
    tag_size: float = 10.0,
    tag_weight: str = "bold",
    tag_color: Optional[str] = None,
    tag_x: float = -0.14,
    tag_y: float = 1.05,
    collect_guides: bool = False,
    legend_position: str = "bottom",
    legend_ncol: Optional[int] = None,
    legend_fontsize: float = 6.0,
    preset: Optional[str] = None,
    width: Optional[float] = None,
    height: Optional[float] = None,
    units: str = "in",
    palette: str = "slate",
) -> Figure:
    tok = theme_tokens(palette)
    fig.patch.set_facecolor("white")

    if preset is not None or width is not None or height is not None:
        w_in, h_in = resolve_dimensions(preset=preset, width=width, height=height, units=units)
        fig.set_size_inches(w_in, h_in, forward=True)

    target_axes: List[Axes] = (
        list(axes)
        if axes is not None
        else [ax for ax in fig.axes if getattr(ax, "_colorbar", None) is None and ax.get_label() != "<colorbar>"]
    )

    if tag_levels is not None:
        for idx, ax in enumerate(target_axes):
            tag = _format_tag(idx, tag_levels, tag_prefix, tag_suffix)
            add_panel_label(
                ax,
                tag,
                x=tag_x,
                y=tag_y,
                fontsize=tag_size,
                fontweight=tag_weight,
                color=tag_color or tok["ink"],
            )

    if collect_guides and legend_position != "none":
        seen: Dict[str, object] = {}
        for ax in target_axes:
            h, l = ax.get_legend_handles_labels()
            for hi, li in zip(h, l):
                if li and not li.startswith("_") and li not in seen:
                    seen[li] = hi
            leg = ax.get_legend()
            if leg is not None:
                leg.remove()
        if seen:
            handles = list(seen.values())
            labels = list(seen.keys())
            if legend_position == "bottom":
                fig.legend(
                    handles,
                    labels,
                    loc="lower center",
                    bbox_to_anchor=(0.50, 0.01),
                    ncol=legend_ncol or len(labels),
                    frameon=False,
                    fontsize=legend_fontsize,
                )
            elif legend_position == "right":
                fig.legend(
                    handles,
                    labels,
                    loc="center right",
                    bbox_to_anchor=(0.99, 0.50),
                    ncol=legend_ncol or 1,
                    frameon=False,
                    fontsize=legend_fontsize,
                )
    return fig


def save_figure(
    fig: Figure,
    filename: Union[str, Path],
    *,
    formats: Sequence[str] = ("pdf", "png"),
    width: Optional[float] = None,
    height: Optional[float] = None,
    units: str = "in",
    preset: Optional[str] = None,
    dpi: int = 300,
    bbox_inches: Optional[str] = None,
    pad_inches: float = 0.04,
    bg: str = "white",
    overwrite: bool = True,
    close: bool = True,
    check_fonts: bool = False,
    allow_math_fonts: bool = True,
) -> Dict[str, object]:
    if preset is not None or width is not None or height is not None:
        w_in, h_in = resolve_dimensions(preset=preset, width=width, height=height, units=units)
        fig.set_size_inches(w_in, h_in, forward=True)

    stem = Path(filename)
    if stem.suffix.lower() in (".pdf", ".png", ".svg", ".eps", ".tiff", ".tif"):
        stem = stem.with_suffix("")
    stem.parent.mkdir(parents=True, exist_ok=True)

    written: Dict[str, Path] = {}
    save_kwargs = dict(facecolor=bg)
    if bbox_inches is not None:
        save_kwargs["bbox_inches"] = bbox_inches
        save_kwargs["pad_inches"] = pad_inches

    for fmt in formats:
        ext = fmt.lower().lstrip(".")
        out_path = stem.with_suffix(f".{ext}")
        if (not overwrite) and out_path.exists():
            raise FileExistsError(f"File already exists and overwrite=False: {out_path}")
        if ext in ("png", "tiff", "tif", "jpg", "jpeg"):
            fig.savefig(out_path, format=ext, dpi=dpi, **save_kwargs)
        else:
            fig.savefig(out_path, format=ext, **save_kwargs)
        written[ext] = out_path

    if close:
        plt.close(fig)

    font_audit = None
    if check_fonts:
        if "pdf" not in written:
            raise RuntimeError(
                "PDF font audit unchecked: 'pdf' was not included in formats"
            )
        font_audit = verify_pdf_fonts(written["pdf"], allow_math=allow_math_fonts)
        if font_audit["status"] == "unchecked":
            raise RuntimeError(
                f"PDF font audit unchecked for {written['pdf']}: {font_audit['reason']}"
            )
        if font_audit["status"] != "passed":
            raise RuntimeError(
                f"PDF font audit failed for {written['pdf']}: {font_audit['reason']}"
            )

    return {"files": written, "font_audit": font_audit}
