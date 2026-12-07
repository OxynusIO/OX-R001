import numpy as np

from ox_r001.mesh_qc import Tifxyz, area_cm2, fold_mask, largest_clean_component


def flat_sheet(rows: int = 40, cols: int = 60, step: float = 20.0) -> np.ndarray:
    r, c = np.mgrid[0:rows, 0:cols].astype(float)
    return np.stack([c * step, np.full_like(r, 100.0), r * step], axis=-1)


def hairpin(rows: int = 40, cols: int = 60, fold_at: int = 40, gap: float = 15.0, step: float = 20.0) -> np.ndarray:
    """Sheet that runs in +x, then folds back in -x onto the next wrap (y + gap)."""
    p = flat_sheet(rows, cols, step)
    back = np.arange(cols) >= fold_at
    k = np.arange(cols)[back] - fold_at + 1
    p[:, back, 0] = (fold_at - k) * step
    p[:, back, 1] = 100.0 + gap
    return p


def test_flat_sheet_has_no_folds() -> None:
    m = Tifxyz(flat_sheet(), np.ones((40, 60), bool))
    assert not fold_mask(m).any()


def test_hairpin_fold_is_marked_and_excluded() -> None:
    m = Tifxyz(hairpin(), np.ones((40, 60), bool))
    bad = fold_mask(m)
    assert bad[:, 45:].mean() > 0.9  # returning arm is flipped
    assert bad[:, :35].mean() < 0.05  # outgoing arm is fine
    keep = largest_clean_component(m.valid, bad)
    assert keep[:, :35].all() and not keep[:, 45:].any()


def test_area_of_flat_sheet() -> None:
    m = Tifxyz(flat_sheet(10, 10, step=20.0), np.ones((10, 10), bool))
    # 9x9 quad cells of 20x20 voxels at 10 um -> 81 * 400 * 1e-6 cm^2
    assert np.isclose(area_cm2(m, m.valid, voxel_um=10.0), 81 * 400 * 1e-6)


def test_invalid_border_does_not_inflate_area_or_flip_normals() -> None:
    pts = flat_sheet(20, 20)
    valid = np.ones((20, 20), bool)
    pts[:, :3] = -1.0
    valid[:, :3] = False
    m = Tifxyz(pts, valid)
    assert np.isclose(area_cm2(m, valid, voxel_um=10.0), 19 * 16 * 400 * 1e-6)
    assert not fold_mask(m).any()


def test_agreement_count_same_sheet_vs_neighbour() -> None:
    from ox_r001.mesh_qc import agreement_count

    base = Tifxyz(flat_sheet(), np.ones((40, 60), bool))
    same = Tifxyz(flat_sheet() + np.array([5.0, 1.0, 7.0]), np.ones((40, 60), bool))  # in-plane shift, 1 vx off
    neighbour = Tifxyz(flat_sheet() + np.array([0.0, 12.0, 0.0]), np.ones((40, 60), bool))  # next sheet
    count = agreement_count(base, [same, neighbour], tol=3.0, factor=8)
    assert count[2:-2, 2:-2].min() == 1 and count.max() == 1
