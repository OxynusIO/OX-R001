# Evaluation methods for ink detection and surface placement

Version 2026-12-08. This document fixes how the Oxynus team scores ink-detection maps and surface variants. It applies to every result we report in `research-log.md`. Changes to it are dated and recorded in `decisions.md`; a rule is never changed after the data it governs has been scored.

Implementation: `src/ox_r001/ink_eval.py` (scores), `src/ox_r001/eval_controls.py` (splits, exclusion, decoys, nulls), `src/ox_r001/candidates.py` (candidate counting). All functions are unit-tested on synthetic fixtures.

## 1. Principles

1. **The unit of interest is legible text, not pixels.** Pixel metrics are used to rank models and choose thresholds; claims about letters need unit-level and human-review evidence (sections 6-7).
2. **Low false-positive rates matter most.** A reader that marks more blank papyrus at the same recall is worse for reading, even with a higher ROC-AUC.
3. **Every comparison is paired.** Same pixels, same render, same layer order, same thresholds rule, same inference settings.
4. **Decision rules are written before scoring** (section 8). Negative results are reported with the same detail as positive ones.

## 2. Labels and regions

- Labels are a binary ink map plus a *trusted* mask: pixels whose label (ink or no ink) may be used. Unlabelled pixels outside the trusted mask are never treated as background.
- Labels used so far are public, model-assisted human labels (for PHerc1447: HF `YoussefMoNader/ink-8um-pherc1447-surfaces`, CC BY-NC 4.0). Scores therefore measure agreement with those labels, not ground truth.
- Each evaluation names its zones: **training**, **validation** (used for early stopping / selection), **held-out** (never used for any choice), **near-training** (held-out labels too close to training in 3-D; reported separately and never used as evidence of generalisation), **blank papyrus** (section 5).

## 3. Pixel scores at fixed false-positive rate

Prediction maps are uint8 (0-255). Scores come from 256-bin histograms, so they are exact at 8-bit resolution.

- **Threshold for a target FPR:** the lowest 8-bit level *t* whose false-positive rate `P(pred >= t | background)` on the reference zone does not exceed the target. The *achieved* FPR is reported because 8-bit levels cannot hit a target exactly.
- **Reported points:** recall (TPR) at FPR 0.6 %, 1 %, 2 % and 5 %, with the threshold level.
- **pAUC to 5 %:** area under the ROC curve on FPR ∈ [0, 0.05] divided by 0.05, i.e. the mean recall over that range (linear interpolation between levels). A random scorer gives 0.025. This is the primary ranking metric.
- **Secondary:** ROC-AUC (ties count half), average precision, balanced accuracy at 0.5. ROC-AUC is reported but never used alone: in our fine-tuning study a model with higher AUC (0.779 vs 0.735) recalled less ink at every FPR ≤ 5 % (`research-log.md`, 2026-12-08).
- **Calibration vs ranking:** a rise in positives at a fixed 0.5 threshold can be pure calibration shift. Thresholds are therefore matched by FPR before comparing models. Thresholds set on one dataset (e.g. a held-out text block) and frozen for use on another are stated as such.

## 4. Held-out data and spatial exclusion

- **Spatial split with a guard gap.** Validation is a band of the trusted-label extent; a gap of at least one model input patch (384 px for reader-v3/v4) on both sides is removed from training, so no supervised training patch sees a validation pixel as context.
- **3-D exclusion.** Windings of a scroll are close in 3-D but far apart on a flattened surface (on PHerc1447, adjacent labelled windings are a median 26 voxels apart, minimum 0.7). Held-out pixels are protected by removing training **supervision and CT input** within 2 mm in 3-D of any held-out vertex. Training vertices without valid geometry are excluded because their position is unknown.
- **Held-out text is fixed before any model is run** on the renders that contain it, and recorded in a manifest with hashes of labels and renders.
- **Development vs confirmation.** Once a held-out block has been used to select a model or decide to stop, it becomes development data. Any pipeline that is then locked must be confirmed on a fresh spatial block (or a scroll the reader was never trained on).
- **Training-set overlap of public readers.** Held-out status is checked against the training list embedded in each published checkpoint, not only against dataset READMEs (see `research-log.md`, 2026-12-08, training-data audit).

## 5. Negative controls

- **Blank papyrus (pixels):** trusted background pixels farther than 0.5 mm from any labelled stroke; report the fraction above each fixed-FPR threshold.
- **Blank strip (region):** a window chosen *from labels only* before any prediction is viewed (first fully trusted window with no ink within a margin); refused if no clean window exists.
- **Shifted-label decoy:** (a) score every model against labels rolled by a fixed vector of 3-4 mm; (b) train one decoy model with the identical recipe on shifted training labels. A real model should be near chance in (a) and clearly above the decoy model in (b). Caveat: text lines are periodic, so a fixed shift can land partly on real text; the decoy is not a pure null (our decoy's validation balanced accuracy drifted from 0.50 to 0.57 over 600 steps).
- **Gap null (surface experiments).** To test whether a response is tied to the sheet, the same reader is run on a slab centred in the inter-sheet gap along the normal. A *fixed* offset is not used: it may land on the neighbouring sheet, which can carry real ink. **Validity rule:** per tile, the null exists only where the reader's whole input slab (17 layers, widened by 2 layers) lies closer to the gap intensity than to the sheet intensity on the tile's mean profile: `p <= p_gap + 0.5 (p_sheet - p_gap)` for every layer. Elsewhere the null is reported as **unavailable** and no substitute is used. On compacted papyrus with no air gap, the null is therefore often unavailable, and that is reported rather than hidden.
- **Neighbour-sheet arm:** the next sheet beyond the gap is read separately. It is informative (it may carry its own ink), never a null.

## 6. Unit-level scoring

For decisions that concern readability:
- Tiles of 256 × 256 px (about 2.2 mm at 8.64 µm) with at least 50 % trusted and predicted pixels. **Text** tile: ink ≥ 5 % of usable pixels; **blank** tile: no ink pixel; others are mixed and only enter pixel totals.
- A unit **shows ink** if at least 1 % of its usable pixels are at or above the frozen threshold.
- Reported: unit recall (text units shown), blank-unit positive rate, pooled pixel TPR/FPR. Units may be pooled by surface piece with the same class rule.

## 7. False positives per reviewed area

Human review counts marks, not pixels, so false positives on blank controls are also counted as **stroke and row candidates per cm² reviewed**:
- **Stroke candidate:** an 8-connected component of the binarised map (at the frozen fixed-FPR threshold) with 150-20,000 px, major axis 80-700 px and elongation ≥ 2 (defaults for ~8.6-9.4 µm renders: letters about 2-4 mm high, strokes about 0.2-0.5 mm wide).
- **Row candidate:** ≥ 3 stroke candidates chained along the text direction, each within 150 px of the row's mean line and within 600 px of the previous one.
- **Area:** each physical pixel is counted once, however many readers or layer orders are applied to it; a candidate counts if its centroid is inside the reviewed area. The per-patch rate distribution (10th/50th/90th percentile) is reported so one dense patch cannot pass for a general rate, and each physical patch is counted once.
- Shape rules are fixed before any map of the experiment is viewed. Cracks and fibre structure produce letter-like marks; the rate on blank controls is the baseline against which any target count is read.

## 8. Pre-registration

Before an experiment is scored, its record states: the question, the metric, thresholds (or the rule that sets them and on which data), units, controls, and a decision table mapping outcomes to next actions, including a stop rule. Amendments are allowed only before any prediction of that experiment has been scored or viewed, and are dated. Results that fall outside the table are reported as such, not reinterpreted. Example: `docs/preregistration/2026-12-08-surface-vs-reader.md`.

## 9. Layer order and other conventions

- The layer order of a render (which face the reader treats as "front") is decided on training data or from geometry, never on the evaluation zone. Example: the public PHerc1447 renders are stored in the opposite order to the reader convention (reader-v3 AUC 0.49 as stored vs 0.84 reversed on the training zone).
- Inference settings are part of the protocol: upstream inference, 384 px tiles, 50 % overlap, Hann blending, unless stated otherwise.
- Every run records commands, upstream commit, SHA-256 of checkpoints, labels and configs, package versions, GPU, wall time and peak memory.
