from __future__ import annotations

import re
from typing import Dict, List, Mapping, Optional, Sequence, Tuple, Union

from matplotlib.colors import LinearSegmentedColormap, to_rgb
import matplotlib.pyplot as plt
import numpy as np

from .chinese_colors import ChineseColors, chinese_color_sets, chinese_colors_records


def _ramp_hex(colors: Sequence[str], n: int) -> List[str]:
    if n <= 0:
        return []
    if n == 1:
        return [str(colors[0]).upper()]
    cmap = LinearSegmentedColormap.from_list("thisplot_ramp", list(colors), N=max(n, 2))
    out: List[str] = []
    for t in np.linspace(0.0, 1.0, n):
        r, g, b, _ = cmap(float(t))
        out.append(
            f"#{int(round(r * 255)):02X}{int(round(g * 255)):02X}{int(round(b * 255)):02X}"
        )
    return out


def _cap_first(name: str) -> str:
    return name[:1].upper() + name[1:] if name else name


def chinese_palettes(
    prefix: str = "Chinese",
    return_types: bool = False,
) -> Union[Dict[str, List[str]], Tuple[Dict[str, List[str]], Dict[str, str]]]:
    cc = ChineseColors()
    category_names = [
        "blue",
        "cyan",
        "green",
        "gray_brown",
        "orange",
        "purple",
        "red",
        "yellow",
    ]
    palettes: Dict[str, List[str]] = {}
    pal_types: Dict[str, str] = {}

    raw_by_cat: Dict[str, List[str]] = {}
    for name in category_names:
        cols = list(getattr(cc, name, []))
        raw_by_cat[name] = cols
        key = f"{prefix}{_cap_first(name)}"
        palettes[key] = list(cols)
        pal_types[key] = "discrete"

    seen_in: Dict[str, List[str]] = {}
    for name, cols in raw_by_cat.items():
        for c in cols:
            seen_in.setdefault(c, [])
            if name not in seen_in[c]:
                seen_in[c].append(name)
    for dup_c, cats in seen_in.items():
        if len(cats) > 1:
            keep = sorted(cats)[0]
            for drop_cat in cats:
                if drop_cat != keep:
                    key = f"{prefix}{_cap_first(drop_cat)}"
                    palettes[key] = [c for c in palettes[key] if c != dup_c]

    color_sets = chinese_color_sets()
    for set_name, cols in color_sets.items():
        palettes[set_name] = list(cols)
        pal_types[set_name] = "discrete"

    chinese_default = list(color_sets.get("Chinese", []))
    if not chinese_default:
        fallback_names = [
            "qunqing",
            "qingcong",
            "qianlaohuang",
            "jucheng",
            "feise",
            "zhuse",
            "cangcang",
            "tengluozi",
        ]
        by_name = {str(r["name"]): str(r["hex"]) for r in chinese_colors_records()}
        chinese_default = [by_name[nm] for nm in fallback_names]
    palettes["Chinese"] = chinese_default
    pal_types["Chinese"] = "discrete"

    palettes["ChineseContinuous"] = _ramp_hex(chinese_default, 256)
    pal_types["ChineseContinuous"] = "continuous"

    all_names = list(palettes.keys())
    special = [k for k in ("Chinese", "ChineseContinuous") if k in palettes]
    set_names = [k for k in all_names if re.match(r"^ChineseSet[0-9]+$", k)]
    set_names.sort(key=lambda s: int(s.replace("ChineseSet", "")))
    others = sorted(k for k in all_names if k not in special and k not in set_names)
    ordered_keys = special + set_names + others

    ordered = {k: palettes[k] for k in ordered_keys}
    ordered_types = {k: pal_types[k] for k in ordered_keys}
    if return_types:
        return ordered, ordered_types
    return ordered


def _is_missing(val: object) -> bool:
    return val is None or (isinstance(val, float) and np.isnan(val))


def palette_colors(
    x: Optional[Union[int, Sequence[object]]] = None,
    *,
    n: int = 100,
    palette: str = "Chinese",
    palcolor: Optional[Sequence[str]] = None,
    type: str = "auto",
    matched: bool = False,
    reverse: bool = False,
    NA_keep: bool = False,
    NA_color: str = "#CCCCCC",
) -> Union[List[str], Dict[object, str]]:
    pals, pal_types = chinese_palettes(return_types=True)
    if x is None:
        x_seq: List[object] = list(range(1, n + 1))
        eff_type = "continuous" if type == "auto" else type
    elif isinstance(x, int):
        x_seq = list(range(1, x + 1))
        n = x
        eff_type = "discrete" if type == "auto" else type
    else:
        x_seq = list(x)
        eff_type = type

    if palcolor is not None and len(palcolor) > 0:
        base_cols = list(palcolor)
        base_type = "discrete"
    else:
        if palette not in pals:
            raise ValueError(
                f"Invalid palette {palette!r}; only Chinese palettes are enabled: {sorted(pals.keys())}"
            )
        base_cols = list(pals[palette])
        base_type = pal_types[palette]

    if eff_type == "auto":
        non_na = [v for v in x_seq if not _is_missing(v)]
        if non_na and all(
            isinstance(v, (int, float, np.number)) and not isinstance(v, bool)
            for v in non_na
        ):
            eff_type = "continuous"
        else:
            eff_type = "discrete"
    elif eff_type not in ("discrete", "continuous"):
        raise ValueError("type must be 'auto', 'discrete', or 'continuous'")

    if eff_type == "discrete":
        levels: List[object] = []
        has_na = False
        for v in x_seq:
            if _is_missing(v):
                has_na = True
            elif v not in levels:
                levels.append(v)
        n_lvl = len(levels)
        if base_type == "continuous" or n_lvl > len(base_cols):
            assigned = _ramp_hex(base_cols, n_lvl)
        else:
            assigned = list(base_cols[:n_lvl])
        if reverse:
            assigned = list(reversed(assigned))

        if isinstance(x, int):
            return assigned

        mapping: Dict[object, str] = dict(zip(levels, assigned))
        if has_na and NA_keep:
            mapping["NA"] = NA_color
        if matched:
            return [NA_color if _is_missing(v) else mapping[v] for v in x_seq]
        return mapping

    non_na_num = [float(v) for v in x_seq if not _is_missing(v)]
    if not non_na_num:
        cols = [NA_color] * (len(x_seq) if matched else n)
        return cols
    ramp = _ramp_hex(base_cols, n)
    if reverse:
        ramp = list(reversed(ramp))
    if not matched:
        return ramp
    lo, hi = min(non_na_num), max(non_na_num)
    out: List[str] = []
    for v in x_seq:
        if _is_missing(v):
            out.append(NA_color)
        elif hi == lo:
            out.append(ramp[0])
        else:
            idx = int(round((float(v) - lo) / (hi - lo) * (n - 1)))
            idx = max(0, min(n - 1, idx))
            out.append(ramp[idx])
    return out


def show_palettes(
    palettes: Optional[
        Union[Mapping[str, Sequence[str]], Sequence[Sequence[str]]]
    ] = None,
    *,
    type: Sequence[str] = ("discrete", "continuous"),
    index: Optional[Sequence[int]] = None,
    palette_names: Optional[Sequence[str]] = None,
    return_names: bool = True,
    return_palettes: bool = False,
    ax=None,
    plot: bool = True,
):
    all_pals, pal_types = chinese_palettes(return_types=True)
    if palettes is not None:
        if isinstance(palettes, Mapping):
            selected = {str(k): list(v) for k, v in palettes.items()}
        else:
            selected = {str(i + 1): list(v) for i, v in enumerate(palettes)}
    else:
        allowed = {type} if isinstance(type, str) else set(type)
        selected = {k: v for k, v in all_pals.items() if pal_types[k] in allowed}

    keys = list(selected.keys())
    if index is not None:
        keys = [keys[i] for i in index if 0 <= i < len(keys)]
    if palette_names is not None:
        missing = [nm for nm in palette_names if nm not in selected]
        if missing:
            raise ValueError(f"Cannot find palettes: {missing}")
        keys = list(palette_names)
    selected = {k: selected[k] for k in keys}

    if plot and selected:
        n_rows = len(selected)
        created = ax is None
        if created:
            fig, ax = plt.subplots(figsize=(6.5, max(1.8, 0.32 * n_rows)), dpi=150)
        for row_idx, (name, cols) in enumerate(reversed(list(selected.items()))):
            m = max(len(cols), 1)
            w = 1.0 / m
            for j, c in enumerate(cols):
                ax.barh(
                    row_idx,
                    w,
                    left=j * w,
                    height=0.78,
                    color=to_rgb(c),
                    edgecolor="none",
                )
        ax.set_yticks(range(n_rows))
        ax.set_yticklabels(list(reversed(list(selected.keys()))), fontsize=7.0)
        ax.set_xlim(0.0, 1.0)
        ax.set_xticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.tick_params(axis="y", length=0)

    if return_palettes:
        return selected
    if return_names:
        return list(selected.keys())
    return None
