# DRAFT (not filed): Windows — `vc_render_tifxyz` still does not exit after #2566; suspected `ProcessCaches` static joining MemoryCache vacuum threads

**Release:** `VC3D-20d3626-2026-12-05-win64` (MinGW build; includes #2566 / `3cf8f4a`). Windows 11 Home 10.0.26200.

## Observation
- `vc_render_tifxyz` writes the complete zarr and pyramid (log ends `[pyramid L5] 1 chunks`) and then never exits.
- 3/3 runs on a 0.15 cm² PHerc0139 mesh (public volume `PHerc0139/volumes/20250728140407-9.362um-1.2m-113keV-masked.zarr`). Two runs used a 300 s watchdog (OX-R001 `repro/ki003_render_no_exit.py`); the third was a manual diagnostic run.
- Thread state 15 s after the last log line: the process has **exactly one thread**, `Wait / UserRequest`, ~2 s total CPU. So `main` has returned and `ExitProcess` has terminated the other threads. A static destructor / DLL-detach handler is waiting on something those threads will never signal: the same class of hang as #2562.

## Cause (from source at `20d3626`; confirmed 2026-12-08 with a debugger stack of the hung release binary and a local rebuild, see `docs/known-issues.md` KI-003)
- `vc_reader/src/cpp/cache.cpp`: `processCaches()` holds a function-local `static ProcessCaches state` with `std::shared_ptr<MemoryCache> cache`.
- `vc_reader/src/cpp/memory_cache.hpp`: both `MemoryCache` constructors default to `background = true` and call `enable_maintenance()`, which starts 4 `vacuum_threads_`. `~MemoryCache()` calls `stop_maintenance()`, which `join()`s them.
- At process exit, `~ProcessCaches` drops the last reference, so `~MemoryCache` joins vacuum threads that `ExitProcess` has already terminated. With winpthreads this join can wait forever.
- #2566 applied the Windows guard to `ScratchMaintenance` (and `thread_pool.hpp` `StaticPool` has the same `#ifndef _WIN32` guard). `ProcessCaches` does not have it.

## Discriminating test (supports the hypothesis)
`MemoryCache(max_bytes)` starts maintenance threads only `if (background && max_bytes)`. Same mesh, same release, only `--cache-gb` changed:

| `--cache-gb` | runs | exited | exit code | wall |
|---|---|---|---|---|
| 0 | 3 | 3/3 | 0 | 2.0 s |
| 1 or 2 | 3 | 0/3 (killed at 120–300 s) | — | — |

Output zarr level 0 is bit-identical between `--cache-gb 0` and `--cache-gb 2` (8 × 520 × 520).

## Suggested fix (same convention as #2566)
On Windows, do not destroy the process cache from a static destructor. Either heap-allocate `ProcessCaches` and never delete it, or guard its destructor with `#ifndef _WIN32` and release `state.cache` without joining. Add a regression test like `test_native_scratch_shutdown` (DLL exercising `processMemoryCache()`, then return from `main`, `TIMEOUT 10`).

## Caveats
- The hypothesis comes from code reading plus the thread-count observation. Other static objects that join threads could also contribute. A stack dump (procdump/cdb) or a build with the guard would confirm it.
- Workarounds meanwhile: `--cache-gb 0` (no in-memory cache, so no vacuum threads; performance impact on large renders not measured), or kill the process after the last pyramid level is logged and the zarr exists.

Status 2026-12-08: root cause confirmed; a fix with a regression test is prepared and will be proposed upstream together with this issue.
