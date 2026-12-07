import numpy as np
import pytest

from ox_r001.eval_controls import (
    choose_blank_strip,
    exclusion_grid,
    far_from_ink,
    gap_offsets,
    grid_to_pixels,
    mm_to_px,
    shift_labels,
    split_masks,
    strict_null_tile,
)


def test_split_is_disjoint_and_gap_exceeds_patch() -> None:
    train, val = split_masks(np.ones((100, 2000), bool), "x", [0.4, 0.5], gap_px=384)
    assert not (train & val).any()
    assert val[:, 800:1000].all() and not val[:, :800].any() and not val[:, 1000:].any()
    tx, vx = np.nonzero(train.any(0))[0], np.nonzero(val.any(0))[0]
    assert np.abs(tx[:, None] - vx[None, :]).min() > 384
    with pytest.raises(ValueError):
        split_masks(np.ones((4, 4), bool), "x", [0.6, 0.5], 1)


def test_split_uses_trusted_extent_and_y_axis() -> None:
    trusted = np.zeros((10, 3000), bool)
    trusted[:, 1000:2000] = True
    train, val = split_masks(trusted, "x", [0.7, 1.0], gap_px=100)
    assert val.sum() == 10 * 300 and train[:, 1000:1600].all() and not train[:, 1600:].any()
    train, val = split_masks(np.ones((1000, 10), bool), "y", [0.0, 0.2], gap_px=100)
    assert val[:200].all() and not train[:300].any() and train[300:].all()


def test_decoy_shift_keeps_strokes_and_moves_them() -> None:
    ink = np.zeros((50, 60), bool)
    ink[10:12, 5:20] = True
    s = shift_labels(ink, 7, 9)
    assert s.sum() == ink.sum() and s[17:19, 14:29].all() and not (s & ink).any()


def test_blank_papyrus_and_strip() -> None:
    ink = np.zeros((40, 40), bool)
    ink[20, 20] = True
    trusted = np.ones_like(ink)
    trusted[:, :5] = False
    far = far_from_ink(ink, trusted, margin=10)
    assert not far[20, 12:29].any() and far[20, 31] and not far[:, :5].any()

    ink = np.zeros((400, 900), bool)
    trusted = np.ones_like(ink)
    ink[:, :300] = True
    trusted[:, 700:] = False
    b = choose_blank_strip(ink, trusted, (128, 256), margin=20, stride=32)
    y0, y1, x0, x1 = b["rect_px"]
    assert b["clean"] and x0 >= 320 and x1 <= 700 and not ink[y0:y1, x0:x1].any()
    ink[:] = True
    assert not choose_blank_strip(ink, trusted, (128, 256), margin=20, stride=32)["clean"]


def test_exclusion_radius_and_invalid_vertices() -> None:
    yy, xx = np.meshgrid(np.arange(40, dtype=np.float32), np.arange(50, dtype=np.float32), indexing="ij")
    train = np.stack([xx * 10, yy * 10, np.full_like(xx, 500.0)], -1)
    train[0, 0] = -1.0
    claim = np.array([[250.0, 200.0, 530.0]])  # 30 voxels off the sheet, as a neighbouring winding would be
    g = exclusion_grid(train, claim, radius_vox=50.0)
    expect = np.linalg.norm(train - claim[0], axis=-1) < 50.0
    expect[0, 0] = True
    assert (g == expect).all() and g[20, 25] and not g[39, 49]
    assert not exclusion_grid(train[1:], np.zeros((0, 3), np.float32), 50.0).any()
    px = grid_to_pixels(g, (160, 200), dilate=1)
    assert px.shape == (160, 200) and px[80, 100] and px.sum() > g.sum() * 16
    assert mm_to_px(2.0, 8.64) == 231


def _profile(spacing: float) -> np.ndarray:
    x = np.arange(-32, 32)
    return sum(100 * np.exp(-(x - k * spacing) ** 2 / 8) for k in (-1, 0, 1)) + 10


def test_gap_offsets_finds_gap_and_neighbour() -> None:
    x = np.arange(-32, 32)
    o = gap_offsets(100 * np.exp(-(x - 1) ** 2 / 8) + 90 * np.exp(-(x - 15) ** 2 / 8) + 20)
    assert abs(o["sheet"] - 1) <= 1 and 6 <= o["gap"] <= 10 and 13 <= o["neighbour"] <= 17
    flat = gap_offsets(np.full(64, 80.0))
    assert flat["gap"] is None and flat["neighbour"] is None


def test_strict_null_only_where_slab_clears_both_sheets() -> None:
    assert strict_null_tile(_profile(34))["strict"]
    tight = strict_null_tile(_profile(12))
    assert not tight["strict"] and tight["gap"] is not None and tight["why"] == "slab reaches a sheet"
    assert strict_null_tile(np.full(64, 80.0))["why"] == "no gap"
