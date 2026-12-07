# Research log

## 2026-12-07
- Re-read the live prize rules, terms and data pages; verified all eligible volume IDs for the Grand Prize (13) and First Letters (17).
- Independent primary-source review of the field, the 2026 award ledger and prior art (summary in `landscape.md`).
- Environment inventory (`environment.md`). Downloaded VC3D release `VC3D-20d3626-2026-12-05-win64` (sha256 `44ad9e1f…ac92a2`, matches release digest).
- GrowPatch reproduction on PHerc0139 (public m7 surface prediction, the bounded box and seed documented in villa issue #2104): first attempts failed on Windows path length and the process hung after the error (KI-001); rerun with a short cache root in progress.
- GrowPatch reproduction (PHerc0139, issue #2104 recipe) with a short cache root: exit 0, 0.154 cm², stopped at generation 12 with `stop_reason: fringe_empty` inside the x/y/z box — the same early stop documented in #2104 (0.1537 cm², generation 12), so that behaviour is still present at `20d3626`.
- Ink baseline environment: `ink_9um` (seed42, step 75000) runs on a 6 GB laptop GPU in WSL2 (torch 2.10 + CUDA 12.8); a 2048×2048 crop of a 9.362 µm surface volume took ~16 s of inference at ~170 MiB peak allocated GPU memory.
- First unbounded GrowPatch trace on an eligible-scroll region (9.362 µm, m7 prediction): 4.52 cm² in 1,456 s (time limit). Plane-intersection overlays show one part following a single sheet and another part folding back across neighbouring sheets. Added `ox_r001.mesh_qc` (normal-flip fold mask, largest clean component, area); on this trace ~21% of vertices have flipped normals, concentrated in the folded part.
- Fold mask vs multi-seed agreement on the same trace (3 GrowPatch runs, RNG seeds 1–3, identical seed point and params; replicate areas 6.51 and 7.24 cm² at the same time limit). Agreement = replicate passes within 3 voxels of a vertex. Only 26% of vertices are reproduced by both replicates. Fold rate by agreement level: 1.3% (both agree), 6.8% (one), 37% (none). The geometric fold signal and run-to-run agreement are independent label-free measures and agree strongly. Largest connected region that is unfolded and confirmed by ≥1 replicate: 1.66 cm² of 4.62 cm².
- Fixed `mesh_qc`: invalid (-1) vertices are now excluded from finite differences (they inflated area and produced spurious normals at borders); area uses |du × dv|. Area on the trace: 4.62 cm² vs 4.52 cm² reported by VC3D.
- Model-free texture statistics (`ox_r001.texture`: bright top-hat outlier fraction, band-pass energy, face-vs-offset contrast per 64 px tile) tested as a positive control against ink labels on the three documented ink_9um validation regions (21-slice inputs; 31–82 tiles each, tile = ink if >25% labelled). Tile ROC-AUC ranged 0.26–0.69 with no feature consistently above 0.6 across regions or face layers. **Negative result:** these statistics do not rank ink tiles reliably at 9 µm, so they are not used to rank candidate regions on other scrolls.
- Multi-seed RNG consensus is not sufficient evidence of single-sheet tracing. On one eligible-scroll trace, a 5.5 cm² region (unfolded, reproduced by ≥1 of 2 RNG replicates from the same seed) was checked against an independent trace seeded at a different point inside it: within the overlap only 25% of vertices were within 3 voxels; 51% were more than 8 voxels away (about one sheet spacing). RNG replicates share the surface prediction and its errors; cross-seed agreement is the stricter test and should be used before treating a region as one sheet.
- Sheet disagreements between two GrowPatch traces seeded at different points in the same region are almost all parallel jumps, not hairpin folds: vertices more than 8 voxels from the other trace have a 0.4% normal-flip rate (0.0% for vertices within 8 voxels). A normal-orientation constraint during growth would therefore not prevent the dominant error type there; it only addresses hairpins. Sampling a Lasagna phase (`cos`) prediction along the mesh did not separate the jumps either (one connected high-phase component covering 70–94% of the mesh).
- Cross-seed consensus on one eligible-scroll region: four GrowPatch traces seeded at different vertices (1.7–2.2k voxels apart) of a 9.9 cm² trace. Only 14.7% of the original trace's vertices have any independent trace within 3 voxels, none have two; 0.94 cm² of unfolded area is confirmed by at least one independent trace. Unattended GrowPatch on the m7 surface prediction was not reproducible across seed points in this dense region, so RNG-replicate agreement (up to 39% there) should not be read as sheet correctness.
- Growth distance matters more than loss weights. Paired short traces (600 s, ~1.6 cm² each) from seeds 400 voxels apart agree on the same sheet for ~81% of their overlap with default weights, versus 15–30% for long traces (25–40 min) from seeds ~2k voxels apart. Raising `normal_weight` to 30 (0.59) or `snap_weight` to 1.0 (0.65) lowered agreement; `straight_weight` 1.0 gave 0.85 (single pair, not significant). Added `ox_r001.mosaic`: pairwise agreement graph over many short traces, largest consistent component, conflicts list, and de-duplicated union area.
- 4×4 mosaic of short GrowPatch traces (500-voxel lattice, 600 s each) on the same region: trace-pair same-sheet agreement was mostly 0.3–0.6, so the earlier 0.81 pair was favourable. Keeping only vertices confirmed by independent traces gives 3.67 cm² (≥1 other trace), 1.94 cm² (≥2), 1.08 cm² (≥3) — up from 0.94 cm² with long traces, still not a verified sheet. Also found: a tifxyz vertex with x ≈ 4.6e6 in a VC3D-produced mesh (not marked invalid); `mesh_qc` users should bound-check coordinates.
- Densifying the short-trace mosaic (23 traces) raised the area confirmed by ≥1 independent trace to 5.14 cm², but a local-thickness check (spread along the local normal within 25 voxels: median 8.3 vx, 43% > 10 vx) shows the union stacks patches on neighbouring sheets. Pairwise agreement is a local property; a usable surface needs a globally consistent selection (one sheet per location). Recorded as a negative result for naive mosaicking.
- Tried a global sheet-index labelling over the 23-trace mosaic (tiles as nodes; intra-trace adjacency = same sheet; inter-trace overlap = 0/±1 sheet from signed normal offset). 28% of 4,727 edges were inconsistent and the resulting label sets were still stacked (median local thickness 9.8–13.4 vx). In this dense region the automatically grown traces jump sheets internally as well, so consistency cannot be recovered by stitching alone.

## 2026-12-07 — Upstream patch-consensus pipeline vs single-seed GrowPatch (dense PHerc1545 region)
- **Method:** expansion-mode patch field (274 short GrowPatch patches, 30 generations each, `tgt_overlap_count` 8), then `vc_grow_seg_from_segments` with `consensus_default_th` 10, started from three different patches.
- **Results:**
  - Cross-start agreement within 3 vx: 0.84, 0.88, 0.92. Single-seed GrowPatch cross-seed in the same region: 0.25–0.31.
  - The region where all three traces agree is one connected component of 1.06–1.21 cm². It has no folds and no self-overlap.
  - Vertices within 1 vx of the surface prediction: 0.80 (consensus) vs 0.64 (single trace).
- **Caveats:** the three traces share one patch field. Cross-sections are still to be checked. Geometry only; nothing about ink.
- **Mechanism study (preliminary, 2 trace pairs, sparse region):**
  - Single-seed traces often lie off the predicted sheet.
  - Jump onsets are 1.16–1.50× enriched near vertices with no predicted sheet within ±12 vx along the normal.
  - This fits GrowPatch's snap term, which captures only within 4 vx (`snap_trig_th_`) and has no gradient otherwise, together with a position-blind normal term: an interaction of prediction gaps and the growth objective.
  - Not yet attributed; needs ≥30 onsets and loss-channel dumps.
- **Process:** an independent review of the diagnostics found one defect that changed numbers (unsampled vertices counted as "no sheet": enrichment 1.2–1.4× → 1.16–1.50×), one provenance defect, and one latent wraparound defect. All were fixed with regression tests.

## 2026-12-07 — Positive controls for the render → reader pipeline (PHerc1447)
- **Question:** does our pipeline (sparse CT fetch → `vc_render_tifxyz` → upstream reader inference) reproduce known ink, and in which layer order?
- **Data:** PHerc1447 8.64 µm scan; organizers' published segment w058 (public bucket) and its published reader-v4 map; public HerculeX whole-scroll sheet of the same scroll (HF `broekzak/herculex_sheets` @ `65a0167`, CC BY-NC 4.0).
- **Results:**
  - Organizers' mesh + our render + stock reader-v4 reproduces the organizers' published map: Pearson r = 0.87 in forward layer order, −0.15 in reverse order. reader-v4 shows the known letters only in the forward order.
  - On HerculeX pieces near known text, thin connected strokes appear on only a **minority** of pieces; most show blobs (visual review, not yet quantified; quantification is the pre-registered experiment below).
- **Conclusion:** the pipeline is correct on an organizer surface. "Consistent in both layer orders" is not a valid acceptance criterion; the order must be fixed from geometry or training data. The HerculeX + stock-reader combination has limited sensitivity on this scroll, cause unknown.

## 2026-12-07 — E009: segmentation-free 3D ink locator, positive control on PHerc0211 (negative)
- **Question:** can a raw-CT 3D ink model locate text without a segmentation, so that only promising spots need unwrapping?
- **Data:** PHerc0211, scan `20250821151803` (9.362 µm, 113 keV, public); the published First Letters segment `20261028201525-crop1711-lines123-v9` and its published reader-v4 map as reference (a model output, not ground truth). Four adjacent patches of one text row; each CT box = patch bounding box + 48 voxels, so neighbouring wraps are inside. CT fetched: 406 chunks, 0.85 GB.
- **Model:** `stos` (villa @ `e2dd154`, checkpoint `stos-25.57m-linear-fs4.pt`, MIT; trained on 2.2–2.4 µm scans) on every window of a regular grid over each box; native input and ×2 / ×4 trilinear upsampling. The mesh was used only to place boxes and to score. Registration check passed (re-rendered CT vs published surface volume, Pearson 0.90–0.94).
- **Metrics (fixed before results):** 2-D score = max of the 3-D probability within ±3 voxels of the sheet; Pearson r vs reader-v4; AUC of reader ≥ p97 ("ink") vs ≤ p60 ("background"); null = same score map against reader-v4 crops shifted 200–400 px (8 shifts); share of box positives (p > 0.5) on the scored sheet.
- **Results:**

  | input | r vs reader-v4 | null r (max abs of 8 shifts) | AUC |
  |---|---|---|---|
  | native 9.36 µm | 0.090 | 0.129 | 0.559 |
  | ×2 upsampled | **0.387** | 0.113 | 0.786 |

  Per patch, ×2 beats its own null in two of four patches (r 0.51 and 0.58 vs nulls 0.19 and 0.25), not in the other two (0.17 vs 0.12; 0.26 vs 0.34). Only 3–5 % of box voxels above 0.5 lie on the scored sheet (0.8 % in one patch); the positive rate elsewhere in the papyrus is 2.4–3.5 %. Under the scored sheet's ink pixels the response also rises on wraps about 15 voxels inward and 25 outward, so part of it follows structure that spans wraps. Visually: letter-sized or larger blobs where reader-v4 has ink, no strokes, no letter shapes, no lines. ×4: more blobs with axis-aligned tiling edges; fires on 17 % of background pixels (one patch).
- **Limitations:** one text row; reference is a model; off-sheet positives are unlabelled (neighbouring wraps may carry ink). An off-label Hecate 9.6 µm run (it expects a surface-conditioned render) was benchmarked only, not run. No public raw-CT 3D ink model trained at about 9 µm was found.
- **Conclusion: NO-GO as a letter or stroke locator.** There is a weak, real region-level response at ×2 (first positive stos result at 9.36 µm for us), but false hits are not limited and the response is unstable across patches.

## 2026-12-08 — Fine-tuning reader-v3 on PHerc1447 labels (closed: not helpful)
- **Question:** does a short fine-tune of stock reader-v3 on human labels of one PHerc1447 winding give a more sensitive reader for unseen PHerc1447 text?
- **Data:** HF `YoussefMoNader/ink-8um-pherc1447-surfaces` @ `7e4d918712a8d8642a6fdeee45b80217c1e98317` (CC BY-NC 4.0; 24-layer native 8.64 µm renders, tifxyz, refined team ink labels and certainty masks for w058 and w060; 62 files, all SHA-256 equal to the dataset's `SHA256SUMS`). reader-v3 and reader-v4 were not trained on PHerc1447 (checked against the dataset lists embedded in the checkpoints). Base checkpoint `domenicor046/reader-v3` @ `aee1d64b` (MIT).
- **Split (fixed in a manifest before any model was run):** training = w058 except a validation band (last 30 % of the label extent, separated by a 384 px guard gap); **held-out** = a contiguous block of w060 (1.85 M trusted px, 0.49 M ink px) protected by removing w058 supervision and CT within 2 mm in 3-D; remaining w060 labels lie within 2 mm of training and are reported as "near-training" only. Methods: `docs/methods-evaluation.md`.
- **Training:** upstream `koine_machines.training.train` (villa `merge-ink-pipelines` @ `47a9c37f`), run unmodified through a wrapper that derives the config from the checkpoint's embedded config: 17 × 384 × 384 input, reader-v3 loss (BCE + 0.25 Dice, label smoothing 0.5), SGD 3e-3 Nesterov, cosine schedule, fp16, batch 4, seed 42, 325 training / 110 validation patches. Early stopping on validation balanced accuracy, patience 3. Variant: AdamW 1e-4 with frozen encoder for 300 steps, then 3e-5 all layers for 700 steps, selected by validation-band pAUC to 5 %. Decoy: identical recipe on labels rolled by 3.5 × 3.0 mm.
- **Environment:** WSL2 Ubuntu, Python 3.11.14, torch 2.10.0+cu128, accelerate 1.13.0, zarr 2.18.7, numpy 2.2.0; RTX 4050 Laptop 6 GB. 1.6–2.0 it/s at batch 4, peak 5.87 GB; 1,000 steps in 9.4 min. Inference 59–70 s per held-out map, 1.4–1.6 GB.
- **Layer order** decided on the w058 training zone only: reader-v3 AUC 0.493 as stored, 0.841 reversed → reversed.
- **Results, held-out block (upstream inference, 384 px tiles, 50 % overlap, Hann):**

  | model | pAUC to 5 % | TPR @ FPR 0.6 % | @ 1 % | @ 2 % | @ 5 % | ROC-AUC | blank-papyrus px ≥ 0.5 |
  |---|---|---|---|---|---|---|---|
  | **stock reader-v3** | **0.241** | **0.147** | **0.185** | **0.240** | **0.321** | 0.735 | 0.6 % |
  | stock reader-v4 | 0.184 | 0.089 | 0.115 | 0.174 | 0.278 | 0.721 | 2.4 % |
  | fine-tune, SGD 3e-3, best step 100 | 0.208 | 0.089 | 0.134 | 0.200 | 0.314 | **0.779** | 7.5 % |
  | fine-tune, step 1000 (no early stop) | 0.153 | 0.088 | 0.107 | 0.144 | 0.218 | 0.666 | 3.5 % |
  | two-stage low-LR variant | 0.185 | 0.106 | 0.134 | 0.176 | 0.272 | 0.741 | 3.4 % |
  | decoy (shifted labels, step 600) | 0.034 | 0.011 | 0.016 | 0.029 | 0.060 | 0.555 | 10.3 % |

  Achieved FPRs 0.55–0.58 %, 0.94–1.00 %, 1.9–2.0 %, 4.9–5.0 %; chance pAUC = 0.025. Every model scores at or below chance against shifted labels (AUC 0.41–0.49). On a label-chosen blank strip, positives at the 0.6–2 % thresholds are 0 for every model except reader-v4 (0.7 % at 2 %).
- **Lessons:**
  1. **Calibration shift vs ranking.** The 12-fold rise of blank-papyrus positives at a 0.5 threshold is mostly calibration (matched thresholds 187–195 vs 172 for stock). Matching thresholds by FPR does not reverse the comparison: stock reader-v3 recalls more ink at every FPR ≤ 5 %. The fine-tune's higher ROC-AUC comes from the high-FPR part of the curve.
  2. **Memorisation.** Training-zone AUC 0.958 after 100 steps and 0.999 after 1,000, while validation loss rises from step 100 and held-out pAUC falls to 0.153.
  3. **Validation band vs held-out winding diverge.** The low-LR variant beats stock on the validation band (pAUC 0.357 vs 0.333), which lies on the training winding, but loses on the physically separate winding (0.185 vs 0.241): adaptation to w058, not transfer. Selection on a same-winding band is not evidence.
  4. The decoy collapses (held-out pAUC 0.034), so what the true-label runs learn is tied to label positions; the pipeline and its controls behave as intended.
- **Stop rule (set before the variant ran):** the variant had to beat stock reader-v3 on both pAUC to 5 % and TPR at 0.6 % FPR on the held-out block. It did neither. **Single-scroll fine-tuning on these labels is closed.**
- **Not shown:** whether fine-tuning on hand labels from the *target* scroll helps (the PHerc. 846A winners trained on hand labels from their scroll); whether multi-scroll data helps (see the audit below). Stock reader-v3 outperformed reader-v4 on this unseen 8.64 µm text (pAUC 0.241 vs 0.184), so reader-v3 is kept in every screen.
- **Use restriction:** weights derived from CC BY-NC labels are research-only until their use in a submission is confirmed. No checkpoint is published.

## 2026-12-08 — Audit of public multi-scroll ink training data (metadata only)
- **Question:** which public labelled corpora would add information to reader-v3, under which licences, with what provenance, and what can serve as a clean held-out set?
- **Method:** Hugging Face REST API (dataset info, recursive tree at pinned revisions, commit lists), READMEs, small manifests and `.npy` headers (~7 MB fetched; no CT or label rasters). reader-v3's training list was read from the config embedded in its checkpoint (step 19,999).
- **Datasets (pinned):**

  | id | revision | licence (card) | size | notes |
  |---|---|---|---|---|
  | D1 HF `paranke/vesuvius-expanded9-training-data` | `fabf8402` | CC BY-NC 4.0 | 30.8 GB, 1,114 files | 113 surfaces, 16-plane Blosc tiles; label provenance mixed: official labels, teacher predictions masked by human approval, IR-photo fragment labels, and 34 label files of **undocumented origin** |
  | D2 HF `YoussefMoNader/ink-8um-v8-patchpack` | `d67b1c15` | CC BY-NC 4.0 | 56.5 GB, 18 files | 508,006 = overlapping 64 px windows (32 px stride), not independent samples; scroll-label origin and per-segment voxel size undocumented |
  | D3 HF bucket `scrollprize/datasets`, `ink_9um/` | buckets have no commits; listing digest recorded 2026-12-08 | not stated (site default CC BY-NC 4.0; model MIT) | 33 MB labels | 29 segments; exactly the layout reader-v3 was trained on |
  | D4 HF `paranke/vesuvius-814-841-9b-studio-training-data` | `a63c3796` | CC BY-NC 4.0 | 68.1 GB, 1,870 files | 512 × 512 × 16 tiles; human-edited sparse labels over teacher maps; teachers and checkpoints hashed, human/teacher pixel split not recoverable |
  | D5 HF `domenicor046/reader-v2-labels` | `112fe71e` | MIT on the card | 1.1 GB | pure pseudo-labels (thresholded organizer ink maps of CC BY-NC scans), so treated as at most CC BY-NC |

- **Overlap with reader-v3:** all 70 D5 segments and all 29 D3 segments are in reader-v3's training set. This includes the three `ink_9um` validation regions we used on 2026-12-07 (**correction:** those regions are held out for `ink_9um`, not for reader-v3). New to reader-v3: PHerc0841 (D1 + D4), Paris 1 fragments (IR-photo labels), MAN5, PHerc0051 fragment, and our PHerc1447 labels.
- **Provenance gaps:** much of D1, D4 and D5 derives from one teacher, `scrollprize/ink_canonical_2um`, whose training data are not documented; teacher leakage from reserved regions of eligible volumes therefore cannot be excluded from metadata alone. D1 ships an inference-only region of a Grand-Prize volume under `submission/`; any loader must exclude it. Per the stop-on-incomplete-provenance rule, D1's undocumented label files and D2 are excluded until clarified.
- **Held-out options:** PHerc0841 (never in reader-v3; teacher-guided labels, so a model distilled from the same teacher is advantaged), Paris 1 Frag3/Frag4 (closest to independent truth, but exposed fragments), PHerc1447 w060 (now development data).
- **Format and CT cost:** D1 and D4 ship 16-plane renders; reader-v3 takes 17 planes. Either pad 16 → 17 (accuracy cost not measured) or re-render from source CT: D1's official rows alone need 67,351 level-0 chunks = 141.2 GB (upper bound, per-row sum), plus about 38 GB (estimate) for D1's PHerc0814/0009B rows; that is roughly 14–18× the 10.25 GB label download. D4's PHerc0009B rows need ≤ 64.0 GB (whole native volume).
- **Compute (estimate, scaled from measured local fine-tune speed):** a 20k-step batch-4 reader-v3 adaptation ≈ 2.8–3.5 h on the RTX 4050; a from-scratch model at reader-v3's budget ≈ 7–9 h. The 223 M-parameter architecture behind D4 does not fit 6 GB.
- **Open licence questions for the organizers:** use and release of weights trained on third-party CC BY-NC labels in a submission; the licence of `ink_9um` labels; the training data of `ink_canonical_2um`; whether the "highest z-third" reservation is a level-0 voxel-index cut.
- **Conclusion:** multi-scroll training is feasible but data-preparation-bound and licence-uncleared. It is deferred until the surface-vs-reader diagnosis shows the reader is the limiting factor (see `decisions.md`).

## 2026-12-08 — KI-003 root cause confirmed
The Windows no-exit defect of `vc_render_tifxyz` (and KI-001's no-exit after an error) was reproduced on releases `20d3626` and `e2dd154` and on a local MSYS2 UCRT64 build, and the root cause was confirmed with a debugger. A small fix with a regression test has been prepared and tested locally; it will be proposed upstream. Details in `known-issues.md`.

## 2026-12-08 — Planned: surface placement vs reader sensitivity (pre-registered, results pending)
Four versions of the same labelled PHerc1447 text (A organizer mesh; B the same mesh cut into the HerculeX piece footprints; C HerculeX pieces as published; D C re-snapped to the local intensity maximum), two stock readers, frozen fixed-FPR thresholds, common labelled pixels, compaction split and blinded panels. Question, scoring and decision table: `docs/preregistration/2026-12-08-surface-vs-reader.md`. A first co-registration check found that the pieces of an earlier control box lie on other windings (nearest node 67 voxels from a labelled winding), so a new geometry-matched set is used.

## 2026-12-08 — Surface placement vs reader sensitivity (PHerc1447): outcome
Pre-registered experiment completed; full table and deviations in `preregistration/2026-12-08-surface-vs-reader.md` §7. Cutting a correct surface into piece footprints cost nothing and tile alignment did not matter; using the published piece placement lost about a third of recovered ink pixels (pieces a median 5.5 voxels off the reference surface); snapping to the brightest layer made it worse. Conclusion: surface placement limits recovery in this sample; effort goes to surface tracing, not piece rendering or a new reader. Small sample (12 text tiles); reported with that limit.
