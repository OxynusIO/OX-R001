# Tested environments

## E1 — Windows laptop (2026-12-07)
| Item | Value |
|---|---|
| OS | Windows 11 Home 10.0.26200; WSL2 Ubuntu 26.04.1 (kernel 6.18) |
| CPU / RAM | Intel i5-13450HX 10C/16T; 31.7 GiB host, ~15.5 GiB visible to WSL2 by default |
| GPU | NVIDIA RTX 4050 Laptop, 6 GiB, driver 581.86 (CUDA 13.0 runtime reported) |
| Tools | Python 3.12 (Windows), 3.14 (WSL), uv, Docker 29.9 with NVIDIA container runtime |
| VC3D | `VC3D-20d3626-2026-12-05-win64.zip` (portable, includes `vc_grow_seg_from_seed`, `vc_render_tifxyz`, …) |

Notes: VC3D ships native Windows builds; keep the streaming cache root short (see `known-issues.md`, KI-001). The official Docker image tag `edge` was reported stale upstream (villa issue #1588).

### E1 additions (2026-12-08)
| Item | Value |
|---|---|
| Ink readers (WSL2) | Python 3.11.14 venv; torch 2.10.0+cu128, accelerate 1.13.0, zarr 2.18.7, numpy 2.2.0; upstream villa ink code (`koine_machines`) at `merge-ink-pipelines@47a9c37f`, unmodified |
| Reader throughput | reader-v3 fine-tune, batch 4, 17×384×384, fp16: 1.6–2.0 it/s, peak 5.87 GB (fits 6 GB); inference 34–70 s per 8.64 µm segment map at 1.4–1.6 GB |
| Native Windows build of VC3D tools | MSYS2 UCRT64 (as upstream Windows CI), `cmake --preset ci-windows-mingw`; gcc 16.2.0, cmake 4.5.1, ninja 1.13.2, Qt 6.12.1, OpenCV 5.1.0, Ceres 2.2.0, Boost 1.92.0; `vc_render_tifxyz` + `vc_grow_seg_from_seed` build in ~14 min |

Note: on WSL2, keep training data on the Linux filesystem; upstream patch indexing on `/mnt/c` did not finish in 4.5 min, versus 10–14 s on ext4.
