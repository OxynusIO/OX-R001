# Research log

## 2026-12-07
- Re-read the live prize rules, terms and data pages; verified all eligible volume IDs for the Grand Prize (13) and First Letters (17).
- Independent primary-source review of the field, the 2026 award ledger and prior art (summary in `landscape.md`).
- Environment inventory (`environment.md`). Downloaded VC3D release `VC3D-20d3626-2026-12-05-win64` (sha256 `44ad9e1f…ac92a2`, matches release digest).
- GrowPatch reproduction on PHerc0139 (public m7 surface prediction, the bounded box and seed documented in villa issue #2104): first attempts failed on Windows path length and the process hung after the error (KI-001); rerun with a short cache root in progress.
- GrowPatch reproduction (PHerc0139, issue #2104 recipe) with a short cache root: exit 0, 0.154 cm², stopped at generation 12 with `stop_reason: fringe_empty` inside the x/y/z box — the same early stop documented in #2104 (0.1537 cm², generation 12), so that behaviour is still present at `20d3626`.
- Ink baseline environment: `ink_9um` (seed42, step 75000) runs on a 6 GB laptop GPU in WSL2 (torch 2.10 + CUDA 12.8); a 2048×2048 crop of a 9.362 µm surface volume took ~16 s of inference at ~170 MiB peak allocated GPU memory.
- First unbounded GrowPatch trace on an eligible-scroll region (9.362 µm, m7 prediction): 4.52 cm² in 1,456 s (time limit). Plane-intersection overlays show one part following a single sheet and another part folding back across neighbouring sheets. Added `ox_r001.mesh_qc` (normal-flip fold mask, largest clean component, area); on this trace ~21% of vertices have flipped normals, concentrated in the folded part.
