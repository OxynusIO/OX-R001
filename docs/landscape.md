# Landscape (primary sources, checked 2026-12-07; updated 2026-12-08)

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
**Update 2026-12-08:** those three regions are in the training set of reader-v3 (read from the config embedded in the `domenicor046/reader-v3` checkpoint), so they are not held out for reader-v3. Clean held-out options for reader-v3 are PHerc0841, Paris 1 fragments and PHerc1447 (see `research-log.md`, training-data audit).

## Winners' public methods, 2026 First Letters (8-9 µm)
From the winners' public repositories and the organizers' [Substack](https://scrollprize.substack.com) posts; claims are the authors', not re-verified by us unless stated.
- **PHerc. 343** ([Nieuwlaar/pherc343-first-letters](https://github.com/Nieuwlaar/pherc343-first-letters)): villa spiral fit on one height band with m7 distance field, tracks and Lasagna normals; nodes snapped along the normal onto the nearest predicted sheet; Lasagna flattening; mean z-score of four public / own models (none trained on 343) over a depth sweep; reproducible image with hashed inputs.
- **PHerc. 306B** ([SirProdigle/pherc0306b-first-letters](https://github.com/SirProdigle/pherc0306b-first-letters)): broad screening of one band of every eligible scroll, ranked automatically; claim surface grown with GrowPatch and corrected where two independent spiral fits and a sheet tracker agree; product of two model families, one fine-tuned 600 steps on half PHerc1447 human labels and half machine labels from other surfaces of the same scroll; 2 mm 3-D exclusion around the claim; controls: depth shuffle, blank strip, decoy with shifted labels, held-out known text (PHerc0841).
- **PHerc. 211** ([priyankaranke/vesuvius-studio-multiscroll-cpt](https://github.com/priyankaranke/vesuvius-studio-multiscroll-cpt)): a 223 M-parameter 3-D U-Net on 16 planes of native ~9 µm CT, trained on labels distilled from 2 µm ink models of similar scrolls; full-height spiral fit refined by hand in VC3D. Needs an 80-96 GB GPU.
- **PHerc. 846B** ([brkzak/Pherc0846B_submission](https://github.com/brkzak/Pherc0846B_submission)): one grown segment (19.7 cm²), 17-layer render, stock reader-v3 through upstream inference, no fine-tune; found after reviewing many segments.
- **PHerc. 846A** ([jeff-j-chen/HercUeNet](https://github.com/jeff-j-chen/HercUeNet), [jeff-j-chen/fiber-sheet](https://github.com/jeff-j-chen/fiber-sheet)): hand-unrolled sheets in VC3D refined with fibre tracing; iterative hand labels on the same scroll; z-score ensemble of three short, early-stopped fine-tunes; 18-25 voxel 3-D exclusion around the prize sheet.
- **Common pattern:** a single-sheet surface fixed by hand or by an independent second source; stock reader-v3 as default reader; short, early-stopped fine-tunes with human labels where used; explicit controls in the submission. Where a surface was used without correction (846B), it was one segment selected after reviewing many.

## Public whole-scroll surfaces
- **HerculeX sheets** ([HF `broekzak/herculex_sheets`](https://huggingface.co/datasets/broekzak/herculex_sheets), revision `65a0167` used by us; card licence **CC BY-NC 4.0**): one tifxyz sheet per scroll for 21 scrolls (about 236,000 cm² in total), produced by [HerculeX](https://github.com/adambetka2/HerculeX) (**MIT**), grid step 16 voxels, coordinates in level-0 voxels of the public masked 1.2 m volumes. Each sheet is stored as many small pieces. Use in a prize submission depends on the CC BY-NC terms and is unresolved for us.
- Our measurement on PHerc1447 (`research-log.md`, 2026-12-07): stock readers show strokes on only a minority of HerculeX pieces near known text, while the organizers' mesh reproduces the published map; the cause is under pre-registered study.

## Public labelled ink data (pinned 2026-12-08)
Licences and provenance per dataset are in `research-log.md` (training-data audit). Summary: [`paranke/vesuvius-expanded9-training-data`](https://huggingface.co/datasets/paranke/vesuvius-expanded9-training-data), [`YoussefMoNader/ink-8um-v8-patchpack`](https://huggingface.co/datasets/YoussefMoNader/ink-8um-v8-patchpack), [`paranke/vesuvius-814-841-9b-studio-training-data`](https://huggingface.co/datasets/paranke/vesuvius-814-841-9b-studio-training-data) and [`YoussefMoNader/ink-8um-pherc1447-surfaces`](https://huggingface.co/datasets/YoussefMoNader/ink-8um-pherc1447-surfaces) are CC BY-NC 4.0; [`domenicor046/reader-v2-labels`](https://huggingface.co/datasets/domenicor046/reader-v2-labels) states MIT but derives from CC BY-NC data; `ink_9um` labels state no licence. Much of the corpus derives from one teacher model (`scrollprize/ink_canonical_2um`) whose training data are undocumented.

## Public ink models we use
- reader-v3 ([`domenicor046/reader-v3`](https://huggingface.co/domenicor046/reader-v3), MIT) and reader-v4: 2.5-D surface readers, 17 × 384 × 384 input. On held-out PHerc1447 text, stock reader-v3 beat reader-v4 at fixed FPR (pAUC to 5 % 0.241 vs 0.184).
- `stos` (villa, MIT; trained at 2.2-2.4 µm): raw-CT 3-D model; not a letter locator at 9.36 µm in our control (E009). No public raw-CT 3-D ink model trained at about 9 µm was found.
