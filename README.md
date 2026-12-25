# py-thisplot

[![Python Check](https://github.com/mengxu98/py-thisplot/actions/workflows/python-check.yaml/badge.svg)](https://github.com/mengxu98/py-thisplot/actions/workflows/python-check.yaml)

Python / Matplotlib companion to [thisplot](https://github.com/mengxu98/thisplot) for publication-ready Slate `theme_capped` axes, Arial typography, Chinese traditional colors, dark-mode figure inversion, and vector/raster export.

## Installation

```bash
pip install git+https://github.com/mengxu98/py-thisplot.git
```

## Quick Start

Daily plotting uses automatic font fallback when Arial is not installed:

```python
import thisplot as tp

tp.configure_style()
cols = tp.palette_colors(4, palette="Chinese")

fig = tp.figure_preset("overview")
ax = fig.add_subplot(111)
ax.scatter([1.2, 4.7, 8.3], [11.0, 27.5, 43.2], color=cols[0])
tp.theme_capped(ax, enclose="both", grid="both")
tp.style_patchwork(fig, tag_levels="a")
tp.save_figure(fig, "figures/fig1_example")
```

<img src="https://raw.githubusercontent.com/mengxu98/figures/main/thisplot/py-thisplot.svg#gh-light-mode-only" alt="py-thisplot overview"/>
<img src="https://raw.githubusercontent.com/mengxu98/figures/main/thisplot/py-thisplot-dark.svg#gh-dark-mode-only" alt="py-thisplot overview"/>

## Submission Font Check

For journal submission where embedded Arial must be verified, install authentic Arial TrueType fonts and `pdffonts` (`poppler`), then enable `strict_arial=True` and `check_fonts=True`:

```python
tp.configure_style(strict_arial=True)
tp.save_figure(fig, "figures/fig1_submission", check_fonts=True)
```

`verify_pdf_fonts()` reports `status` as `"passed"`, `"failed"` (fallback or non-Arial fonts embedded), or `"unchecked"` (`pdffonts` unavailable, with `ok=False`). When `check_fonts=True`, both `"unchecked"` and `"failed"` raise `RuntimeError`.
