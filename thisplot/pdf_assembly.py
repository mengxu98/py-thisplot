from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from typing import Dict, List, Optional, Sequence, Tuple, Union


_TEX_BINS = (
    "/Library/TeX/texbin",
    str(Path.home() / ".local" / "TinyTeX" / "bin" / "x86_64-linux"),
    str(Path.home() / ".local" / "TinyTeX" / "bin" / "universal-darwin"),
    "/opt/homebrew/bin",
    "/usr/local/bin",
)


@dataclass(frozen=True)
class PdfPanel:
    """Specification for placing one PDF panel in an assembled composite figure."""

    panel_id: str
    x: float
    y: float
    width: float
    source: Union[Path, str]
    label_x: Optional[float] = None
    label_y: Optional[float] = None
    crop: bool = False
    height: Optional[float] = None
    label: Optional[str] = None


def _tool_env(work_dir: Path) -> Dict[str, str]:
    env = dict(os.environ)
    existing = [p for p in _TEX_BINS if Path(p).is_dir()]
    tinytex_root = Path.home() / ".local" / "TinyTeX" / "bin"
    if tinytex_root.is_dir():
        for child in sorted(tinytex_root.iterdir()):
            if child.is_dir() and str(child) not in existing:
                existing.append(str(child))
    env["PATH"] = os.pathsep.join(existing + [env.get("PATH", "")])
    env["TMPDIR"] = str(work_dir)
    return env


def _find_tool(name: str, env: Dict[str, str]) -> str:
    found = shutil.which(name, path=env["PATH"])
    if not found:
        raise RuntimeError(f"Required tool not found on PATH: {name}")
    return found


def crop_pdf_tight(pdf_path: Union[str, Path], margins: str = "1 1 1 1") -> Path:
    """Tightly crop a PDF in place using ``pdfcrop`` with isolated temporary files."""
    target = Path(pdf_path)
    with tempfile.TemporaryDirectory(prefix="thisplot_crop_") as td:
        work = Path(td)
        env = _tool_env(work)
        pdfcrop = _find_tool("pdfcrop", env)
        out_tmp = work / target.name
        subprocess.run(
            [pdfcrop, "--margins", margins, str(target), str(out_tmp)],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
        )
        shutil.copy2(out_tmp, target)
    return target


def measure_aspect(pdf_path: Union[str, Path]) -> float:
    """Measure the height-to-width aspect ratio of a PDF via ``pdfinfo``."""
    target = Path(pdf_path)
    env = _tool_env(target.parent)
    pdfinfo = _find_tool("pdfinfo", env)
    res = subprocess.run(
        [pdfinfo, str(target)],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
    )
    for line in res.stdout.splitlines():
        if line.startswith("Page size:"):
            nums = [float(x) for x in re.findall(r"[0-9]+(?:\.[0-9]+)?", line)]
            if len(nums) >= 2:
                return nums[1] / nums[0]
    raise RuntimeError(f"Unable to parse page size from pdfinfo for {target}")


def layout_equal_height_row(
    panel_paths: Sequence[Union[str, Path]],
    x_left: float = 6.0,
    x_right: float = 180.0,
    gap_col: float = 5.5,
) -> Tuple[float, List[Tuple[float, float]]]:
    """Compute equal-height horizontal positions ``(x, width)`` in mm for a row of PDFs."""
    n = len(panel_paths)
    if n == 0:
        raise ValueError("panel_paths must not be empty")
    usable_w = (x_right - x_left) - gap_col * (n - 1)
    aspects = [measure_aspect(p) for p in panel_paths]
    inv_sum = sum(1.0 / a for a in aspects)
    h_row = usable_w / inv_sum
    widths = [h_row / a for a in aspects]
    coords: List[Tuple[float, float]] = []
    cur_x = x_left
    for w in widths:
        coords.append((cur_x, w))
        cur_x += w + gap_col
    return h_row, coords


def assemble_pdf_figure(
    stem: str,
    page: Tuple[float, float],
    panels: Sequence[PdfPanel],
    out_dir: Union[str, Path],
    *,
    png_dpi: Optional[int] = 300,
    panel_margins: str = "3 3 3 3",
    page_margins: str = "6 6 6 6",
    font: str = "Arial",
    label_size: float = 10.0,
    label_dx: float = 3.6,
) -> Path:
    """Assemble vector PDF panels onto a millimeter-scale canvas with XeLaTeX/TikZ."""
    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="thisplot_composite_") as td:
        work = Path(td)
        cropped_dir = work / "cropped"
        cropped_dir.mkdir(parents=True, exist_ok=True)
        env = _tool_env(work)
        pdfcrop = _find_tool("pdfcrop", env)
        xelatex = _find_tool("xelatex", env)
        pdftoppm = _find_tool("pdftoppm", env) if png_dpi is not None else None

        panel_files: Dict[str, Path] = {}
        for p in panels:
            if p.panel_id in panel_files:
                raise ValueError(f"Duplicate panel_id in {stem}: {p.panel_id!r}")
            src = Path(p.source)
            dst = cropped_dir / f"{stem}_{p.panel_id}.pdf"
            if p.crop:
                subprocess.run(
                    [pdfcrop, "--margins", panel_margins, str(src), str(dst)],
                    check=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    env=env,
                )
            else:
                shutil.copy2(src, dst)
            panel_files[p.panel_id] = dst

        page_w, page_h = page
        node_lines: List[str] = []
        for p in panels:
            lx = p.x - label_dx if p.label_x is None else p.label_x
            ly = p.y if p.label_y is None else p.label_y
            src_posix = panel_files[p.panel_id].resolve().as_posix()
            dims = f"width={p.width:.3f}mm"
            if p.height is not None:
                dims += f",height={p.height:.3f}mm,keepaspectratio"
            node_lines.append(
                f"  \\node[anchor=north west,inner sep=0pt] at ({p.x:.3f},{p.y:.3f}) "
                f"{{\\includegraphics[{dims}]{{\\detokenize{{{src_posix}}}}}}};"
            )
            label_text = p.panel_id if p.label is None else p.label
            if label_text:
                node_lines.append(
                    f"  \\panellabel{{{lx:.3f}}}{{{ly:.3f}}}{{{label_text}}}"
                )

        tex_lines = [
            "\\documentclass{article}",
            f"\\usepackage[paperwidth={page_w:.3f}mm,paperheight={page_h:.3f}mm,margin=0mm]{{geometry}}",
            "\\usepackage{fontspec}",
            f"\\setsansfont{{{font}}}",
            "\\usepackage{graphicx}",
            "\\usepackage{tikz}",
            "\\pagestyle{empty}",
            "\\setlength{\\parindent}{0pt}",
            "\\newcommand{\\panellabel}[3]{%",
            (
                f"  \\node[anchor=north west,inner sep=0pt,font=\\sffamily\\bfseries"
                f"\\fontsize{{{label_size:g}}}{{{label_size:g}}}\\selectfont] at (#1,#2) {{#3}};%"
            ),
            "}",
            "\\begin{document}",
            "\\noindent",
            "\\begin{tikzpicture}[x=1mm,y=1mm]",
            f"  \\useasboundingbox (0,0) rectangle ({page_w:.3f},{page_h:.3f});",
            *node_lines,
            "\\end{tikzpicture}",
            "\\end{document}",
        ]
        tex_path = work / f"{stem}.tex"
        tex_path.write_text("\n".join(tex_lines) + "\n", encoding="utf-8")

        subprocess.run(
            [
                xelatex,
                "-halt-on-error",
                "-interaction=nonstopmode",
                f"-output-directory={work}",
                str(tex_path),
            ],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
        )

        compiled_pdf = work / f"{stem}.pdf"
        out_pdf = out_root / f"{stem}.pdf"
        subprocess.run(
            [pdfcrop, "--margins", page_margins, str(compiled_pdf), str(out_pdf)],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
        )
        if pdftoppm is not None and png_dpi is not None:
            out_png_prefix = out_root / stem
            subprocess.run(
                [
                    pdftoppm,
                    "-png",
                    "-r",
                    str(png_dpi),
                    "-singlefile",
                    str(out_pdf),
                    str(out_png_prefix),
                ],
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
            )
    return out_pdf
