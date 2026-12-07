"""Label-free quality checks for tifxyz surface meshes.

A traced papyrus sheet is locally close to the neighbouring sheets, so its surface
normal varies slowly. Where a trace folds back onto an adjacent wrap (a "hairpin"
sheet switch), the grid normal flips relative to the dominant local orientation.
`fold_mask` marks such vertices; `largest_clean_component` keeps the biggest
connected region without them, e.g. to restrict rendering or ink analysis.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class Tifxyz:
    """Surface grid: points[rows, cols, 3] in volume voxels (x, y, z); valid[rows, cols]."""

    points: np.ndarray
    valid: np.ndarray

    @classmethod
    def load(cls, folder: str | Path) -> Tifxyz:
        """Read x.tif/y.tif/z.tif from a tifxyz folder; -1 marks invalid vertices."""
        import tifffile

        folder = Path(folder)
        pts = np.stack([tifffile.imread(folder / f"{a}.tif").astype(np.float64) for a in "xyz"], axis=-1)
        valid = (pts[..., 0] != -1) & np.isfinite(pts).all(axis=-1)
        return cls(pts, valid)


def _masked(points: np.ndarray, valid: np.ndarray | None) -> np.ndarray:
    """Points with invalid vertices set to NaN so they never enter finite differences."""
    if valid is None:
        return points
    return np.where(valid[..., None], points, np.nan)


def grid_normals(points: np.ndarray, valid: np.ndarray | None = None) -> np.ndarray:
    """Unit normals from central differences along the grid axes (NaN where undefined or next to invalid)."""
    p = _masked(points, valid)
    du = np.gradient(p, axis=1)
    dv = np.gradient(p, axis=0)
    n = np.cross(du, dv)
    norm = np.linalg.norm(n, axis=-1, keepdims=True)
    with np.errstate(invalid="ignore", divide="ignore"):
        return n / norm


def reference_normal(normals: np.ndarray, valid: np.ndarray) -> np.ndarray:
    """Dominant orientation: principal axis of valid normals, signed toward the majority."""
    n = normals[valid & np.isfinite(normals).all(axis=-1)]
    _, _, vt = np.linalg.svd(n, full_matrices=False)
    ref = vt[0]
    return ref if (n @ ref).mean() >= 0 else -ref


def fold_mask(mesh: Tifxyz, window: int | None = None, min_dot: float = 0.0) -> np.ndarray:
    """True where the vertex normal disagrees with the dominant orientation (dot < min_dot).

    With ``window`` set, the reference is computed per window x window tile of the grid,
    which tolerates large-scale curvature of the scroll.
    """
    normals = grid_normals(mesh.points, mesh.valid)
    ok = mesh.valid & np.isfinite(normals).all(axis=-1)
    out = np.zeros_like(ok)
    rows, cols = ok.shape
    step = window or max(rows, cols)
    for r0 in range(0, rows, step):
        for c0 in range(0, cols, step):
            tile = (slice(r0, r0 + step), slice(c0, c0 + step))
            if ok[tile].sum() < 3:
                continue
            ref = reference_normal(normals[tile], ok[tile])
            out[tile] = ok[tile] & ((normals[tile] @ ref) < min_dot)
    return out


def largest_clean_component(valid: np.ndarray, bad: np.ndarray, erode: int = 1) -> np.ndarray:
    """Largest 4-connected region of valid & ~bad vertices, after eroding bad by `erode` cells."""
    from scipy import ndimage

    bad_grown = ndimage.binary_dilation(bad, iterations=erode) if erode > 0 else bad
    good = valid & ~bad_grown
    labels, n = ndimage.label(good)
    if n == 0:
        return good
    sizes = ndimage.sum(good, labels, index=np.arange(1, n + 1))
    return labels == (int(np.argmax(sizes)) + 1)


def area_cm2(mesh: Tifxyz, mask: np.ndarray, voxel_um: float) -> float:
    """Approximate surface area (cm^2) of grid quads whose four corners are all in `mask`."""
    p = _masked(mesh.points, mesh.valid)
    du = np.diff(p, axis=1)[:-1, :]
    dv = np.diff(p, axis=0)[:, :-1]
    cell = np.linalg.norm(np.cross(du, dv), axis=-1)  # parallelogram spanned to the +col/+row neighbours
    mask = mask[:-1, :-1] & mask[1:, :-1] & mask[:-1, 1:] & mask[1:, 1:]
    a_vx2 = float(np.nansum(np.where(mask, cell, 0.0)))
    return a_vx2 * (voxel_um * 1e-4) ** 2


def densify(mesh: Tifxyz, factor: int = 4) -> np.ndarray:
    """Bilinearly upsampled valid surface points [N, 3] (used as a dense reference trace)."""
    from scipy.ndimage import zoom

    p = _masked(mesh.points, mesh.valid)
    up = np.stack([zoom(p[..., i], factor, order=1) for i in range(3)], axis=-1)
    return up[np.isfinite(up).all(axis=-1)]


def agreement_count(mesh: Tifxyz, others: list[Tifxyz], tol: float = 3.0, factor: int = 4) -> np.ndarray:
    """Per-vertex number of other traces passing within `tol` voxels (0 where invalid).

    Use traces grown from *different* seed points for a stricter test than RNG replicates,
    which share the same seed and surface prediction. The densified spacing (grid step / factor)
    should be well below `tol`, otherwise in-plane offsets alone can exceed it.
    """
    from scipy.spatial import cKDTree

    pts = np.where(mesh.valid[..., None], mesh.points, 0.0).reshape(-1, 3)
    count = np.zeros(mesh.valid.shape, dtype=int)
    for other in others:
        d, _ = cKDTree(densify(other, factor)).query(pts, distance_upper_bound=tol + 1e-6)
        count += (d.reshape(mesh.valid.shape) <= tol) & mesh.valid
    return count
