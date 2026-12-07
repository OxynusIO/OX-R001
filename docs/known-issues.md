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

- **Status (2026-12-08):** the "no exit after error" part is the same defect as KI-003 (confirmed: forced `vc_grow_seg_from_seed` failures stay alive 0/5 on releases `20d3626` and `e2dd154` and on a local build; they exit with code 1 in 5/5 once the KI-003 defect is fixed). The long-path failure itself is separate: with the long-path manifest change from upstream PR #2545 applied and `LongPathsEnabled = 1`, a 398-character cache path traces and exits with code 0 (3/3, same area as the short-root control); not tested with `LongPathsEnabled = 0`. Not yet reported upstream.



## KI-002 — normal-grid cache location is enforced

`normal_grid_path` for a remote store must equal `<cache_root>/<scheme>/<host>/<path>` and contain `normal-grids-remote.json` with `{"url": ...}`; otherwise the tracer errors with `streaming normal grids for <url> must be cached at <root>/https/...`. `ox_r001.grow.normal_grid_dir` builds this layout.



## KI-003 — Windows: `vc_render_tifxyz` does not exit after finishing (release `20d3626`)

- Output zarr and full pyramid are written; the process stays alive. 2/2 runs on a 0.15 cm² PHerc0139 mesh, 300 s watchdog (`repro/ki003_render_no_exit.py`, 2026-12-07).

- Upstream #2562 (same symptom) was closed by #2566, which is contained in this release, so this is either a regression or specific to the release build.

- Diagnostic: after the last log line the process has exactly one thread (`Wait / UserRequest`), i.e. it hangs in static destruction / DLL detach after `ExitProcess`.
- Suspected cause (code reading at `20d3626`; confirmed 2026-12-08, see below): `vc_reader` `static ProcessCaches` holds the process `MemoryCache`, whose background vacuum threads are joined in `~MemoryCache` during static destruction; #2566 guarded the analogous `ScratchMaintenance` case on Windows but not this one. Draft: `docs/drafts/upstream-issue-render-no-exit-process-cache.md`.
- Discriminating test: `--cache-gb 0` exits cleanly (3/3, exit 0, 2 s); `--cache-gb` 1–2 hangs (3/3); output bit-identical. Supports the ProcessCaches/MemoryCache-maintenance hypothesis.
- Workarounds: `--cache-gb 0`, or a watchdog that stops the process after the last pyramid level is logged and the zarr exists.
- **Update 2026-12-08 — root cause confirmed.**
  - Reproduced on release `20d3626`, on the then-current `latest` release `e2dd154` (2026-12-07) and on our own MSYS2 UCRT64 build of `20d3626` (same preset and package list as upstream Windows CI): `--cache-gb 2` and `16` never exit (0/5 each per build); `--cache-gb 0` exits 5/5. Output arrays identical across all runs.
  - Debugger stack of the hung release binary: the only live thread is in `DLL_PROCESS_DETACH` of `libvc_reader_native.dll`, inside the destructor of the function-local `static ProcessCaches` in `vc_reader/src/cpp/cache.cpp` (introduced by #2862), which releases the `MemoryCache` and joins its maintenance threads after the OS has already ended them. The same stack was captured on the local build and, with source lines, on a `RelWithDebInfo` test program.
  - Three independent confirmations: the stack; `--cache-gb 0` (no maintenance threads) exits; guarding that static alone removes the hang in both tools.
  - **Fix prepared, to be proposed upstream:** a small change in `vc_reader` (about 10 lines) plus a CTest regression test. Local results: render exits with code 0 in 10/10 runs for `--cache-gb` 0, 2 and 16, output bit-identical to the unpatched build; both forced grow failures exit with code 1 in 5/5; `vc_reader` native tests on Linux 60/60 (59/59 before, plus the new test), on Windows the same 42 pass plus the new one. Not yet filed; the patch is not published here until the upstream issue/PR exists.
  - Limits: one machine, one small mesh (0.15 cm², 8 and 65 slices); other statics that join threads from a DLL destructor may exist on paths not exercised (VC3D GUI and other tools were not built).

