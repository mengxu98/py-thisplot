from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Sequence, Union

from .invert_png import invert_png
from .invert_svg import invert_svg


def _collect_files(
    paths: Sequence[Union[str, Path]],
    suffix: str = "-dark",
    recursive: bool = False,
) -> List[Path]:
    found: List[Path] = []
    seen: set[Path] = set()
    for p in paths:
        cur = Path(p)
        if cur.is_dir():
            it = cur.rglob("*") if recursive else cur.iterdir()
            for child in sorted(it):
                if child.is_file() and child.suffix.lower() in (".svg", ".png"):
                    resolved = child.resolve()
                    if resolved not in seen and not child.stem.endswith(suffix):
                        seen.add(resolved)
                        found.append(child)
        elif cur.is_file():
            resolved = cur.resolve()
            if resolved not in seen and not cur.stem.endswith(suffix):
                seen.add(resolved)
                found.append(cur)
        else:
            raise FileNotFoundError(f"Input path does not exist: {cur}")
    return found


def invert_figures(
    path: Union[str, Path, Sequence[Union[str, Path]]],
    output_dir: Optional[Union[str, Path]] = None,
    suffix: str = "-dark",
    recursive: bool = False,
    quiet: bool = False,
) -> List[Path]:
    paths = [path] if isinstance(path, (str, Path)) else list(path)
    files = _collect_files(paths, suffix=suffix, recursive=recursive)
    if not files:
        return []

    out_dir = Path(output_dir) if output_dir is not None else None
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)

    written: List[Path] = []
    for fp in files:
        ext = fp.suffix.lower()
        target_dir = fp.parent if out_dir is None else out_dir
        dark = target_dir / f"{fp.stem}{suffix}{ext}"
        if ext == ".svg":
            written.append(Path(invert_svg(fp, output=dark, quiet=quiet)))
        elif ext == ".png":
            written.append(invert_png(fp, output=dark, quiet=quiet))
    return written
