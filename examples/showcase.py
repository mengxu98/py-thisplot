#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt
import numpy as np

import thisplot as tp


def _render_variant(out_svg: Path, dark: bool = False) -> None:
    tp.configure_style(base_size=7.0)
    rng = np.random.default_rng(42)
    cn_cols = tp.palette_colors(8, palette="Chinese")

    ink = "#e6edf3" if dark else tp.SLATE["ink"]
    axis_col = "#8b949e" if dark else tp.SLATE["axis"]
    grid_col = "#2a3441" if dark else tp.SLATE["grid"]
    strip_bg = "#1f2937" if dark else tp.SLATE["strip"]
    dot_edge = "#0d1117" if dark else "white"

    fig = plt.figure(figsize=(7.6, 2.25), dpi=300, facecolor="none")
    gs = gridspec.GridSpec(
        1,
        4,
        figure=fig,
        left=0.065,
        right=0.985,
        top=0.84,
        bottom=0.22,
        wspace=0.46,
    )

    def _apply_theme_colors(ax):
        ax.set_facecolor("none")
        for name in ("bottom", "left"):
            if ax.spines[name].get_visible():
                ax.spines[name].set_color(axis_col)
        ax.tick_params(colors=axis_col, labelcolor=ink)
        ax.xaxis.label.set_color(ink)
        ax.yaxis.label.set_color(ink)
        ax.title.set_color(ink)
        for gl in ax.get_xgridlines() + ax.get_ygridlines():
            gl.set_color(grid_col)

    ax1 = fig.add_subplot(gs[0, 0])
    x1 = rng.normal(3.4, 1.0, 34)
    y1 = 1.5 * x1 + rng.normal(0.0, 1.1, 34)
    x2 = rng.normal(5.7, 0.9, 34)
    y2 = 1.3 * x2 - 1.8 + rng.normal(0.0, 1.0, 34)
    ax1.scatter(
        x1, y1, s=14, color=cn_cols[0], alpha=0.88, edgecolors=dot_edge, lw=0.28
    )
    ax1.scatter(
        x2, y2, s=14, color=cn_cols[4], alpha=0.88, edgecolors=dot_edge, lw=0.28
    )
    ax1.set_xlabel("Accessibility", fontsize=6.4)
    ax1.set_ylabel("Expression z", fontsize=6.4)
    ax1.set_title("Capped axes", fontsize=6.8, pad=4)
    tp.theme_capped(ax1, x_cont=True, y_cont=True, enclose="both", grid="both")
    _apply_theme_colors(ax1)

    ax2 = fig.add_subplot(gs[0, 1])
    cats = ["ExN", "InN", "Ast", "Oli", "MG"]
    vals = [72, 58, 45, 81, 66]
    bar_cols = [cn_cols[0], cn_cols[6], cn_cols[2], cn_cols[1], cn_cols[4]]
    bars = ax2.bar(
        np.arange(len(cats)), vals, width=0.60, color=bar_cols, edgecolor="none"
    )
    for b, v, c in zip(bars, vals, bar_cols):
        tp.halo_text(
            ax2,
            b.get_x() + b.get_width() / 2,
            v * 0.55,
            f"{v}%",
            facecolor=c,
            ha="center",
            va="center",
            fontsize=5.4,
            lw=1.1,
        )
    ax2.set_xticks(np.arange(len(cats)))
    ax2.set_xticklabels(cats, fontsize=5.8)
    ax2.set_ylim(0, 100)
    ax2.set_yticks([0, 50, 100])
    ax2.set_ylabel("Rate (%)", fontsize=6.4)
    ax2.set_title("Chinese palette", fontsize=6.8, pad=4)
    tp.theme_capped(ax2, x_cont=False, y_cont=True, discrete_axis="line", grid="y")
    _apply_theme_colors(ax2)

    ax3 = fig.add_subplot(gs[0, 2])
    labels = ["PFC", "Oligo", "Astro", "All"]
    ors = [1.98, 1.81, 1.46, 1.17]
    los = [1.19, 1.22, 1.09, 1.01]
    his = [3.28, 2.70, 1.95, 1.35]
    yy = np.arange(len(labels))[::-1]
    ax3.axvline(1.0, color=axis_col, ls="--", lw=0.7)
    for yi, o, lo, hi in zip(yy, ors, los, his):
        ax3.errorbar(
            o,
            yi,
            xerr=[[o - lo], [hi - o]],
            fmt="o",
            color=cn_cols[0],
            ms=3.8,
            elinewidth=1.0,
            capsize=1.8,
        )
    ax3.set_yticks(yy)
    ax3.set_yticklabels(labels, fontsize=6.0)
    ax3.set_xlabel("Odds ratio", fontsize=6.4)
    ax3.set_title("Hidden discrete", fontsize=6.8, pad=4)
    tp.theme_capped(
        ax3,
        x_cont=True,
        y_cont=False,
        discrete_axis="none",
        grid="x",
        x_ticks=[1.0, 2.0, 3.5],
    )
    _apply_theme_colors(ax3)

    ax4 = fig.add_subplot(gs[0, 3])
    for cx, cy, col in [
        (-1.4, 0.9, cn_cols[0]),
        (1.5, 0.7, cn_cols[1]),
        (0.2, -1.4, cn_cols[4]),
    ]:
        pts = rng.normal([cx, cy], 0.55, (48, 2))
        ax4.scatter(pts[:, 0], pts[:, 1], s=8, color=col, alpha=0.84, edgecolors="none")
    tp.style_strip(ax4, "theme_blank()", fill=strip_bg, height=0.16, fontsize=6.3)
    for txt in ax4.texts:
        txt.set_color(ink)
    tp.theme_blank(
        ax4,
        xlab="UMAP 1",
        ylab="UMAP 2",
        xlen_npc=0.26,
        ylen_npc=0.26,
        lab_size=5.4,
        line_color=ink,
    )
    ax4.set_facecolor("none")
    for txt in ax4.texts:
        txt.set_color(ink)

    for ax, tag, y_off in [
        (ax1, "a", 1.06),
        (ax2, "b", 1.06),
        (ax3, "c", 1.06),
        (ax4, "d", 1.06),
    ]:
        tp.add_panel_label(ax, tag, x=-0.26, y=y_off, fontsize=9.2, color=ink)

    out_svg.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_svg, format="svg", facecolor="none", transparent=True)
    plt.close(fig)


def build_showcase(out_dir: Path) -> None:
    light_svg = out_dir / "py-thisplot.svg"
    dark_svg = out_dir / "py-thisplot-dark.svg"
    _render_variant(light_svg, dark=False)
    _render_variant(dark_svg, dark=True)
    print(f"Wrote {light_svg} and {dark_svg}")


if __name__ == "__main__":
    default_dir = Path(__file__).resolve().parents[2] / "figures" / "thisplot"
    build_showcase(default_dir)
