from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Union

from matplotlib.axes import Axes
from matplotlib.colors import to_hex
from matplotlib.figure import Figure

from .chinese_colors import chinese_colors_records
from .palettes import chinese_palettes


def _extract_matplotlib_hexes(obj: Union[Figure, Axes]) -> List[str]:
    axes = obj.axes if isinstance(obj, Figure) else [obj]
    found: List[str] = []

    def _add(col) -> None:
        if col is None:
            return
        try:
            hx = to_hex(col, keep_alpha=False).upper()
            if hx not in found:
                found.append(hx)
        except Exception:
            pass

    for ax in axes:
        for line in ax.lines:
            _add(line.get_color())
        for patch in ax.patches:
            _add(patch.get_facecolor())
        for coll in ax.collections:
            for fc in coll.get_facecolors():
                _add(tuple(fc))
            for ec in coll.get_edgecolors():
                _add(tuple(ec))
    return found


def get_colors(
    *queries: object,
    palettes: Optional[Sequence[str]] = None,
) -> List[Dict[str, object]]:
    records = chinese_colors_records()
    all_pals = chinese_palettes()

    if palettes is not None:
        missing = [p for p in palettes if p not in all_pals]
        if missing:
            raise ValueError(f"No matching Chinese palettes found for: {missing}")
        active_pals = {p: all_pals[p] for p in palettes}
    else:
        active_pals = all_pals

    by_hex = {str(r["hex"]).upper(): r for r in records}
    pal_membership: Dict[str, List[str]] = {}
    for pname, cols in active_pals.items():
        for c in cols:
            hx = str(c).upper()
            pal_membership.setdefault(hx, [])
            if pname not in pal_membership[hx]:
                pal_membership[hx].append(pname)

    plot_objs = [q for q in queries if isinstance(q, (Figure, Axes))]
    if plot_objs:
        hexes: List[str] = []
        for obj in plot_objs:
            for hx in _extract_matplotlib_hexes(obj):
                if hx not in hexes:
                    hexes.append(hx)
        if palettes is not None:
            allowed = set(pal_membership.keys())
            hexes = [hx for hx in hexes if hx in allowed]
        out_rows: List[Dict[str, object]] = []
        for hx in hexes:
            rec = by_hex.get(hx)
            out_rows.append(
                {
                    "color": hx,
                    "name": rec["name_ch"] if rec else hx,
                    "pinyin": rec["name"] if rec else "",
                    "palettes": ", ".join(pal_membership.get(hx, [])),
                }
            )
        return out_rows

    if not queries:
        if palettes is not None:
            out: List[Dict[str, object]] = []
            seen: set[str] = set()
            for pname in palettes:
                for c in active_pals[pname]:
                    hx = str(c).upper()
                    if hx in seen:
                        continue
                    seen.add(hx)
                    rec = dict(
                        by_hex.get(
                            hx, {"hex": hx, "name": hx, "name_ch": hx, "rgb": ""}
                        )
                    )
                    rec["palettes"] = ", ".join(pal_membership.get(hx, []))
                    out.append(rec)
            return out
        return [dict(r) for r in records]

    flat_queries: List[object] = []
    for q in queries:
        if isinstance(q, (list, tuple, range)):
            flat_queries.extend(q)
        else:
            flat_queries.append(q)

    matched: List[Dict[str, object]] = []
    seen_keys: set[str] = set()

    def _append(row: Dict[str, object]) -> None:
        hx = str(row["hex"]).upper()
        key = f"{row.get('num', '')}:{hx}"
        if key in seen_keys:
            return
        seen_keys.add(key)
        copy = dict(row)
        copy["palettes"] = ", ".join(pal_membership.get(hx, []))
        matched.append(copy)

    allowed_hexes = set(pal_membership.keys()) if palettes is not None else None

    for q in flat_queries:
        if isinstance(q, int):
            for r in records:
                if int(r["num"]) == q:
                    if allowed_hexes is None or str(r["hex"]).upper() in allowed_hexes:
                        _append(r)
            continue
        qs = str(q).strip()
        if qs in active_pals:
            for c in active_pals[qs]:
                hx = str(c).upper()
                rec = by_hex.get(
                    hx,
                    {
                        "num": None,
                        "name": hx,
                        "name_ch": hx,
                        "rgb": "",
                        "hex": hx,
                        "category": "",
                        "category_ch": "",
                    },
                )
                _append(rec)
            continue
        ql = qs.lower()
        for r in records:
            hx = str(r["hex"]).upper()
            if allowed_hexes is not None and hx not in allowed_hexes:
                continue
            if (
                ql == hx.lower()
                or ql == str(r["name"]).lower()
                or qs == str(r["name_ch"])
                or ql == str(r["category"]).lower()
                or qs == str(r["category_ch"])
            ):
                _append(r)
    return matched
