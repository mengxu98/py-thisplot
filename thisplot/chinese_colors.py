from __future__ import annotations

from functools import lru_cache
import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple


@lru_cache(maxsize=1)
def _load_raw_data() -> Dict[str, object]:
    data_path = Path(__file__).resolve().parent / "data" / "chinese_colors.json"
    return json.loads(data_path.read_text(encoding="utf-8"))


def chinese_colors_records() -> List[Dict[str, object]]:
    return [dict(row) for row in _load_raw_data()["colors"]]


def chinese_color_sets() -> Dict[str, List[str]]:
    raw_sets: Dict[str, List[str]] = _load_raw_data()["color_sets"]
    return {k: list(v) for k, v in raw_sets.items()}


chinese_colors: List[Dict[str, object]] = chinese_colors_records()


class ChineseColors:
    def __init__(self) -> None:
        self.colors: List[Dict[str, object]] = chinese_colors_records()
        self.color_sets: Dict[str, List[str]] = chinese_color_sets()
        self.categories: List[str] = []
        cat_indices: Dict[str, List[int]] = {}
        for idx, row in enumerate(self.colors):
            cat = str(row["category"])
            if cat not in cat_indices:
                self.categories.append(cat)
                cat_indices[cat] = []
            cat_indices[cat].append(idx)

        self.sub_palettes: Dict[str, List[str]] = {}
        self.main_palettes: Dict[str, List[str]] = {}
        for cat, idxs in cat_indices.items():
            n = len(idxs)
            if n <= 20:
                splits = [idxs]
            elif n <= 50:
                m = math.ceil(n / 2)
                splits = [idxs[:m], idxs[m:]]
            elif n <= 100:
                t1 = math.ceil(n / 3)
                t2 = math.ceil(2 * n / 3)
                splits = [idxs[:t1], idxs[t1:t2], idxs[t2:]]
            else:
                q1 = math.ceil(n / 4)
                q2 = math.ceil(2 * n / 4)
                q3 = math.ceil(3 * n / 4)
                splits = [idxs[:q1], idxs[q1:q2], idxs[q2:q3], idxs[q3:]]

            cat_hexes: List[str] = []
            for s_idx, sub in enumerate(splits, start=1):
                hexes = [str(self.colors[i]["hex"]) for i in sub]
                key = f"{cat}{s_idx}"
                self.sub_palettes[key] = hexes
                setattr(self, key, hexes)
                cat_hexes.extend(hexes)
            self.main_palettes[cat] = cat_hexes
            setattr(self, cat, cat_hexes)

    def visual_colors(
        self,
        loc_range: Tuple[int, int] = (1, 1058),
        num_per_row: int = 30,
        title: Optional[str] = None,
        name_type: str = "pinyin",
    ):
        from .visual_colors import visual_colors as _visual_colors

        if name_type not in ("pinyin", "chinese", "rgb", "hex"):
            raise ValueError(
                "name_type must be one of 'pinyin', 'chinese', 'rgb', 'hex'"
            )

        n_total = len(self.colors)
        start = 1 if loc_range[0] <= 0 else max(1, int(loc_range[0]))
        end = n_total if loc_range[1] <= 0 else min(n_total, int(loc_range[1]))
        subset = self.colors[start - 1 : end]
        hexes = [str(r["hex"]) for r in subset]
        if name_type == "chinese":
            names = [str(r["name_ch"]) for r in subset]
        elif name_type == "rgb":
            names = [str(r["rgb"]) for r in subset]
        elif name_type == "hex":
            names = list(hexes)
        else:
            names = [str(r["name"]) for r in subset]

        return _visual_colors(
            colors=hexes,
            names=names,
            num_per_row=num_per_row,
            title=title,
            label_mode=name_type,
        )

    def __repr__(self) -> str:
        lines = [f"Chinese Traditional Colors System (Total {len(self.colors)} colors)"]
        for cat in sorted(self.main_palettes):
            lines.append(f"  - {cat}: {len(self.main_palettes[cat])} colors")
        return "\n".join(lines)
