# DRAFT (not filed): Windows — `vc_grow_seg_from_seed` fails on long normal-grid cache paths and does not exit after errors

**Release:** `VC3D-20d3626-2026-12-05-win64` (villa `20d3626`), Windows 11 Home 10.0.26200.

## Summary
1. If the streaming normal-grid cache path exceeds `MAX_PATH` (260), the tracer fails when fetching or reading `metadata.json`:
   `ERROR: vc_grow_seg_from_seed: segment growth failed: normal-grid file not found: <cache_root>\https\<host>\...\.normal-grids\metadata.json`.
   An earlier variant of the same failure reported `create ...metadata.json.tmp.<id>.<id>: No such file or directory`.
2. After printing that error, the process **does not exit**. It stays alive at ~0% CPU until it is killed. The same behaviour was seen once when the seed lay outside the volume (`ERROR: seed [...] is outside the volume`).

## Reproduction (stdlib Python, public PHerc0139 data, same example as #2104)
`python ki001_long_cache_path.py --bin <path>\vc_grow_seg_from_seed.exe --work C:/ki001`
(script: OX-R001 `repro/ki001_long_cache_path.py`). It runs the same 3-generation seed twice with a 240 s watchdog:

| case | cache root length | approx. temp path length | exit code | exited before watchdog | wall |
|---|---|---|---|---|---|
| short root | 10 | 220 | 0 | yes | 51.5 s |
| long root | 191 | 401 | — (killed) | no | 240.5 s |

## Expected
- Long paths work (`\\?\` prefixes, or a long-path-aware application manifest); or, failing that, the error names the path-length cause.
- The process exits with a non-zero code after `segment growth failed`, so scripted pipelines don't hang.

## Workaround
Use a short `cache_root` (e.g. `C:/vc`) and run under an external watchdog.

## Notes
- **Related, separate report candidate (possible regression of #2562):** on the same release, which contains the #2566 fix (`3cf8f4a`, 71 commits before `20d3626`), `vc_render_tifxyz` writes the complete zarr and pyramid (log ends with `[pyramid L5] 1 chunks`) but does not exit: 2/2 runs on a 0.15 cm² PHerc0139 mesh were still alive at the 300 s watchdog. Repro: OX-R001 `repro/ki003_render_no_exit.py`. Not yet determined: whether the release build (toolchain) differs from the MSYS2 build used to verify #2566.
- Before filing: search open issues for duplicates; owner approval required.
