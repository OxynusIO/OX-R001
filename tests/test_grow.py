import json
from pathlib import Path

from ox_r001.grow import GrowRequest, build_params, normal_grid_dir

URL = "https://example.org/S/representations/predictions/surfaces/p.normal-grids/"


def test_normal_grid_dir_layout(tmp_path: Path) -> None:
    d = normal_grid_dir(tmp_path, URL)
    assert d == tmp_path / "https" / "example.org" / "S/representations/predictions/surfaces/p.normal-grids"
    assert json.loads((d / "normal-grids-remote.json").read_text()) == {"url": URL.rstrip("/")}


def test_build_params_box_and_extra(tmp_path: Path) -> None:
    req = GrowRequest(volume="v", normal_grids=URL, seed=(1, 2, 3), out_dir=tmp_path, name="n",
                      box=(0, 10, 20, 30, 40, 50), extra_params={"step": 15})
    p = build_params(req, tmp_path)
    assert (p["x_min"], p["x_max"], p["y_min"], p["y_max"], p["z_min"], p["z_max"]) == (0, 10, 20, 30, 40, 50)
    assert p["step"] == 15 and p["thread_limit"] == 1 and p["mode"] == "seed"


def test_build_params_without_box(tmp_path: Path) -> None:
    req = GrowRequest(volume="v", normal_grids=URL, seed=(1, 2, 3), out_dir=tmp_path, name="n")
    assert "x_min" not in build_params(req, tmp_path)
