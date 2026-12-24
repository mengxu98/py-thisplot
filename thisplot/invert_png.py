from __future__ import annotations

from pathlib import Path
from typing import Optional, Union

import matplotlib.image as mpimg
import numpy as np


def _invert_pixels(image: np.ndarray) -> np.ndarray:
    arr = np.asarray(image)
    is_int = np.issubdtype(arr.dtype, np.integer)
    max_val = float(np.iinfo(arr.dtype).max) if is_int else 1.0
    out = arr.copy()
    if out.ndim < 3:
        out = max_val - out
    else:
        n_rgb = 3 if out.shape[2] > 2 else 1
        out[..., :n_rgb] = max_val - out[..., :n_rgb]
    return out.astype(arr.dtype) if is_int else np.clip(out, 0.0, 1.0)


def invert_png(
    path: Union[str, Path],
    output: Optional[Union[str, Path]] = None,
    quiet: bool = False,
) -> Path:
    src = Path(path)
    if not src.is_file():
        raise FileNotFoundError(f"Input file does not exist: {src}")

    if output is None:
        if src.suffix.lower() == ".png":
            dst = src.with_name(f"{src.stem}-dark.png")
        else:
            dst = src.with_name(f"{src.name}-dark.png")
    else:
        dst = Path(output)
    dst.parent.mkdir(parents=True, exist_ok=True)

    img = mpimg.imread(str(src))
    inv = _invert_pixels(img)
    mpimg.imsave(str(dst), inv, format="png")
    if not quiet:
        print(f"Wrote {dst}", flush=True)
    return dst
