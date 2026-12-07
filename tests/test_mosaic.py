import numpy as np

from ox_r001.mesh_qc import Tifxyz
from ox_r001.mosaic import build_graph, conflicts, consistent_component, union_area_cm2


def patch(x0: float, y: float, n: int = 20, step: float = 10.0) -> Tifxyz:
    r, c = np.mgrid[0:n, 0:n].astype(float)
    pts = np.stack([x0 + c * step, np.full_like(r, y), r * step], axis=-1)
    return Tifxyz(pts, np.ones((n, n), bool))


def test_mosaic_joins_same_sheet_and_rejects_neighbour_sheet() -> None:
    a, b = patch(0, 100), patch(100, 100)  # overlapping halves of one sheet
    c = patch(50, 112)  # overlaps both, but on the next sheet
    edges = build_graph([a, b, c], voxel_um=10.0, min_overlap_cm2=0.001)
    comp = consistent_component(3, edges)
    assert sorted(comp) == [0, 1]
    assert not conflicts(comp, edges)
    area = union_area_cm2([a, b, c], comp, voxel_um=10.0)
    single = 19 * 19 * 100 * 1e-6
    assert single < area < 2 * single
