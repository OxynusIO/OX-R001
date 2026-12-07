# Known issues found while reproducing upstream



## KI-001 — Windows: normal-grid streaming cache fails on long paths, then the process hangs

- **Upstream:** `ScrollPrize/villa@20d3626`, release `VC3D-20d3626-2026-12-05-win64`, `vc_grow_seg_from_seed.exe`.

- **Observed (2026-12-07):** with `normal_grid_path` under a normal project directory, fetching `metadata.json` of a remote normal-grid store fails:

  `normal-grid fetch failed for metadata.json: create <cache>\https\<host>\PHerc0139/representations/.../...normal-grids/metadata.json.tmp.<id>.<id>: No such file or directory`.

  The full temp path exceeds Windows `MAX_PATH` (260). The tool prints `ERROR: ... segment growth failed` but does **not exit**; it keeps running with ~0 CPU until killed.

- **Workaround:** use a short cache root (e.g. `C:/vc`); `ox-grow` defaults to it on Windows.

- **Standalone reproduction:** `repro/ki001_long_cache_path.py` (stdlib only; PHerc0139 public example, 3 generations, single thread, RNG seed 1). Result 2026-12-07, release `VC3D-20d3626-2026-12-05-win64`, Windows 11 26200:

  | case | cache root length | approx. temp path length | exit | exited before 240 s watchdog | wall |

  |---|---|---|---|---|---|

  | control (short root) | 10 | 220 | 0 | yes | 51.5 s |

  | long root | 191 | 401 | none (killed) | **no** | 240.5 s |

  With the long root the log ends in `ERROR: vc_grow_seg_from_seed: segment growth failed: normal-grid file not found: <...>\metadata.json` and the process stays alive at ~0 CPU. Two defects: (1) paths over MAX_PATH are not supported (no `\\?\` long-path prefix / long-path-aware manifest); (2) the process does not exit after reporting failure.

- **Status:** not yet reported upstream; to be checked against open issues before filing (owner approval required).



## KI-002 — normal-grid cache location is enforced

`normal_grid_path` for a remote store must equal `<cache_root>/<scheme>/<host>/<path>` and contain `normal-grids-remote.json` with `{"url": ...}`; otherwise the tracer errors with `streaming normal grids for <url> must be cached at <root>/https/...`. `ox_r001.grow.normal_grid_dir` builds this layout.



## KI-003 — Windows: `vc_render_tifxyz` does not exit after finishing (release `20d3626`)

- Output zarr and full pyramid are written; the process stays alive. 2/2 runs on a 0.15 cm² PHerc0139 mesh, 300 s watchdog (`repro/ki003_render_no_exit.py`, 2026-12-07).

- Upstream #2562 (same symptom) was closed by #2566, which is contained in this release, so this is either a regression or specific to the release build.

- Diagnostic: after the last log line the process has exactly one thread (`Wait / UserRequest`), i.e. it hangs in static destruction / DLL detach after `ExitProcess`.
- Suspected cause (code reading at `20d3626`, unverified): `vc_reader` `static ProcessCaches` holds the process `MemoryCache`, whose background vacuum threads are joined in `~MemoryCache` during static destruction; #2566 guarded the analogous `ScratchMaintenance` case on Windows but not this one. Draft: `docs/drafts/upstream-issue-render-no-exit-process-cache.md`.
- Discriminating test: `--cache-gb 0` exits cleanly (3/3, exit 0, 2 s); `--cache-gb` 1–2 hangs (3/3); output bit-identical. Supports the ProcessCaches/MemoryCache-maintenance hypothesis.
- Workarounds: `--cache-gb 0`, or a watchdog that stops the process after the last pyramid level is logged and the zarr exists.

