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
