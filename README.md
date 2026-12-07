# OX-R001 — Operation PAPYRUS2000

Open research code and notes from **Oxynus** for the [Vesuvius Challenge](https://scrollprize.org): recovering text from carbonized Herculaneum papyri by virtual unwrapping of X-ray CT scans and ink detection.

> Independent participant work. Not affiliated with or endorsed by the Vesuvius Challenge. Results here are work in progress and are reported with their limitations, including negative results.

## Goals
1. Reproduce the current community baselines (VC3D GrowPatch surface tracing, `ink_9um` ink detection) on public data, with full provenance.
2. Make surface tracing produce fewer sheet switches on real scans, integrated into the upstream VC3D workflow rather than as a standalone tool.
3. Apply that pipeline to the First Letters prize; contribute reusable parts (surface QC, evaluation, upstream fixes) toward the 2027 Grand Prize rather than targeting it directly (see `docs/decisions.md`).
4. Evaluate every claim with a fixed, pre-registered protocol: recall at fixed false-positive rate, held-out spatial exclusion and negative controls (`docs/methods-evaluation.md`).

## Repository layout
| Path | Contents |
|---|---|
| `src/ox_r001/` | Python package: GrowPatch wrapper (`grow`), mesh QC and mosaics (`mesh_qc`, `mosaic`), ink-map scores (`ink_eval`), evaluation controls (`eval_controls`), candidate counting (`candidates`) |
| `tests/` | Unit tests (synthetic fixtures only) |
| `docs/README.md` | Documentation index and reading order |
| `docs/research-log.md` | Dated log of what was run and what happened |
| `docs/methods-evaluation.md` | Evaluation protocol: fixed-FPR recall, pAUC, controls, unit-level and per-cm² counting, pre-registration |
| `docs/preregistration/` | Experiment designs registered before scoring |
| `docs/decisions.md` | Decisions with rationale |
| `docs/landscape.md` | State of the field from primary sources, prior art |
| `docs/environment.md` | Tested hardware/software setups |
| `docs/known-issues.md` | Upstream issues found while reproducing |
| `DATA_POLICY.md` | What this repository will never contain |

## Quick start
```bash
uv run --python 3.12 --with pytest pytest -q          # tests
uv pip install -e .                                    # installs ox-grow, ox-preflight
ox-preflight                                           # read-only environment inventory
ox-grow --bin <path>/vc_grow_seg_from_seed \
  --volume <surface-prediction .zarr URL> --normal-grids <matching .normal-grids URL> \
  --seed X Y Z --box X0 X1 Y0 Y1 Z0 Z1 --out runs/r01 --name s01
```
VC3D binaries come from the official releases of [ScrollPrize/villa](https://github.com/ScrollPrize/villa/releases). Pinned upstream: `villa@20d3626e9ef32ce2cb0be3f75a157c4375d815a9` (VC3D release `VC3D-20d3626-2026-12-05`).

## Data and citation
No scan data, renders, predictions or model weights are stored here (see [DATA_POLICY.md](DATA_POLICY.md)). Data are obtained from the official public sources listed on [scrollprize.org/data](https://scrollprize.org/data) under their own licenses (CC BY-NC 4.0 unless otherwise noted; EduceLab-Scrolls terms for legacy Scroll 1–4 data).

If work here uses EduceLab-Scrolls data: Parsons, S., Parker, C. S., Chapman, C., Hayashida, M., & Seales, W. B. (2023). *EduceLab-Scrolls: Verifiable Recovery of Text from Herculaneum Papyri using X-ray CT.* arXiv:2304.02084.

## License
Code and documentation: [MIT](LICENSE). Third-party data and models keep their own licenses.
