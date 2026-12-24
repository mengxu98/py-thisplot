from __future__ import annotations

from matplotlib.axes import Axes


def major_grid(
    ax: Axes,
    grid_major: bool = True,
    grid_major_colour: str = "#cccccc",
    grid_major_linetype: str = "--",
    grid_major_linewidth: float = 0.45,
    axis: str = "both",
) -> Axes:
    if grid_major:
        ax.set_axisbelow(True)
        ax.grid(
            True,
            which="major",
            axis=axis,
            color=grid_major_colour,
            linestyle=grid_major_linetype,
            linewidth=grid_major_linewidth,
            zorder=0,
        )
    else:
        ax.grid(False, which="major", axis=axis)
    return ax
