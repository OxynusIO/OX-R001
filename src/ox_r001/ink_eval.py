"""Threshold-aware scores for 8-bit ink-probability maps against binary labels.

All functions take a uint8 prediction map (0-255), a boolean ink label map and a boolean region of pixels whose
labels may be used ("trusted" pixels). Scores are computed from 256-bin histograms, so they are exact at 8-bit
resolution and cheap on large maps.

Why fixed false-positive rates: a fine-tune can raise whole-curve ROC-AUC while recalling less ink at the low
false-positive rates that matter for reading (and a fixed 0.5 threshold confounds calibration shift with ranking).
See ``docs/methods-evaluation.md``.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np


def _histograms(pred: np.ndarray, ink: np.ndarray, region: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    if pred.dtype != np.uint8:
        raise TypeError(f"pred must be uint8, got {pred.dtype}")
    p, y = pred[region], ink[region].astype(bool)
    pos = np.bincount(p[y], minlength=256).astype(np.float64)
    neg = np.bincount(p[~y], minlength=256).astype(np.float64)
    return pos, neg


def binary_scores(pred: np.ndarray, ink: np.ndarray, region: np.ndarray, threshold: int = 128) -> dict[str, Any]:
    """ROC-AUC (ties count half), average precision and balanced accuracy at `threshold` inside `region`.

    AUC, AP and balanced accuracy are ``None`` when the region holds only one class.
    """
    pos, neg = _histograms(pred, ink, region)
    n_pos, n_neg = pos.sum(), neg.sum()
    out: dict[str, Any] = {"n_ink": int(n_pos), "n_bg": int(n_neg)}
    if n_pos == 0 or n_neg == 0:
        out.update(auc=None, ap=None, balanced_accuracy=None)
    else:
        below = np.cumsum(neg) - neg
        out["auc"] = float(((below + 0.5 * neg) * pos).sum() / (n_pos * n_neg))
        tp = np.cumsum(pos[::-1])
        fp = np.cumsum(neg[::-1])
        keep = (tp + fp) > 0
        precision = tp[keep] / (tp[keep] + fp[keep])
        out["ap"] = float((precision * pos[::-1][keep]).sum() / n_pos)
        out["balanced_accuracy"] = float(0.5 * (pos[threshold:].sum() / n_pos + neg[:threshold].sum() / n_neg))
    out["frac_ge_threshold"] = float((pos[threshold:].sum() + neg[threshold:].sum()) / max(n_pos + n_neg, 1.0))
    return out


def fixed_fpr_scores(pred: np.ndarray, ink: np.ndarray, region: np.ndarray, fprs: Sequence[float],
                     pauc_max_fpr: float = 0.05) -> dict[str, Any]:
    """Recall (TPR) at fixed false-positive rates and normalised partial AUC up to `pauc_max_fpr`.

    For each target FPR the threshold is the lowest 8-bit level ``t`` with ``P(pred >= t | background) <= target``;
    the achieved FPR is reported because 8-bit levels cannot hit a target exactly. ``pauc_norm`` is the area under
    the ROC curve on ``[0, pauc_max_fpr]`` divided by ``pauc_max_fpr``, i.e. the mean recall over that range; a random
    scorer gives ``pauc_max_fpr / 2``. Raises ``ValueError`` if the region lacks ink or background pixels.
    """
    pos, neg = _histograms(pred, ink, region)
    if pos.sum() == 0 or neg.sum() == 0:
        raise ValueError("fixed-FPR scores need both ink and background pixels")
    tpr = np.append(np.cumsum(pos[::-1])[::-1] / pos.sum(), 0.0)  # index t: fraction with pred >= t
    fpr = np.append(np.cumsum(neg[::-1])[::-1] / neg.sum(), 0.0)
    points = []
    for target in fprs:
        t = int(np.argmax(fpr <= target))
        points.append({"target_fpr": float(target), "threshold": t, "fpr": float(fpr[t]), "tpr": float(tpr[t])})
    xs, ys = fpr[::-1], tpr[::-1]
    grid = np.linspace(0.0, pauc_max_fpr, 2001)
    curve = np.interp(grid, xs, ys)
    pauc = float(((curve[1:] + curve[:-1]) / 2 * np.diff(grid)).sum() / pauc_max_fpr)
    return {"points": points, "pauc_norm": pauc, "pauc_max_fpr": float(pauc_max_fpr)}


def rate_at_threshold(pred: np.ndarray, region: np.ndarray, threshold: int) -> float:
    """Fraction of `region` pixels with ``pred >= threshold`` (e.g. blank-papyrus positive rate)."""
    n = int(region.sum())
    return float((pred[region] >= threshold).sum() / n) if n else float("nan")


def tile_table(pred: np.ndarray, ink: np.ndarray, trusted: np.ndarray, valid: np.ndarray, tile: int,
               min_trusted: float = 0.5, text_ink: float = 0.05) -> list[dict[str, Any]]:
    """Square tiles with at least `min_trusted` usable pixels, classed for unit-level scoring.

    Usable = trusted and ``valid`` (a prediction exists). Class ``text`` if ink >= `text_ink` of usable pixels,
    ``blank`` if there is no ink pixel, otherwise ``mixed``. Each record keeps 256-bin histograms of all usable
    pixels and of ink pixels, so any threshold can be applied later without the map.
    """
    h, w = pred.shape
    out = []
    for y in range(0, h - tile + 1, tile):
        for x in range(0, w - tile + 1, tile):
            sl = (slice(y, y + tile), slice(x, x + tile))
            t = trusted[sl] & valid[sl]
            nt = int(t.sum())
            if nt < min_trusted * tile * tile:
                continue
            ni = int((ink[sl] & t).sum())
            cls = "text" if ni >= text_ink * nt else ("blank" if ni == 0 else "mixed")
            out.append({"y": y, "x": x, "cls": cls, "trusted": nt, "ink": ni,
                        "hist": np.bincount(pred[sl][t].ravel(), minlength=256),
                        "hist_ink": np.bincount(pred[sl][t & ink[sl]].ravel(), minlength=256)})
    return out


def frac_ge(hist: np.ndarray, threshold: int) -> float:
    """Fraction of histogram mass at or above `threshold`."""
    n = hist.sum()
    return float(hist[threshold:].sum() / n) if n else 0.0


def recall_at(units: list[dict[str, Any]], threshold: int, min_frac: float) -> dict[str, Any]:
    """Unit-level recall and blank-unit positive rate at a frozen pixel threshold.

    A unit "shows ink" if at least `min_frac` of its usable pixels are >= `threshold`. Recall is over ``text``
    units, ``blank_pos`` over ``blank`` units; pixel TPR/FPR are pooled over all units.
    """
    text = [u for u in units if u["cls"] == "text"]
    blank = [u for u in units if u["cls"] == "blank"]
    hit = [frac_ge(u["hist"], threshold) >= min_frac for u in text]
    fp = [frac_ge(u["hist"], threshold) >= min_frac for u in blank]
    hi = sum((u["hist_ink"] for u in units), np.zeros(256, np.int64))
    hn = sum((u["hist"] - u["hist_ink"] for u in units), np.zeros(256, np.int64))
    return {"n_text": len(text), "n_blank": len(blank),
            "recall": float(np.mean(hit)) if hit else None,
            "blank_pos": float(np.mean(fp)) if fp else None,
            "px_tpr": frac_ge(hi, threshold), "px_fpr": frac_ge(hn, threshold)}


def merge_units(tiles: list[dict[str, Any]], key: str, text_ink: float = 0.05) -> list[dict[str, Any]]:
    """Pool tile records sharing ``tile[key]`` (e.g. a surface-piece id) into units, re-applying the class rule."""
    groups: dict[Any, list[dict[str, Any]]] = {}
    for t in tiles:
        groups.setdefault(t[key], []).append(t)
    out = []
    for k, g in groups.items():
        nt = sum(t["trusted"] for t in g)
        ni = sum(t["ink"] for t in g)
        cls = "text" if ni >= text_ink * nt else ("blank" if ni == 0 else "mixed")
        out.append({key: k, "cls": cls, "trusted": nt, "ink": ni, "hist": sum(t["hist"] for t in g),
                    "hist_ink": sum(t["hist_ink"] for t in g)})
    return out
