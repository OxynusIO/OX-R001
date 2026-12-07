"""Model-free tile statistics for ink-like texture in surface volumes.

Features per square tile of a surface volume [layers, H, W] (uint8):
- ``tophat``: fraction of pixels in the face slab whose white top-hat exceeds median + k*MAD
  (bright, compact structures such as crackle);
- ``hp_energy``: band-pass (difference-of-Gaussians) energy of the face slab;
- ``face_contrast``: mean of the face slab minus mean of slabs `offset` layers away (signal locked to one face).
Intended as a ranking aid with explicit positive/negative controls, not as an ink detector.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage


def tile_features(vol: np.ndarray, face: int, half: int = 1, offset: int = 5, tile: int = 64,
                  k: float = 4.0, valid: np.ndarray | None = None) -> dict[str, np.ndarray]:
    """Return per-tile feature maps of shape [H // tile, W // tile]; NaN where the tile is < 50% valid."""
    v = vol.astype(np.float32)
    slab = v[max(face - half, 0):face + half + 1].mean(0)
    lo = v[max(face - offset - half, 0):max(face - offset + half + 1, 1)].mean(0)
    hi = v[min(face + offset - half, len(v) - 1):face + offset + half + 1].mean(0)
    th = slab - ndimage.grey_opening(slab, size=(9, 9))
    med = np.median(th)
    mad = np.median(np.abs(th - med)) + 1e-6
    bright = th > med + k * mad
    dog = ndimage.gaussian_filter(slab, 1.5) - ndimage.gaussian_filter(slab, 6.0)
    contrast = slab - 0.5 * (lo + hi)
    rows, cols = slab.shape[0] // tile, slab.shape[1] // tile
    ok = np.ones(slab.shape, bool) if valid is None else valid

    def pool(x: np.ndarray) -> np.ndarray:
        x = x[:rows * tile, :cols * tile].reshape(rows, tile, cols, tile)
        m = ok[:rows * tile, :cols * tile].reshape(rows, tile, cols, tile)
        s = (x * m).sum((1, 3))
        n = m.sum((1, 3))
        with np.errstate(invalid="ignore", divide="ignore"):
            out = s / n
        out[n < 0.5 * tile * tile] = np.nan
        return out

    return {"tophat": pool(bright.astype(np.float32)), "hp_energy": pool(dog ** 2), "face_contrast": pool(contrast)}


def auc(score: np.ndarray, label: np.ndarray) -> float:
    """Rank-based ROC AUC (Mann-Whitney), ignoring NaN scores."""
    m = np.isfinite(score)
    s, y = score[m], label[m].astype(bool)
    if y.all() or not y.any():
        return float("nan")
    order = np.argsort(s, kind="mergesort")
    ranks = np.empty(len(s))
    ranks[order] = np.arange(1, len(s) + 1)
    _, inv, cnt = np.unique(s, return_inverse=True, return_counts=True)
    sums = np.bincount(inv, ranks)
    ranks = (sums / cnt)[inv]
    n1 = y.sum()
    n0 = len(y) - n1
    return float((ranks[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))
