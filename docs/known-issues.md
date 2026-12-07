# Known issues found while reproducing upstream

## KI-001 — Windows: normal-grid streaming cache fails on long paths, then the process hangs
- **Upstream:** `ScrollPrize/villa@20d3626`, release `VC3D-20d3626-2026-12-05-win64`, `vc_grow_seg_from_seed.exe`.
- **Observed (2026-12-07):** with `normal_grid_path` under a normal project directory, fetching `metadata.json` of a remote normal-grid store fails:
  `normal-grid fetch failed for metadata.json: create <cache>\https\<host>\PHerc0139/representations/.../...normal-grids/metadata.json.tmp.<id>.<id>: No such file or directory`.
  The full temp path exceeds Windows `MAX_PATH` (260). The tool prints `ERROR: ... segment growth failed` but does **not exit**; it keeps running with ~0 CPU until killed.
- **Workaround:** use a short cache root (e.g. `C:/vc`); `ox-grow` defaults to it on Windows.
- **Status:** not yet reported upstream; to be checked against open issues before filing.

## KI-002 — normal-grid cache location is enforced
`normal_grid_path` for a remote store must equal `<cache_root>/<scheme>/<host>/<path>` and contain `normal-grids-remote.json` with `{"url": ...}`; otherwise the tracer errors with `streaming normal grids for <url> must be cached at <root>/https/...`. `ox_r001.grow.normal_grid_dir` builds this layout.
