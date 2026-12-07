"""Build a verified surface mosaic from many short traces.

Long unattended traces drift onto neighbouring sheets; short traces from nearby seeds agree far
more often. A mosaic keeps the largest connected set of traces whose pairwise overlaps lie on the
same sheet, and reports the de-duplicated area of that set.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ox_r001.mesh_qc import Tifxyz, agreement_count, area_cm2


@dataclass
class PairAgreement:
    """Agreement between traces i and j: overlap area and same-sheet fraction in the overlap."""

    i: int
    j: int
    overlap_cm2: float
    same_sheet: float


def pair_agreement(a: Tifxyz, b: Tifxyz, voxel_um: float, near: float = 15.0, tol: float = 3.0,
                   factor: int = 8) -> tuple[float, float]:
    """Overlap area of `a` near `b` (within `near` vx) and the fraction of it within `tol` vx of `b`."""
    close = (agreement_count(a, [b], tol=near, factor=factor) > 0) & a.valid
    if not close.any():
        return 0.0, float("nan")
    same = agreement_count(a, [b], tol=tol, factor=factor) > 0
    return area_cm2(a, close, voxel_um), float(same[close].mean())


def build_graph(traces: list[Tifxyz], voxel_um: float, min_overlap_cm2: float = 0.05,
                **kw: float) -> list[PairAgreement]:
    """Symmetric pairwise agreements (mean of both directions) for pairs that overlap."""
    edges = []
    for i in range(len(traces)):
        for j in range(i + 1, len(traces)):
            oi, si = pair_agreement(traces[i], traces[j], voxel_um, **kw)
            if oi < min_overlap_cm2:
                continue
            oj, sj = pair_agreement(traces[j], traces[i], voxel_um, **kw)
            edges.append(PairAgreement(i, j, 0.5 * (oi + oj), float(np.nanmean([si, sj]))))
    return edges


def consistent_component(n: int, edges: list[PairAgreement], min_same: float = 0.7) -> list[int]:
    """Largest connected set of traces joined by edges with same-sheet fraction >= min_same.

    An edge below the threshold between two members marks a conflict; such members are
    reported by `conflicts` rather than silently merged.
    """
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for e in edges:
        if e.same_sheet >= min_same:
            parent[find(e.i)] = find(e.j)
    groups: dict[int, list[int]] = {}
    for k in range(n):
        groups.setdefault(find(k), []).append(k)
    return max(groups.values(), key=len)


def conflicts(members: list[int], edges: list[PairAgreement], min_same: float = 0.7) -> list[PairAgreement]:
    """Overlapping pairs inside a component that do NOT agree (evidence of a sheet jump)."""
    s = set(members)
    return [e for e in edges if e.i in s and e.j in s and e.same_sheet < min_same]


def union_area_cm2(traces: list[Tifxyz], members: list[int], voxel_um: float, tol: float = 3.0,
                   factor: int = 8) -> float:
    """Area of the union: each trace contributes only vertices not already covered by earlier members."""
    total = 0.0
    seen: list[Tifxyz] = []
    for k in members:
        t = traces[k]
        new = t.valid & (agreement_count(t, seen, tol=tol, factor=factor) == 0) if seen else t.valid
        total += area_cm2(t, new, voxel_um)
        seen.append(t)
    return total
