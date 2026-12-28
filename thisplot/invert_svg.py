from __future__ import annotations

import base64
import io
from pathlib import Path
import re
from typing import Dict, Mapping, Optional, Union

import matplotlib.image as mpimg

from .invert_png import _invert_pixels

_COLOR_ATTRS = {
    "fill",
    "stroke",
    "color",
    "stop-color",
    "flood-color",
    "lighting-color",
}
_HEX_RE = re.compile(r"^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
_TOKEN_RE = re.compile(
    r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|"
    r"rgba?\(\s*[0-9.]+%?\s*,\s*[0-9.]+%?\s*,\s*[0-9.]+%?(?:\s*,\s*[0-9.]+%?)?\s*\)"
)
_TAG_RE = re.compile(r"<([A-Za-z_][\w.:-]*)((?:\"[^\"]*\"|'[^']*'|[^'\">])*)>")
_ATTR_RE = re.compile(r"([A-Za-z_:][\w.:-]*)(\s*=\s*)(\"[^\"]*\"|'[^']*')")
_STYLE_TAG_RE = re.compile(
    r"(<style\b[^>]*>)(.*?)(</style\s*>)", re.IGNORECASE | re.DOTALL
)
_PNG_B64_RE = re.compile(r"(data:image/png;base64,)([A-Za-z0-9+/=\s]+)", re.IGNORECASE)


def _norm_hex(h: str) -> str:
    s = h.strip().lower()
    if len(s) == 4:
        return f"#{s[1] * 2}{s[2] * 2}{s[3] * 2}"
    return s


def _invert_hex(h: str) -> str:
    nh = _norm_hex(h)
    r = 255 - int(nh[1:3], 16)
    g = 255 - int(nh[3:5], 16)
    b = 255 - int(nh[5:7], 16)
    return f"#{r:02x}{g:02x}{b:02x}"


def _invert_rgb_comp(comp: str) -> str:
    c = comp.strip()
    if c.endswith("%"):
        val_s = c[:-1]
        digits = len(val_s.split(".")[1]) if "." in val_s else 0
        inv = 100.0 - float(val_s)
        return f"{inv:.{digits}f}%"
    digits = len(c.split(".")[1]) if "." in c else 0
    inv = 255.0 - float(c)
    return f"{inv:.{digits}f}"


def _invert_rgb(token: str) -> str:
    is_rgba = token.lower().startswith("rgba")
    inner = token[token.find("(") + 1 : -1]
    parts = [p.strip() for p in inner.split(",")]
    rgb = [_invert_rgb_comp(p) for p in parts[:3]]
    if len(parts) > 3:
        rgb.append(parts[3])
    prefix = "rgba" if is_rgba else "rgb"
    return f"{prefix}({', '.join(rgb)})"


def _map_token(token: str, cmap: Dict[str, str]) -> str:
    if token.startswith("#"):
        return cmap.get(_norm_hex(token), token)
    inner = token[token.find("(") + 1 : -1]
    parts = [p.strip() for p in inner.split(",")]
    vals = []
    for p in parts[:3]:
        v = float(p[:-1]) / 100.0 if p.endswith("%") else float(p) / 255.0
        if v < 0.0 or v > 1.0:
            return token
        vals.append(int(round(v * 255)))
    key = f"#{vals[0]:02x}{vals[1]:02x}{vals[2]:02x}"
    rep = cmap.get(key)
    if rep is None:
        return token
    if len(parts) == 3:
        return rep
    rr, gg, bb = int(rep[1:3], 16), int(rep[3:5], 16), int(rep[5:7], 16)
    return f"rgba({rr}, {gg}, {bb}, {parts[3]})"


def _replace_tokens(text: str, cmap: Optional[Dict[str, str]]) -> str:
    def _sub(m: re.Match) -> str:
        tok = m.group(0)
        if cmap is not None:
            return _map_token(tok, cmap)
        return _invert_hex(tok) if tok.startswith("#") else _invert_rgb(tok)

    return _TOKEN_RE.sub(_sub, text)


def _invert_embedded_pngs(svg: str) -> str:
    def _sub(m: re.Match) -> str:
        prefix, b64_data = m.group(1), m.group(2)
        raw = base64.b64decode(re.sub(r"\s+", "", b64_data))
        img = mpimg.imread(io.BytesIO(raw), format="png")
        inv = _invert_pixels(img)
        buf = io.BytesIO()
        mpimg.imsave(buf, inv, format="png")
        encoded = base64.b64encode(buf.getvalue()).decode("ascii")
        return prefix + encoded

    return _PNG_B64_RE.sub(_sub, svg)


def invert_svg(
    path: Union[str, Path],
    output: Optional[Union[str, Path]] = None,
    *,
    default_fill: Optional[str] = "#ffffff",
    invert_raster: bool = True,
    quiet: bool = False,
    color_map: Optional[Mapping[str, str]] = None,
    return_string: bool = False,
) -> Union[Path, str]:
    src = Path(path)
    if not src.is_file():
        raise FileNotFoundError(f"Input file does not exist: {src}")

    norm_map: Optional[Dict[str, str]] = None
    if color_map is not None:
        norm_map = {}
        for k, v in color_map.items():
            if not (_HEX_RE.match(k.strip()) and _HEX_RE.match(v.strip())):
                raise ValueError("color_map keys and values must be #RGB or #RRGGBB")
            nk = _norm_hex(k)
            if nk in norm_map:
                raise ValueError(f"Duplicate source color in color_map: {k}")
            norm_map[nk] = _norm_hex(v)
        if default_fill == "#ffffff":
            default_fill = None

    svg = src.read_text(encoding="utf-8")

    def _rewrite_tag(m: re.Match) -> str:
        tname, body = m.group(1), m.group(2)

        def _rewrite_attr(am: re.Match) -> str:
            aname, eq, val = am.group(1), am.group(2), am.group(3)
            if aname in _COLOR_ATTRS or aname == "style":
                return f"{aname}{eq}{_replace_tokens(val, norm_map)}"
            return am.group(0)

        return f"<{tname}{_ATTR_RE.sub(_rewrite_attr, body)}>"

    out_svg = _TAG_RE.sub(_rewrite_tag, svg)
    out_svg = _STYLE_TAG_RE.sub(
        lambda m: m.group(1) + _replace_tokens(m.group(2), norm_map) + m.group(3),
        out_svg,
    )
    if invert_raster and norm_map is None:
        out_svg = _invert_embedded_pngs(out_svg)

    if default_fill is not None:
        m_root = re.search(r"<svg\b[^>]*>", out_svg)
        if m_root and "fill=" not in m_root.group(0):
            out_svg = re.sub(r"<svg\b", f'<svg fill="{default_fill}"', out_svg, count=1)

    if return_string:
        return out_svg

    if output is None:
        if src.suffix.lower() == ".svg":
            dst = src.with_name(f"{src.stem}-dark.svg")
        else:
            dst = src.with_name(f"{src.name}-dark.svg")
    else:
        dst = Path(output)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(out_svg, encoding="utf-8")
    if not quiet:
        print(f"Wrote {dst}", flush=True)
    return dst
