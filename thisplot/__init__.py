from __future__ import annotations

from .chinese_colors import (
    ChineseColors,
    chinese_color_sets,
    chinese_colors,
)
from .colors import (
    adjust_colors,
    blend_colors,
    blend_rgb_list,
    blend_two_colors,
    col2hex,
    rgba_to_rgb,
    simple_colors,
)
from .contrast_text import contrast_text, halo_text
from .get_colors import get_colors
from .invert_figures import invert_figures
from .invert_png import invert_png
from .invert_svg import invert_svg
from .major_grid import major_grid
from .palettes import chinese_palettes, palette_colors, show_palettes
from .publication import (
    PRESETS,
    add_fig_label,
    add_panel_label,
    figure_preset,
    place_legend,
    resolve_dimensions,
    save_figure,
    style_patchwork,
)
from .themes import (
    BLACK_TOKENS,
    R_SLATE,
    SLATE,
    apply_style,
    cap_figure_axes,
    configure_style,
    draw_embedding_axes,
    enclose_limits,
    no_legend,
    no_margin,
    no_x_text,
    no_y_text,
    register_arial,
    style_capped_axes,
    style_context,
    style_strip,
    theme_blank,
    theme_capped,
    theme_this,
    theme_tokens,
    verify_pdf_fonts,
)
from .utils import (
    clip_symmetric_range,
    fmt_p,
    p_stars,
    standardise,
    to_percent,
    wilson_ci,
)
from .visual_colors import ColorSwatchHTML, visual_colors

__version__ = "0.2.0"

__all__ = [
    "__version__",
    "SLATE",
    "R_SLATE",
    "BLACK_TOKENS",
    "PRESETS",
    "theme_tokens",
    "register_arial",
    "configure_style",
    "apply_style",
    "style_context",
    "verify_pdf_fonts",
    "enclose_limits",
    "theme_this",
    "theme_capped",
    "style_capped_axes",
    "cap_figure_axes",
    "theme_blank",
    "draw_embedding_axes",
    "style_strip",
    "no_legend",
    "no_margin",
    "no_x_text",
    "no_y_text",
    "major_grid",
    "chinese_colors",
    "chinese_color_sets",
    "ChineseColors",
    "chinese_palettes",
    "palette_colors",
    "show_palettes",
    "col2hex",
    "adjust_colors",
    "blend_colors",
    "rgba_to_rgb",
    "blend_two_colors",
    "blend_rgb_list",
    "simple_colors",
    "get_colors",
    "visual_colors",
    "ColorSwatchHTML",
    "contrast_text",
    "halo_text",
    "resolve_dimensions",
    "figure_preset",
    "style_patchwork",
    "save_figure",
    "add_panel_label",
    "add_fig_label",
    "place_legend",
    "invert_png",
    "invert_svg",
    "invert_figures",
    "to_percent",
    "standardise",
    "clip_symmetric_range",
    "wilson_ci",
    "p_stars",
    "fmt_p",
]
