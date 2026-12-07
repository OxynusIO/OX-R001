# Decisions

| Date | Decision | Rationale |
|---|---|---|
| 2026-12-07 | Baseline first: reproduce VC3D GrowPatch and `ink_9um` before proposing changes | Prize rules reward measured improvement on real data integrated with community tools |
| 2026-12-07 | Pin upstream `ScrollPrize/villa@20d3626` / VC3D release `VC3D-20d3626-2026-12-05` | Release binaries built from the same commit; reproducible reference |
| 2026-12-07 | Do not build another sheet-switch *detector* | Prior community work exists and maintainers ask for better sheets instead (villa PR #1937); see `landscape.md` |
| 2026-12-07 | Primary near-term target: First Letters on an eligible scroll whose ink is reported visible but which lacks clean segmentation; geometry improvements serve that target and the Grand Prize | Highest expected value per unit of compute for a single participant; see `landscape.md` |
| 2026-12-07 | Ink baseline evaluation only on regions documented as held out (`ink_9um` validation masks); no Paris 4 segment is clean for current checkpoints | Avoid train/test overlap |
| 2026-12-07 | Public repo holds code and methods only; scan-derived imagery and readings stay private | Data agreement and prize disclosure rules (`DATA_POLICY.md`) |

## 2026-12-07 — In-loop fold rejection for GrowPatch: open, proceed with measurement first
Upstream review at `villa@20d3626` (read-only):
- #2696 (draft): post-growth blend toward an independent trace; does not address sheet switches. #2889 (draft): trust classes and normal-drift check for Inpaint fills. Neither changes GrowPatch growth. #1937: maintainers prefer better sheets over detectors.
- Nearest neighbours: #2827 (direction-field guidance in the same Ceres solve), #2896/#1914 (reference-ray residual currently ineffective), #2809 (thread-count determinism).
- `core/src/GrowPatch.cpp` `tracer_body`: solved candidates are accepted without an orientation check; `gen_normal_loss` is direction-unaware (`abs(dot)` in `NormalConstraintPlane`); `compute_surface_normal_at` re-orients each new normal to agree with a neighbour, hiding grid inversions.
Plan: (1) measure on published segments whether sheet switches coincide with raw grid-normal flips (hairpins) or keep orientation (clean jumps) before writing solver code; (2) if justified, opt-in `fold_check` / `fold_dot_th` / `fold_radius` that rejects (or hinge-penalises) candidates whose raw normal opposes the local established patch; default output unchanged; (3) paired evaluation, same seeds/RNG/threads, flag off vs on, reporting folds, wrong-sheet share vs published segment, grown area, generations, runtime.

## 2026-12-07 — Fold rejection downgraded
Measurement before implementation (see research log): on the tested region, cross-seed sheet disagreements are parallel jumps (0.4% normal-flip rate), so an in-loop normal-flip constraint would not address them. Not implementing it as the primary Progress contribution. Hairpins remain real (6–21% of vertices per trace); a cheap opt-in hairpin guard may still be worth proposing, but only with paired evidence on published segments.
