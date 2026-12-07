"""Stroke and row candidates in a binarised ink map, counted per reviewed cm^2.

Used to count false positives on blank controls (null arms, labelled blank papyrus) in the same unit a human
reviewer works in: letter-like marks and rows of them, not pixels. Shape rules must be fixed before any map of the
experiment is viewed. Defaults are for ~8.6-9.4 um renders: a letter is ~2-4 mm (230-460 px) high, a pen stroke
~0.2-0.5 mm (25-60 px) wide; text lines run along the render's x axis.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
from scipy import ndimage


@dataclass(frozen=True)
class StrokeRule:
    min_px: int = 150
    max_px: int = 20000
    major_min_px: float = 80.0
    major_max_px: float = 700.0
    elong_min: float = 2.0


@dataclass(frozen=True)
class RowRule:
    min_strokes: int = 3
    band_px: float = 300.0
    max_step_px: float = 600.0


def components(mask: np.ndarray, min_px: int, max_px: int) -> list[dict[str, Any]]:
    """8-connected components with area in ``[min_px, max_px]``: centroid, area, bbox, major axis, elongation.

    Major axis = 4 sigma of the larger principal axis; elongation = sqrt of the eigenvalue ratio.
    """
    lab, _ = ndimage.label(mask, structure=np.ones((3, 3)))
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        m = lab[sl] == i
        area = int(m.sum())
        if not min_px <= area <= max_px:
            continue
        yy, xx = np.nonzero(m)
        cov = np.cov(np.stack([yy, xx])) if area > 2 else np.eye(2)
        ev = np.sort(np.linalg.eigvalsh(cov))[::-1]
        out.append({"y": int(sl[0].start + yy.mean()), "x": int(sl[1].start + xx.mean()), "area": area,
                    "major_px": float(4 * np.sqrt(max(ev[0], 0.0))),
                    "elong": float(np.sqrt(ev[0] / max(ev[1], 1e-3))),
                    "bbox": [int(sl[0].start), int(sl[1].start), int(sl[0].stop), int(sl[1].stop)]})
    return out


def stroke_candidates(binary: np.ndarray, rule: StrokeRule = StrokeRule()) -> list[dict[str, Any]]:
    """Components of a binarised map whose size and elongation match a pen stroke."""
    return [c for c in components(binary, rule.min_px, rule.max_px)
            if rule.major_min_px <= c["major_px"] <= rule.major_max_px and c["elong"] >= rule.elong_min]


def row_candidates(strokes: list[dict[str, Any]], rule: RowRule = RowRule()) -> list[list[dict[str, Any]]]:
    """Groups of >= ``rule.min_strokes`` strokes along a horizontal line (greedy chaining in x order).

    A stroke joins the open group if its centroid is within ``band_px / 2`` of the group's mean y and within
    ``max_step_px`` of the group's last x. Each stroke belongs to at most one row.
    """
    rows, used = [], set()
    order = sorted(range(len(strokes)), key=lambda i: strokes[i]["x"])
    for i in order:
        if i in used:
            continue
        grp = [i]
        for j in order:
            if j in used or j in grp or strokes[j]["x"] <= strokes[grp[-1]]["x"]:
                continue
            if strokes[j]["x"] - strokes[grp[-1]]["x"] > rule.max_step_px:
                break
            if abs(strokes[j]["y"] - np.mean([strokes[k]["y"] for k in grp])) <= rule.band_px / 2:
                grp.append(j)
        if len(grp) >= rule.min_strokes:
            used.update(grp)
            rows.append([strokes[k] for k in grp])
    return rows


def count_candidates(binary: np.ndarray, area_mask: np.ndarray, voxel_um: float,
                     patch_ids: np.ndarray | None = None, stroke_rule: StrokeRule = StrokeRule(),
                     row_rule: RowRule = RowRule()) -> dict[str, Any]:
    """Stroke and row candidates per reviewed cm^2 inside `area_mask`.

    The reviewed area is the number of `area_mask` pixels (each physical pixel once, whatever number of readers or
    layer orders are scored on it). A candidate counts if its centroid lies in `area_mask`. With `patch_ids`
    (integer id per pixel, 0 = none) the per-patch rate distribution is also reported, so one dense patch cannot
    pass for a general rate; each physical patch is counted once.
    """
    px_cm2 = (voxel_um * 1e-4) ** 2
    area_cm2 = float(area_mask.sum()) * px_cm2
    strokes = [s for s in stroke_candidates(binary, stroke_rule) if area_mask[s["y"], s["x"]]]
    rows = row_candidates(strokes, row_rule)
    out: dict[str, Any] = {"area_cm2": area_cm2, "strokes": len(strokes), "rows": len(rows),
                           "strokes_per_cm2": len(strokes) / area_cm2 if area_cm2 else None,
                           "rows_per_cm2": len(rows) / area_cm2 if area_cm2 else None,
                           "stroke_rule": asdict(stroke_rule), "row_rule": asdict(row_rule)}
    if patch_ids is not None:
        rates = []
        for pid in np.unique(patch_ids[area_mask]):
            if pid == 0:
                continue
            a = float((area_mask & (patch_ids == pid)).sum()) * px_cm2
            n = sum(1 for s in strokes if patch_ids[s["y"], s["x"]] == pid)
            rates.append(n / a)
        out["patches"] = len(rates)
        out["strokes_per_cm2_patch_p10_p50_p90"] = (
            [float(np.percentile(rates, q)) for q in (10, 50, 90)] if rates else None)
    return out
