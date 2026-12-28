from __future__ import annotations

import html
from pathlib import Path
import re
from typing import Optional, Sequence, Union

from matplotlib.colors import to_rgb

_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_HEX_RE = re.compile(r"^#[A-Fa-f0-9]{6}$")
_RGB_RE = re.compile(r"^\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*\)$")


class ColorSwatchHTML:
    def __init__(self, markup: str) -> None:
        self.html = markup

    def _repr_html_(self) -> str:
        return self.html

    def __str__(self) -> str:
        return self.html

    def save(self, path: Union[str, Path]) -> Path:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(self.html, encoding="utf-8")
        return out


def _detect_label_mode(texts: Sequence[str]) -> str:
    valid = [t for t in texts if t]
    if not valid:
        return "hex"
    if all(_CJK_RE.search(t) for t in valid):
        return "chinese"
    if all(_HEX_RE.match(t) for t in valid):
        return "hex"
    if all(_RGB_RE.match(t) for t in valid):
        return "rgb"
    return "pinyin"


def _text_color_for(color: str) -> str:
    r, g, b = to_rgb(color)
    return "#000000" if (0.299 * r + 0.587 * g + 0.114 * b) > 0.5 else "#FFFFFF"


def visual_colors(
    colors: Sequence[str],
    names: Optional[Sequence[str]] = None,
    num_per_row: int = 30,
    title: Optional[str] = None,
    label_mode: str = "auto",
) -> ColorSwatchHTML:
    cols = [str(c) for c in colors]
    if not cols:
        raise ValueError("No colors provided")
    if label_mode not in ("auto", "chinese", "pinyin", "rgb", "hex"):
        raise ValueError(
            "label_mode must be one of 'auto', 'chinese', 'pinyin', 'rgb', 'hex'"
        )

    if names is None:
        labels = list(cols)
    else:
        labels = [str(x) for x in names]
        if len(labels) < len(cols):
            labels.extend(cols[len(labels) :])
        else:
            labels = labels[: len(cols)]

    mode = _detect_label_mode(labels) if label_mode == "auto" else label_mode
    rows_html = []
    for start in range(0, len(cols), max(1, int(num_per_row))):
        chunk_c = cols[start : start + num_per_row]
        chunk_l = labels[start : start + num_per_row]
        tds = []
        for c, lbl in zip(chunk_c, chunk_l):
            tc = _text_color_for(c)
            if mode == "chinese" and _CJK_RE.search(lbl):
                content = "<br>".join(html.escape(ch) for ch in lbl)
                t_style = (
                    f"color:{tc};font-size:8.5px;line-height:1.08;font-weight:500;"
                    "font-family:'Noto Sans SC','PingFang SC','Microsoft YaHei',sans-serif;"
                    "display:block;text-align:center;width:100%;"
                )
            else:
                content = html.escape(lbl)
                t_style = (
                    f"color:{tc};font-size:9px;line-height:1;font-weight:500;"
                    "font-family:Arial,sans-serif;white-space:nowrap;"
                    "writing-mode:vertical-rl;transform:rotate(180deg);text-align:center;"
                )
            td = (
                f'<td style="padding:2px;width:21px;height:50px;border-radius:3px;'
                f'background:{html.escape(c)};text-align:center;vertical-align:middle;">'
                f'<div style="{t_style}">{content}</div></td>'
            )
            tds.append(td)
        rows_html.append("<tr>" + "".join(tds) + "</tr>")

    header = ""
    if title:
        header = (
            '<div style="font-family:Arial,sans-serif;font-size:13px;font-weight:600;margin-bottom:4px;">'
            f"{html.escape(title)}</div>"
        )
    markup = (
        '<div style="padding:12px;border-radius:10px;border:1px solid rgba(0,0,0,0.1);display:inline-block;">'
        f'{header}<table style="border-collapse:separate;border-spacing:3px;"><tbody>'
        + "".join(rows_html)
        + "</tbody></table></div>"
    )
    return ColorSwatchHTML(markup)
