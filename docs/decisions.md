# Decisions

| Date | Decision | Rationale |
|---|---|---|
| 2026-12-07 | Baseline first: reproduce VC3D GrowPatch and `ink_9um` before proposing changes | Prize rules reward measured improvement on real data integrated with community tools |
| 2026-12-07 | Pin upstream `ScrollPrize/villa@20d3626` / VC3D release `VC3D-20d3626-2026-12-05` | Release binaries built from the same commit; reproducible reference |
| 2026-12-07 | Do not build another sheet-switch *detector* | Prior community work exists and maintainers ask for better sheets instead (villa PR #1937); see `landscape.md` |
| 2026-12-07 | Primary near-term target: First Letters on an eligible scroll whose ink is reported visible but which lacks clean segmentation; geometry improvements serve that target and the Grand Prize | Highest expected value per unit of compute for a single participant; see `landscape.md` |
| 2026-12-07 | Ink baseline evaluation only on regions documented as held out (`ink_9um` validation masks); no Paris 4 segment is clean for current checkpoints | Avoid train/test overlap |
| 2026-12-07 | Public repo holds code and methods only; scan-derived imagery and readings stay private | Data agreement and prize disclosure rules (`DATA_POLICY.md`) |
| 2026-12-07 | Vesuvius Challenge Data Agreement signed and its receipt confirmed before any data access; work proceeds under its terms | Required for access to challenge data; governs what may be published (`DATA_POLICY.md`) |

## 2026-12-07 — In-loop fold rejection for GrowPatch: open, proceed with measurement first
Upstream review at `villa@20d3626` (read-only):
- #2696 (draft): post-growth blend toward an independent trace; does not address sheet switches. #2889 (draft): trust classes and normal-drift check for Inpaint fills. Neither changes GrowPatch growth. #1937: maintainers prefer better sheets over detectors.
- Nearest neighbours: #2827 (direction-field guidance in the same Ceres solve), #2896/#1914 (reference-ray residual currently ineffective), #2809 (thread-count determinism).
- `core/src/GrowPatch.cpp` `tracer_body`: solved candidates are accepted without an orientation check; `gen_normal_loss` is direction-unaware (`abs(dot)` in `NormalConstraintPlane`); `compute_surface_normal_at` re-orients each new normal to agree with a neighbour, hiding grid inversions.
Plan: (1) measure on published segments whether sheet switches coincide with raw grid-normal flips (hairpins) or keep orientation (clean jumps) before writing solver code; (2) if justified, opt-in `fold_check` / `fold_dot_th` / `fold_radius` that rejects (or hinge-penalises) candidates whose raw normal opposes the local established patch; default output unchanged; (3) paired evaluation, same seeds/RNG/threads, flag off vs on, reporting folds, wrong-sheet share vs published segment, grown area, generations, runtime.

## 2026-12-07 — Fold rejection downgraded
Measurement before implementation (see research log): on the tested region, cross-seed sheet disagreements are parallel jumps (0.4% normal-flip rate), so an in-loop normal-flip constraint would not address them. Not implementing it as the primary Progress contribution. Hairpins remain real (6–21% of vertices per trace); a cheap opt-in hairpin guard may still be worth proposing, but only with paired evidence on published segments.

---

Records from 2026-12-08 on use a fixed format: context, options, decision, rationale, consequences, status.

## DR-2026-12-08-1 — Interpretation of the First Letters area rule
- **Context:** the rule ([scrollprize.org/prizes](https://scrollprize.org/prizes), read 2026-12-08) asks for an image "showing at least 10 visible and legible letters within a single 4 cm² area". Our earlier planning implicitly assumed a 4 cm² surface and a single line of ten letters. An external review pointed out that the text does not require one line.
- **Options:** (a) require ≥ 4 cm² of recovered surface and one line; (b) require only that ≥ 10 legible letters fit inside one 4 cm² area, on one or several lines.
- **Decision:** (b). The recovered surface need not itself be 4 cm²; letters may span lines within the area.
- **Rationale:** literal reading of the rule; surface requirements in planning are set by what must hold ten letters (about 1–2 cm of continuous single-sheet surface for one line, less width for several lines).
- **Consequences:** narrow surface pieces (about 1 cm wide) are not excluded a priori. Independent re-tracing of any candidate surface is still required for confirmation. The rule text is re-read verbatim, and organizers are asked if in doubt, before any submission.
- **Status:** adopted.

## DR-2026-12-08-2 — 2027 Grand Prize not targeted directly
- **Context:** the Grand Prize requires 100 % recto coverage of a scroll, ≥ 70 % legible characters per counted column and at most 8 hours of logged human input ([prizes](https://scrollprize.org/prizes)). Our resources: one 6 GB laptop GPU and $0 default compute budget.
- **Options:** (a) direct Grand Prize pipeline work; (b) work on components that serve both First Letters and later Grand Prize pipelines (surface reliability, evaluation, upstream fixes).
- **Decision:** (b).
- **Rationale:** whole-scroll automatic segmentation and reading at the required coverage is far beyond a single participant's compute; the 8-hour cap removes the advantage of manual surface work. The team's own estimate of success by direct work is very low (judgement, not measurement).
- **Consequences:** Grand Prize relevance is a by-product; reusable code and upstream contributions are prioritised over Grand-Prize-specific tooling.
- **Status:** adopted; revisit if public whole-scroll surfaces become reliable.

## DR-2026-12-08-3 — Prioritise surface and coverage diagnosis over model training
- **Context:** stock readers reproduce known text on organizer surfaces (r = 0.87) but show strokes on only a minority of automatically estimated pieces of the same scroll; a single-scroll fine-tune did not beat stock reader-v3 (`research-log.md`, 2026-12-08); multi-scroll training is data-preparation-bound (141 GB+ of CT for 17-plane re-renders) and licence-uncleared.
- **Options:** (a) train multi-scroll readers now; (b) first measure whether the surface or the reader limits letter recovery; (c) widen search coverage with stock readers only.
- **Decision:** (b), with (c) in parallel where cheap. Multi-scroll training is deferred until the diagnosis shows the reader is the limiting factor.
- **Rationale:** four of the five 2026 First Letters winners corrected the surface by hand or with an independent second source before inking, and the fifth selected one good grown segment after reviewing many (`landscape.md`); our own measurements show automatic traces jump sheets. Training a better reader on a wrong surface cannot recover letters.
- **Consequences:** pre-registered experiment `docs/preregistration/2026-12-08-surface-vs-reader.md`; evaluation protocol `docs/methods-evaluation.md`.
- **Status:** adopted; experiment running.

## DR-2026-12-08-4 — Single-scroll fine-tuning on PHerc1447 labels closed
- **Context:** fine-tuning reader-v3 on one labelled PHerc1447 winding; stop rule fixed before the last variant: beat stock reader-v3 on both pAUC to 5 % and TPR at 0.6 % FPR on the held-out winding.
- **Options:** (a) continue tuning hyper-parameters on the same labels; (b) close.
- **Decision:** (b).
- **Rationale:** stock reader-v3 0.241 / 0.147 vs best fine-tune 0.208 / 0.089 and variant 0.185 / 0.106; overfitting within ~100 steps on 325 patches; more tuning on the same labels would select on development data.
- **Consequences:** the tested pipeline (spatial split, 3-D exclusion, decoy, early stopping, resume) is kept for future hand labels on a target scroll or for multi-scroll data. No checkpoint is published (CC BY-NC labels).
- **Status:** closed.

## DR-2026-12-08-5 — Evaluation at fixed false-positive rate; correction of held-out status
- **Context:** whole-curve ROC-AUC and fixed-0.5 metrics misled in the fine-tuning study; the training-data audit showed that the `ink_9um` validation regions used on 2026-12-07 are in reader-v3's training set.
- **Decision:** primary metrics are TPR at fixed FPR and pAUC to 5 %, with blank-papyrus, decoy and gap-null controls and unit-level counts (`docs/methods-evaluation.md`). Held-out status is checked against each checkpoint's embedded training list. Once used for selection or stopping, a held-out block becomes development data and results must be confirmed on a fresh block.
- **Consequences:** supersedes the 2026-12-07 row "Ink baseline evaluation only on regions documented as held out (`ink_9um` validation masks)" for any reader other than `ink_9um`.
- **Status:** adopted.
