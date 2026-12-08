# Pre-registration: surface placement vs reader sensitivity on known text (PHerc1447)

**Registered:** 2026-12-08, before any prediction of this experiment was scored or viewed. **Amended:** 2026-12-08 (section 4), also before any scoring. **Status:** planned / running; **results pending**. Results will be appended to `research-log.md` with a reference to this file, whatever they show.

## 1. Question

When public ink readers fail to show known letters on an automatically estimated surface, how much of the loss is due to (a) the reader, (b) cutting the surface into small pieces, (c) the estimated surface position, and can (d) a simple correction of that position recover it?

Context: on PHerc1447, our render of the organizers' mesh plus reader-v4 reproduces the organizers' published ink map (r = 0.87, forward layer order). On public whole-scroll unwraps of the same scroll (HerculeX sheets, HF `broekzak/herculex_sheets` @ `65a0167`, CC BY-NC 4.0; code [adambetka2/HerculeX](https://github.com/adambetka2/HerculeX), MIT), thin strokes appeared on only a minority of pieces near known text. This experiment separates the possible causes.

## 2. Data and fixed settings

- Text and labels: PHerc1447 labelled windings w058/w060 (HF `YoussefMoNader/ink-8um-pherc1447-surfaces` @ `7e4d918`, CC BY-NC 4.0), 8.64 µm scan.
- Readers: stock reader-v3 (HF `domenicor046/reader-v3` @ `aee1d64`, MIT) and stock reader-v4; no training in this experiment.
- Same pixel size (8.64 µm), same layer spacing (1 voxel), same render (`vc_render_tifxyz --scale 1`, 64 slices, flipped normals), same inference (upstream, 17 layers, 50 % overlap, Hann blending).
- Thresholds frozen per reader from the held-out fixed-FPR evaluation of the fine-tuning study: primary at FPR 0.6 % (reader-v3 level 172, reader-v4 level 172), secondary at FPR 2 % (reader-v3 144, reader-v4 147).
- Layer order: organizer mesh in the validated forward order; pieces per piece from geometry (sign of the median dot product between the piece normal and the organizer mesh normal at matched vertices), never from predictions. Forward-only and reverse-only results also reported.
- Matching pieces to labelled windings uses geometry only: a piece node is matched if it lies within 12 voxels (3-D) of a labelled vertex, about half the w058-w060 winding separation (median 26 voxels).

## 3. Versions compared

| version | surface | isolates |
|---|---|---|
| **A** | organizers' intact mesh (with context margin) | reader ceiling on a good surface |
| **B** | organizers' geometry cut into the same piece footprints, spacing, gaps, edge padding and tile alignment as the HerculeX pieces (each piece node replaced by its nearest organizer-mesh point, ≤ 40 voxels, else invalid) | A → B: cost of fragmentation alone |
| **C** | HerculeX pieces as published | B → C: cost of the estimated surface position |
| **D** | C re-snapped: per 64 px tile, surface moved along the normal to the 3-layer-smoothed intensity maximum within ±10 layers, 3 × 3 tile median filter, 17-layer window re-cut per pixel; plus a global offset sweep (−6 … +6 layers) for all versions | whether a simple placement correction recovers C |

Caveat registered in advance: snapping to an intensity maximum is proximity to a brightness peak, not proof of the written face. A failed D does not exclude surface error.

## 4. Scoring (amendment, before measuring)

- Scored only on **common confidently labelled pixels**: pixels in the piece frame whose transferred label is in the trusted mask and that have a prediction in all of A, B, C, D (and, in the sweep, at that offset).
- Units and rule as in `docs/methods-evaluation.md` section 6: 256 px tiles, text tile ink ≥ 5 %, blank tile no ink, a unit shows ink if ≥ 1 % of its usable pixels reach the frozen threshold. Reported per version × reader: unit recall, blank-unit positive rate, pixel TPR/FPR; also per piece.
- Coverage: fraction of piece area each version could match to the labelled sheet.
- Split by local compaction: a tile is *open* if the smoothed mean intensity profile of the C render has a minimum ≤ 0.7 × sheet value within ±18 layers, else *compact*.
- Blinded visual check: per piece, side-by-side panels at one physical scale with the four versions in random order (labelled P/Q/R/S) plus the label row; the key is stored separately and opened only after the reviewer has judged which known strokes remain recognisable.

## 5. Decision table (fixed before scoring)

| outcome | reading | next action |
|---|---|---|
| A weak for both readers | reader weak on this scroll, or render/label misalignment | audit render/label alignment first; then reader work |
| loss mostly at A → B | piece edges / tiling cost | fix piece rendering and edge context |
| loss mostly at B → C, and D recovers most of it | placement was the limiter and is fixable | apply the correction widely |
| loss at B → C, D does not recover | surface still limiting; simple re-snap insufficient | invest in surface tracing (grow / refine own surfaces) |
| all versions preserve strokes | neither surface nor reader is the main limiter here | widen search coverage |

A non-improvement after D is **not** evidence that the surface is fine (it tests one crude correction only).

## 6. Limits known in advance

- One scroll, two labelled windings, model-assisted labels; PHerc1447 has many tiles with a clear inter-sheet gap, so compacted papyrus may behave differently. The compaction split is reported for that reason.
- Thresholds come from a block that has already been used for development decisions (`methods-evaluation.md` section 4).

## 7. Outcome (added 2026-12-08, after scoring; sections 1–6 unchanged)

**Sample deviation.** The originally selected surface pieces lay two or more windings away from the labelled sheets (67–300 voxels), so they could not be scored against the labels. We substituted the pieces of the same published unwrap whose nodes lie within 12 voxels of the labelled text (12 pieces, 1.25 cm² matched to labels). Selection used geometry only, before any prediction was viewed.

Reader-v3, forward layer order, no offset, threshold frozen at the 0.6 % FPR value:

| Version | Text tiles with ink | Ink pixels recovered | Non-ink pixels flagged |
|---|---|---|---|
| A — reference mesh | 5/12 (0.42) | 7.5 % | 0.67 % |
| B — reference cut into piece footprints | 5/12 (0.42) | 9.9 % | 1.07 % |
| C — estimated pieces as published | 3/12 (0.25) | 6.4 % | 0.62 % |
| D — C snapped to brightest layer | 2/12 (0.17) | 3.4 % | 0.33 % |

- A → B: no loss. Shifting inference tiles by half a stride changed no comparison (r = 0.98 between tilings).
- B → C: about one third fewer ink pixels; the estimated pieces sit a median 5.5 voxels off the reference surface, with 13.5 % of their area within ±3 voxels.
- D did not recover the loss; the reference mesh itself lies on the brightest layer in only 35 % of tiles, so intensity maximum is not a proxy for the written face.
- Reading under section 5: *loss at B → C, D does not recover* → surface placement remains limiting; simple re-snapping is the wrong correction. Next: better surface tracing, validated against reference meshes.
- Limits: 12 text tiles and no blank tiles; the tile-level difference alone is not significant, and the direction rests on pixel rates (≈1.6 M pixels) and the measured geometry. Blinding of the visual check was partial (version A is recognisable by its outline). One scroll with a clear inter-sheet gap on many tiles.

### 7.1 Post-hoc robustness check: matched false-positive rate (added after scoring)
An external review pointed out that at the shared threshold the background rate differed by version (B 1.07 %, C 0.62 %, D 0.33 %), so part of the B → C drop could be a threshold effect. We re-scored the saved predictions with a per-version threshold set to the same observed background rate. Achieved rates are shown (8-bit thresholds).

| Version | FPR ≈ 0.6 %: ink px recovered (text tiles) | FPR ≈ 1 %: ink px recovered (text tiles) | pAUC to 5 % |
|---|---|---|---|
| A — reference mesh | 7.0 % (4/12) | 8.9 % (5/12) | 0.129 |
| B — reference cut into piece footprints | 8.3 % (5/12) | 9.6 % (5/12) | 0.126 |
| C — published pieces | 6.2 % (3/12) | 7.2 % (3/12) | 0.107 |
| D — C snapped to brightest layer | 4.4 % (2/12) | 5.5 % (3/12) | 0.087 |

The B → C loss survives matching but is smaller: about −25 % of recovered ink pixels (previously −35 %) and −15 % pAUC. A → B still shows no loss; D remains below C. The conclusion of §7 stands with a smaller effect size. We now compare methods at matched observed FPR by default.

### 7.2 Follow-up: can a rigid depth shift repair the estimated pieces? (pre-registered before measurement; negative)
Design and decision rule were fixed before any new prediction existed: shift each estimated piece along its normals by one scalar and score at matched observed FPR; the idea is kept only if the oracle shift (the piece's median signed distance to the reference surface) recovers at least half of the B → C loss at both rates.

| Arm | Ink px recovered, FPR ≈ 0.6 % | FPR ≈ 1 % | pAUC to 5 % |
|---|---|---|---|
| B — reference cut into piece footprints | 8.3 % | 9.6 % | 0.126 |
| C — published pieces | 6.2 % | 7.2 % | 0.107 |
| E — oracle per-piece shift | 6.0 % | 7.4 % | 0.106 |
| Label-free rule (brightest mean layer per piece) | 6.3 % | 7.7 % | 0.107 |
| Best shift per piece chosen with labels (upper bound, reference only) | 6.7 % | 8.2 % | 0.131 |

Outcome: the oracle shift recovers none of the loss at 0.6 % and about 7 % of it at 1 %; the rule is not met and the idea is closed. The label-free rule left every piece where it was. Even the label-chosen shift stays below B. The pieces are tilted through the sheet (about ±9 voxels within a piece), so the placement error is a spatially varying displacement, not a constant offset. Limitation: 12 tiles in 4 pieces on one scroll.
