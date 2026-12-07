"""Standalone check: does vc_render_tifxyz exit after finishing (Windows)?

Renders a small tifxyz mesh from a public volume N times under a watchdog and reports whether the
output zarr and pyramid were written and whether the process exited. Related upstream: #2562 / #2566.
Usage: python ki003_render_no_exit.py --bin <vc_render_tifxyz.exe> --seg <tifxyz dir> --work C:/ki003
Exit status 0 = hang reproduced (output complete but process alive at timeout) in every run.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time
from pathlib import Path

VOLUME = "s3://vesuvius-challenge-open-data/PHerc0139/volumes/20250728140407-9.362um-1.2m-113keV-masked.zarr/"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bin", required=True, type=Path)
    p.add_argument("--seg", required=True, type=Path)
    p.add_argument("--work", required=True, type=Path)
    p.add_argument("--volume", default=VOLUME)
    p.add_argument("--runs", type=int, default=2)
    p.add_argument("--timeout", type=float, default=300)
    a = p.parse_args()
    a.work.mkdir(parents=True, exist_ok=True)
    results = []
    for i in range(a.runs):
        z = a.work / f"r{i}.zarr"
        log = a.work / f"r{i}.log"
        cmd = [str(a.bin.resolve()), "--volume", a.volume, "--segmentation", str(a.seg.resolve()),
               "--zarr-output", str(z), "--scale", "1", "--group-idx", "0", "--num-slices", "8", "--cache-gb", "2"]
        t = time.time()
        with log.open("w") as f:
            proc = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT)
            try:
                code, exited = proc.wait(timeout=a.timeout), True
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                code, exited = None, False
        text = log.read_text(errors="ignore")
        results.append({"run": i, "exit_code": code, "exited_before_timeout": exited, "wall_s": round(time.time() - t, 1),
                        "zarr_written": (z / "0" / ".zarray").exists(), "last_pyramid_level_logged": "[pyramid L5]" in text})
    print(json.dumps(results, indent=2))
    hang = all(r["zarr_written"] and not r["exited_before_timeout"] for r in results)
    print("HANG REPRODUCED" if hang else "NOT REPRODUCED")
    raise SystemExit(0 if hang else 1)


if __name__ == "__main__":
    main()
