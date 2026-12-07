"""Reproducible wrapper around upstream VC3D `vc_grow_seg_from_seed` (GrowPatch).

Runs one seed on a public remote surface prediction, preparing the normal-grid
streaming cache in the layout VC3D expects (``<cache_root>/<scheme>/<host>/<path>``
plus ``normal-grids-remote.json``) and writing a provenance record next to the
output surface.

Windows note: upstream cache paths are long; keep ``cache_root`` short (e.g.
``C:/vc``) or temp-file creation fails on MAX_PATH. See docs/known-issues.md.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from urllib.parse import urlparse

ENV_BIN = "OX_VC_GROW_BIN"
ENV_CACHE = "OX_VC_CACHE_ROOT"


@dataclass
class GrowRequest:
    """Inputs of one GrowPatch run. Coordinates are volume voxels, (x, y, z)."""

    volume: str
    normal_grids: str
    seed: tuple[int, int, int]
    out_dir: Path
    name: str
    box: tuple[int, int, int, int, int, int] | None = None  # x0 x1 y0 y1 z0 z1
    generations: int = 200
    threads: int = 1
    voxelsize_um: float = 9.362
    rng_seed: int = 1
    extra_params: dict = field(default_factory=dict)
    timeout_s: int = 3600


def normal_grid_dir(cache_root: Path, url: str) -> Path:
    """Create the streaming-cache directory VC3D requires for a remote normal-grid URL."""
    url = url.rstrip("/")
    parsed = urlparse(url)
    path = cache_root / parsed.scheme / parsed.netloc / parsed.path.lstrip("/")
    path.mkdir(parents=True, exist_ok=True)
    (path / "normal-grids-remote.json").write_text(json.dumps({"url": url}, indent=2))
    return path


def build_params(req: GrowRequest, cache_root: Path) -> dict:
    """Return the GrowPatch params JSON for a request."""
    params: dict = {
        "mode": "seed",
        "generations": req.generations,
        "thread_limit": req.threads,
        "voxelsize": req.voxelsize_um,
        "min_area_cm": 0.0,
        "cache_root": str(cache_root),
        "normal_grid_path": str(normal_grid_dir(cache_root, req.normal_grids)),
    }
    if req.box:
        x0, x1, y0, y1, z0, z1 = req.box
        params.update(x_min=x0, x_max=x1, y_min=y0, y_max=y1, z_min=z0, z_max=z1)
    params.update(req.extra_params)
    return params


def run_grow(req: GrowRequest, binary: Path, cache_root: Path) -> dict:
    """Execute one grow; return and persist a provenance record (command, params, exit, wall time)."""
    out = req.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    params = build_params(req, cache_root)
    params_path = out / f"{req.name}.params.json"
    params_path.write_text(json.dumps(params, indent=2))
    cmd = [str(binary), "-v", req.volume, "-t", str(out), "-p", str(params_path),
           "-s", *map(str, req.seed), "--rng-seed", str(req.rng_seed), "--segment-name", req.name]
    env = {**os.environ, "VC_GROWPATCH_RNG_SEED": str(req.rng_seed), "OMP_NUM_THREADS": str(req.threads)}
    start = time.time()
    with (out / f"{req.name}.log").open("w") as log:
        try:
            code: int | str = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, env=env,
                                             timeout=req.timeout_s, check=False).returncode
        except subprocess.TimeoutExpired:
            code = "timeout"
    record = {"request": {**asdict(req), "out_dir": str(out)}, "cmd": cmd, "params": params,
              "exit": code, "wall_s": round(time.time() - start, 1)}
    (out / f"{req.name}.run.json").write_text(json.dumps(record, indent=2, default=str))
    return record


def main(argv: list[str] | None = None) -> None:
    """CLI entry point: ``ox-grow --volume URL --normal-grids URL --seed X Y Z --out DIR --name N``."""
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--volume", required=True, help="OME-Zarr surface prediction (local path or URL)")
    p.add_argument("--normal-grids", required=True, help="matching normal-grids URL")
    p.add_argument("--seed", type=int, nargs=3, required=True, metavar=("X", "Y", "Z"))
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--name", required=True)
    p.add_argument("--box", type=int, nargs=6, metavar=("X0", "X1", "Y0", "Y1", "Z0", "Z1"))
    p.add_argument("--generations", type=int, default=200)
    p.add_argument("--threads", type=int, default=1)
    p.add_argument("--voxelsize", type=float, default=9.362)
    p.add_argument("--rng-seed", type=int, default=1)
    p.add_argument("--extra", default="{}", help="JSON merged into params")
    p.add_argument("--timeout", type=int, default=3600)
    p.add_argument("--bin", type=Path, default=os.environ.get(ENV_BIN, "vc_grow_seg_from_seed"))
    p.add_argument("--cache-root", type=Path, default=Path(os.environ.get(ENV_CACHE, "C:/vc" if os.name == "nt" else "~/.vc_cache")).expanduser())
    a = p.parse_args(argv)
    req = GrowRequest(volume=a.volume, normal_grids=a.normal_grids, seed=tuple(a.seed), out_dir=a.out,
                      name=a.name, box=tuple(a.box) if a.box else None, generations=a.generations,
                      threads=a.threads, voxelsize_um=a.voxelsize, rng_seed=a.rng_seed,
                      extra_params=json.loads(a.extra), timeout_s=a.timeout)
    print(json.dumps(run_grow(req, a.bin, a.cache_root.resolve()), indent=2, default=str))


if __name__ == "__main__":
    main()
