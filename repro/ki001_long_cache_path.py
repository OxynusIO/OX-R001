"""Standalone reproduction of KI-001 (Windows): long normal-grid cache path -> failure, then hang.

Runs `vc_grow_seg_from_seed` twice on a small public PHerc0139 example (issue #2104 recipe,
3 generations): once with a short cache root (control) and once with a cache root deep enough
that the cached temp file path exceeds MAX_PATH (260). For each run it records exit code,
whether it exited before the watchdog timeout, and whether the log reports a normal-grid fetch error.

Usage: python ki001_long_cache_path.py --bin <path to vc_grow_seg_from_seed.exe> --work <dir>
Stdlib only. Exit status 0 = bug reproduced (long path fails or hangs, control succeeds).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time
from pathlib import Path

HOST = "vesuvius-challenge-open-data.s3.amazonaws.com"
PRED = "PHerc0139/representations/predictions/surfaces/20250728140407-surface-20260413222639-surface-m7-L0-th0.2"
SEED = ("3770", "3698", "4608")
BOX = {"x_min": 3072, "x_max": 4095, "y_min": 2944, "y_max": 3967, "z_min": 4352, "z_max": 4863}


def run_case(binary: Path, work: Path, cache_root: Path, timeout: float) -> dict:
    """Prepare cache layout + params for one cache root, run the tracer under a watchdog."""
    ng = cache_root / "https" / HOST / (PRED + ".normal-grids")
    ng.mkdir(parents=True, exist_ok=True)
    (ng / "normal-grids-remote.json").write_text(json.dumps({"url": f"https://{HOST}/{PRED}.normal-grids"}))
    out = work / f"out_{len(str(cache_root))}"
    out.mkdir(parents=True, exist_ok=True)
    params = {"mode": "seed", "generations": 3, "thread_limit": 1, "voxelsize": 9.362, "min_area_cm": 0.0,
              "cache_root": str(cache_root), "normal_grid_path": str(ng), **BOX}
    pfile = out / "params.json"
    pfile.write_text(json.dumps(params, indent=2))
    log = out / "run.log"
    cmd = [str(binary), "-v", f"https://{HOST}/{PRED}.zarr", "-t", str(out), "-p", str(pfile), "-s", *SEED,
           "--rng-seed", "1", "--segment-name", "repro"]
    t = time.time()
    with log.open("w") as f:
        proc = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT)
        try:
            code = proc.wait(timeout=timeout)
            exited = True
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            code, exited = None, False
    text = log.read_text(errors="ignore")
    tmp_len = len(str(ng / "metadata.json.tmp.0000000000.0000000000"))
    return {"cache_root_len": len(str(cache_root)), "approx_tmp_path_len": tmp_len, "exit_code": code,
            "exited_before_timeout": exited, "wall_s": round(time.time() - t, 1),
            "fetch_error": "normal-grid fetch failed" in text, "reported_failure": "failed" in text.lower(),
            "log": str(log)}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bin", required=True, type=Path)
    p.add_argument("--work", required=True, type=Path, help="short directory, e.g. C:/ki001")
    p.add_argument("--timeout", type=float, default=240)
    a = p.parse_args()
    short = a.work / "c"
    deep = a.work / ("d" * 60) / ("e" * 60) / ("f" * 60)
    res = {"control_short_root": run_case(a.bin, a.work, short, a.timeout),
           "long_root": run_case(a.bin, a.work, deep, a.timeout)}
    print(json.dumps(res, indent=2))
    c, lng = res["control_short_root"], res["long_root"]
    reproduced = c["exit_code"] == 0 and (lng["fetch_error"] or not lng["exited_before_timeout"])
    print("REPRODUCED" if reproduced else "NOT REPRODUCED")
    raise SystemExit(0 if reproduced else 1)


if __name__ == "__main__":
    main()
