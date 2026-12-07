# Landscape (primary sources, checked 2026-12-07)

## Open prizes ([scrollprize.org/prizes](https://scrollprize.org/prizes))
- **2027 Grand Prize** — $800k/$100k/$50k/$50k, deadline 2027-06-25 23:59 PT, 13 eligible 8.64–9.36 µm volumes; 100% recto coverage, ≥70% legible characters per counted column, ≤8 h logged human input, tifxyz meshes integrated in VC3D, public code/data/checkpoints.
- **First Letters** — $50k per scroll (up to 5 more), ≥10 legible letters within 4 cm², 17 eligible volumes, deadline 2027-06-25.
- **3D Ink Detection** — $150k, deadline 2027-01-10; single ≤2.5 mm crop input, no segmentation; top-z third of Grand volumes reserved.
- **PHerc. Paris 4 title** — $50k. **Progress prizes** — monthly, $20k best submission guaranteed.

## Pipeline as practiced in 2026 ([2026 open problems](https://scrollprize.org/2026_open_problems))
CT (ESRF BM18) → nnU-Net-family recto surface prediction (e.g. m7) → semi-automatic tracing in VC3D (GrowPatch, Copy Out/In, Lasagna, global spiral fitting) → flattening and `vc_render_tifxyz` surface volumes → 2.5D ink models (`ink_9um`, reader-v3, Hecate, …). Organizer-stated bottlenecks: no automatic correct surface (meshes jump between wraps), imperfect dense predictions, ink models that do not generalize across scrolls.

## 2026 First Letters awards ([Substack](https://scrollprize.substack.com), [winners](https://scrollprize.org/winners))
PHerc. 343 (Oct 8), 306B (Nov 2), 211 (Nov 15), 846A and 846B (Nov 24). Common pattern: careful single-sheet surfaces (spiral fitter + m7 + lasagna, or GrowPatch seeded on fitted windings) plus ensembles or cross-scroll fine-tunes of 9 µm ink models; none used raw auto-grown meshes as is.

## Prior art on sheet switching
- Community GrowPatch study (Tang, [comparison.md](https://github.com/yupengtang/vesuvius-scroll-inference/blob/main/eval/report/comparison.md)): 31–37% of patch area moved to a neighbouring sheet under a re-seed self-consistency test; run-to-run variation comes from GrowPatch's random point offsets; multi-seed consensus evaluated.
- villa: `--rng-seed` (#2145), thread-count determinism (#2809, open), `growpatch_blend` refinement (#2696, open), wrong-sheet drift checks (#2889, open). Maintainers prefer work that produces better sheets over detectors ([#1937](https://github.com/ScrollPrize/villa/pull/1937)).

## Ink evaluation caveat
All 8 labelled PHerc. Paris 4 segments are in the training set of `ink_9um`; its documented held-out evidence is three validation-mask regions (PHerc0139 w016, PHerc0814 46527, PHerc1667 w029) ([dataset README](https://huggingface.co/buckets/scrollprize/datasets/resolve/ink_9um/README.md)).
