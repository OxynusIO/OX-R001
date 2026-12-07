# Decisions

| Date | Decision | Rationale |
|---|---|---|
| 2026-12-07 | Baseline first: reproduce VC3D GrowPatch and `ink_9um` before proposing changes | Prize rules reward measured improvement on real data integrated with community tools |
| 2026-12-07 | Pin upstream `ScrollPrize/villa@20d3626` / VC3D release `VC3D-20d3626-2026-12-05` | Release binaries built from the same commit; reproducible reference |
| 2026-12-07 | Do not build another sheet-switch *detector* | Prior community work exists and maintainers ask for better sheets instead (villa PR #1937); see `landscape.md` |
| 2026-12-07 | Primary near-term target: First Letters on an eligible scroll whose ink is reported visible but which lacks clean segmentation; geometry improvements serve that target and the Grand Prize | Highest expected value per unit of compute for a single participant; see `landscape.md` |
| 2026-12-07 | Ink baseline evaluation only on regions documented as held out (`ink_9um` validation masks); no Paris 4 segment is clean for current checkpoints | Avoid train/test overlap |
| 2026-12-07 | Public repo holds code and methods only; scan-derived imagery and readings stay private | Data agreement and prize disclosure rules (`DATA_POLICY.md`) |
