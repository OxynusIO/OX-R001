import numpy as np
import pytest

from ox_r001.candidates import RowRule, components, count_candidates, row_candidates, stroke_candidates


def test_components_area_and_elongation() -> None:
    m = np.zeros((50, 50), bool)
    m[10, 5:35] = True
    m[30:36, 30:36] = True
    m[45, 45] = True  # below min_px
    c = components(m, min_px=5, max_px=100)
    assert len(c) == 2
    line = max(c, key=lambda d: d["elong"])
    assert line["area"] == 30 and line["elong"] >= 3


def test_stroke_rule_rejects_blobs() -> None:
    m = np.zeros((400, 400), bool)
    m[100:130, 50:250] = True  # 200 x 30 px stroke
    m[300:380, 300:380] = True  # square blob
    c = stroke_candidates(m)
    assert len(c) == 1 and c[0]["x"] == 149


def test_rows_group_horizontal_strokes_only() -> None:
    strokes = [{"x": 100 + 300 * i, "y": 500 + (20 if i % 2 else 0)} for i in range(4)]
    strokes.append({"x": 400, "y": 2000})
    rows = row_candidates(strokes)
    assert len(rows) == 1 and len(rows[0]) == 4
    assert row_candidates(strokes[:2]) == []
    assert row_candidates(strokes, RowRule(max_step_px=200)) == []


def test_count_candidates_per_cm2_and_per_patch() -> None:
    m = np.zeros((1000, 2000), bool)
    for i in range(4):
        m[400:430, 100 + 300 * i:300 + 300 * i] = True  # a row of four strokes; three centroids in patch 1, one in patch 2
    area = np.ones_like(m)
    ids = np.ones(m.shape, np.int32)
    ids[:, 1000:] = 2
    r = count_candidates(m, area, voxel_um=10.0, patch_ids=ids)
    assert r["area_cm2"] == pytest.approx(2.0)
    assert r["strokes"] == 4 and r["rows"] == 1 and r["strokes_per_cm2"] == pytest.approx(2.0)
    assert r["patches"] == 2 and r["strokes_per_cm2_patch_p10_p50_p90"][0] < r["strokes_per_cm2_patch_p10_p50_p90"][2]
    right = np.zeros_like(m)
    right[:, 1000:] = True  # only the fourth stroke's centroid lies in the reviewed area
    r = count_candidates(m, right, voxel_um=10.0)
    assert r["strokes"] == 1 and r["rows"] == 0 and r["area_cm2"] == pytest.approx(1.0)
