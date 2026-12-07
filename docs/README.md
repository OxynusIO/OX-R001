# OX-R001 documentation

Index of the Oxynus team's research documentation for Operation PAPYRUS2000. For installation, quick start and repository layout, see the [project README](../README.md). For what this repository will never contain, see [DATA_POLICY.md](../DATA_POLICY.md).

## Suggested reading order
1. [Landscape](landscape.md): the open prizes, rules and the state of the field from primary sources.
2. [Decisions](decisions.md): what we decided, the options we considered and why.
3. [Research log](research-log.md): dated record of experiments, results and limitations, including negative results.
4. [Evaluation methods](methods-evaluation.md): how every reported result is scored.
5. [Pre-registrations](#pre-registrations): experiments whose design and decision rules were fixed before measurement.

## Contents

### Research record
| Document | Purpose |
|---|---|
| [research-log.md](research-log.md) | Chronological log: question, method, data and versions, commands, results, limitations, conclusion |
| [decisions.md](decisions.md) | Decision records: context, options, decision, rationale, consequences, status |
| [landscape.md](landscape.md) | Prizes, eligible volumes, published winning methods, public datasets and their licences |

### Methods
| Document | Purpose |
|---|---|
| [methods-evaluation.md](methods-evaluation.md) | Evaluation protocol: fixed-FPR recall, pAUC to 5 %, blank-papyrus rate, shifted-label decoy, spatial exclusion, null and neighbour controls, candidate counting per reviewed cm² |

Implementation of the methods: `src/ox_r001/ink_eval.py`, `src/ox_r001/eval_controls.py`, `src/ox_r001/candidates.py`, with unit tests in `tests/`.

### Pre-registrations
| Document | Status |
|---|---|
| [2026-12-08 — Surface placement vs reader sensitivity (PHerc1447)](preregistration/2026-12-08-surface-vs-reader.md) | Running; results pending |

Results are appended to the research log with a reference to the pre-registration, whatever they show.

### Engineering
| Document | Purpose |
|---|---|
| [environment.md](environment.md) | Tested hardware and software environments |
| [known-issues.md](known-issues.md) | Upstream issues found while reproducing the community pipeline |
| [drafts/upstream-issue-render-no-exit-process-cache.md](drafts/upstream-issue-render-no-exit-process-cache.md) | Draft upstream issue (not yet filed): render process does not exit on Windows |
| [drafts/upstream-issue-windows-long-path-hang.md](drafts/upstream-issue-windows-long-path-hang.md) | Draft upstream issue (not yet filed): long normal-grid cache paths on Windows |

## Conventions
- Dates are ISO 8601 (UTC+4 unless stated). Upstream code, models and datasets are cited with pinned commits or revisions.
- Every result states its data, its controls and its limitations. Negative results are recorded with the same care as positive ones.
- Decision rules are fixed before the data they govern are scored; later changes are dated and recorded in [decisions.md](decisions.md).
- No scan data, renders, ink predictions, labels, model weights or coordinates of possible text are published here ([DATA_POLICY.md](../DATA_POLICY.md)).
