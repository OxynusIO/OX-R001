"""Controls for ink-detection evaluation: spatial splits, 3-D exclusion, blank papyrus, decoy labels, gap nulls.

Label convention (2-D render grid): ``ink`` is True where a stroke is labelled, ``trusted`` where the label
(ink or no ink) may be used. Surfaces are tifxyz-style vertex grids ``(h, w, 3)`` in level-0 voxels; vertices
that are non-finite or have ``z <= 0`` are invalid. See ``docs/methods-evaluation.md`` for how these are used.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree


def mm_to_px(mm: float, voxel_um: float) -> int:
    """Millimetres on the sheet to render pixels (renders at 1 px per voxel)."""
    return round(mm * 1000.0 / voxel_um)


def split_masks(trusted: np.ndarray, axis: str, val_fraction: Sequence[float],
                gap_px: int) -> tuple[np.ndarray, np.ndarray]:
    """Spatial train/validation split of a trusted-label mask, with a guard gap.

    The validation zone is the band ``[lo, hi)`` of the extent of the trusted labels along `axis` ('x' or 'y').
    `gap_px` on both sides of the band is removed from training. With ``gap_px >= patch size`` no supervised
    training patch can contain a validation pixel as input context. Returns ``(train, validation)``.
    """
    if axis not in ("x", "y"):
        raise ValueError("axis must be 'x' or 'y'")
    lo, hi = (float(v) for v in val_fraction)
    if not 0.0 <= lo < hi <= 1.0:
        raise ValueError(f"val_fraction must satisfy 0 <= lo < hi <= 1, got {val_fraction}")
    ax = 1 if axis == "x" else 0
    n = trusted.shape[ax]
    occupied = np.nonzero(trusted.any(axis=1 - ax))[0]
    if occupied.size == 0:
        raise ValueError("trusted mask is empty")
    first, extent = int(occupied[0]), int(occupied[-1]) + 1 - int(occupied[0])
    a, b = first + round(lo * extent), first + round(hi * extent)
    pos = np.arange(n)
    in_val = (pos >= a) & (pos < b)
    in_gap = (pos >= a - gap_px) & (pos < b + gap_px) & ~in_val
    shape = (1, n) if ax == 1 else (n, 1)
    return trusted & ~(in_val | in_gap).reshape(shape), trusted & in_val.reshape(shape)


def shift_labels(ink: np.ndarray, dy: int, dx: int) -> np.ndarray:
    """Decoy labels: the same strokes rolled by ``(dy, dx)`` pixels (stroke statistics kept, positions wrong).

    Caveat: text lines are periodic, so a fixed shift can land partly on real text; the decoy is not a pure null.
    """
    return np.roll(ink, (int(dy), int(dx)), axis=(0, 1))


def far_from_ink(ink: np.ndarray, trusted: np.ndarray, margin: int) -> np.ndarray:
    """Trusted pixels farther than `margin` pixels from every labelled stroke (blank papyrus by the labels)."""
    return trusted & (ndimage.distance_transform_edt(~ink.astype(bool)) > margin)


def choose_blank_strip(ink: np.ndarray, trusted: np.ndarray, size: Sequence[int], margin: int,
                       stride: int = 64) -> dict[str, Any]:
    """Pick a blank-papyrus window from labels alone, never from a model output.

    Rule: the first window (in y, x order on a `stride` grid) of ``size = (h, w)`` that is fully trusted and has
    no ink within `margin` px. If none exists, the least-inked fully trusted window is returned with
    ``clean = False`` so the caller can refuse it.
    """
    h, w = (int(v) for v in size)
    H, W = ink.shape
    if h > H or w > W:
        raise ValueError(f"blank strip {size} larger than image {ink.shape}")

    def box_sum(a: np.ndarray, y0: np.ndarray, x0: np.ndarray, off: int) -> np.ndarray:
        s = np.zeros((H + 1, W + 1), np.int64)
        s[1:, 1:] = np.cumsum(np.cumsum(a.astype(np.int64), 0), 1)
        ya, xa = np.clip(y0 - off, 0, H), np.clip(x0 - off, 0, W)
        yb, xb = np.clip(y0 + h + off, 0, H), np.clip(x0 + w + off, 0, W)
        return s[yb, xb] - s[ya, xb] - s[yb, xa] + s[ya, xa]

    ys, xs = np.meshgrid(np.arange(0, H - h + 1, stride), np.arange(0, W - w + 1, stride), indexing="ij")
    full = box_sum(trusted, ys, xs, 0) == h * w
    if not full.any():
        raise ValueError("no fully trusted window of the requested blank-strip size")
    inked = box_sum(ink, ys, xs, margin)
    clean = full & (inked == 0)
    cand = clean if clean.any() else full
    i = int(np.argmin(np.where(cand, inked, np.iinfo(np.int64).max)))
    y0, x0 = int(ys.flat[i]), int(xs.flat[i])
    return {"rect_px": [y0, y0 + h, x0, x0 + w], "clean": bool(clean.any()), "ink_px_within_margin": int(inked.flat[i])}


def exclusion_grid(train_xyz: np.ndarray, claim_xyz: np.ndarray, radius_vox: float) -> np.ndarray:
    """Vertices of a training surface within `radius_vox` (3-D) of any held-out / claim vertex.

    `train_xyz` is ``(h, w, 3)``, `claim_xyz` ``(n, 3)``, same volume and units. Invalid training vertices are
    marked excluded because their position is unknown. Use it to drop both supervision and CT input near a
    held-out sheet, including neighbouring windings that are close in 3-D but far apart on the flattened surface.
    """
    valid = np.isfinite(train_xyz).all(-1) & (train_xyz[..., 2] > 0)
    out = ~valid
    cv = claim_xyz[np.isfinite(claim_xyz).all(-1) & (claim_xyz[:, 2] > 0)]
    if len(cv) and valid.any():
        d, _ = cKDTree(cv).query(train_xyz[valid], k=1, distance_upper_bound=float(radius_vox))
        out[valid] = np.isfinite(d)
    return out


def grid_to_pixels(grid: np.ndarray, shape: Sequence[int], dilate: int = 1) -> np.ndarray:
    """Expand a per-vertex flag to the render pixel grid, dilated by `dilate` vertices to cover in-between pixels."""
    g = ndimage.binary_dilation(grid, iterations=dilate) if dilate > 0 else grid
    H, W = (int(v) for v in shape)
    yi = np.minimum((np.arange(H) * g.shape[0]) // H, g.shape[0] - 1)
    xi = np.minimum((np.arange(W) * g.shape[1]) // W, g.shape[1] - 1)
    return g[np.ix_(yi, xi)]


def gap_offsets(profile: np.ndarray, sheet_win: int = 5, gap_ratio: float = 0.7,
                reach: int | None = None) -> dict[str, int | None]:
    """Sheet, nearest inter-sheet gap and neighbouring sheet on a mean intensity profile along the surface normal.

    ``profile[len // 2]`` is the surface. Offsets are relative to it: ``sheet`` = maximum within +-`sheet_win`;
    ``gap`` = the deeper of the first minima on either side, accepted only below ``gap_ratio * sheet`` and within
    +-`reach`; ``neighbour`` = first maximum beyond that gap. Missing items are ``None``.
    """
    p = ndimage.uniform_filter1d(np.asarray(profile, np.float64), 3)
    c = len(p) // 2
    reach = c - 2 if reach is None else reach
    s = c - sheet_win + int(np.argmax(p[c - sheet_win:c + sheet_win + 1]))
    out: dict[str, int | None] = {"sheet": s - c, "gap": None, "neighbour": None}
    best = None
    for sign in (-1, 1):
        i = s
        while 0 < i + sign < len(p) - 1 and p[i + sign] <= p[i]:
            i += sign
        if i == s or abs(i - c) > reach or p[i] > gap_ratio * p[s]:
            continue
        j = i
        while 0 < j + sign < len(p) - 1 and p[j + sign] >= p[j]:
            j += sign
        nb = j - c if (j != i and abs(j - c) <= reach and p[j] >= p[i] / gap_ratio) else None
        if best is None or p[i] < best[0]:
            best = (p[i], i - c, nb)
    if best is not None:
        out["gap"], out["neighbour"] = int(best[1]), (None if best[2] is None else int(best[2]))
    return out


def strict_null_tile(profile: np.ndarray, slab_half: int = 8, margin: int = 2, clear: float = 0.5,
                     gap_ratio: float = 0.9) -> dict[str, Any]:
    """Validity rule for a gap-centred null: does the reader's whole input slab clear both sheets?

    The slab ``gap +- slab_half`` (a 17-layer reader input for the default), widened by `margin`, must lie inside the
    profile, and every layer in it must be closer to the gap level than to the sheet:
    ``p <= p_gap + clear * (p_sheet - p_gap)``. Otherwise the null is unavailable for this tile; no substitute null
    (such as a fixed offset that may land on a neighbouring, possibly inked, sheet) is used.
    """
    o = gap_offsets(profile, gap_ratio=gap_ratio)
    if o["gap"] is None:
        return {**o, "strict": False, "why": "no gap"}
    p = ndimage.uniform_filter1d(np.asarray(profile, np.float64), 3)
    c = len(p) // 2
    g, sh = c + o["gap"], c + o["sheet"]
    lo, hi = g - slab_half - margin, g + slab_half + margin + 1
    if lo < 0 or hi > len(p):
        return {**o, "strict": False, "why": "slab outside profile"}
    ok = bool((p[lo:hi] <= p[g] + clear * (p[sh] - p[g])).all())
    return {**o, "strict": ok, "why": None if ok else "slab reaches a sheet"}
