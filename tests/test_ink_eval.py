import numpy as np
import pytest

from ox_r001.ink_eval import binary_scores, fixed_fpr_scores, merge_units, rate_at_threshold, recall_at, tile_table


def _synthetic(seed: int = 0, shape: tuple[int, int] = (200, 200)) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    ink = rng.random(shape) < 0.3
    pred = np.clip(rng.normal(90, 30, shape) + 70 * ink, 0, 255).astype(np.uint8)
    return pred, ink


def test_binary_scores_match_bruteforce_auc() -> None:
    rng = np.random.default_rng(0)
    pred, ink = _synthetic(0, (64, 64))
    region = rng.random(ink.shape) < 0.8
    s = binary_scores(pred, ink, region)
    p, n = pred[region & ink].astype(float), pred[region & ~ink].astype(float)
    auc = (p[:, None] > n[None, :]).mean() + 0.5 * (p[:, None] == n[None, :]).mean()
    assert s["auc"] == pytest.approx(auc, abs=1e-9)
    assert s["ap"] > ink[region].mean()
    assert binary_scores(np.where(ink, 255, 0).astype(np.uint8), ink, region)["auc"] == 1.0
    assert binary_scores(pred, np.zeros_like(ink), region)["auc"] is None
    with pytest.raises(TypeError):
        binary_scores(pred.astype(np.float32), ink, region)


def test_fixed_fpr_thresholds_and_pauc() -> None:
    pred, ink = _synthetic(1)
    region = np.ones_like(ink)
    res = fixed_fpr_scores(pred, ink, region, [0.01, 0.05])
    for pt in res["points"]:
        t = pt["threshold"]
        assert pt["fpr"] == pytest.approx((pred[~ink] >= t).mean()) and pt["fpr"] <= pt["target_fpr"]
        assert pt["tpr"] == pytest.approx((pred[ink] >= t).mean())
        assert (pred[~ink] >= t - 1).mean() > pt["target_fpr"]  # lowest admissible level
    assert res["points"][0]["threshold"] > res["points"][1]["threshold"]
    noise = np.random.default_rng(2).integers(0, 256, ink.shape).astype(np.uint8)
    assert fixed_fpr_scores(noise, ink, region, [0.05])["pauc_norm"] == pytest.approx(0.025, abs=0.01)
    assert fixed_fpr_scores(np.where(ink, 255, 0).astype(np.uint8), ink, region, [0.01])["points"][0]["tpr"] == 1.0
    with pytest.raises(ValueError):
        fixed_fpr_scores(pred, np.zeros_like(ink), region, [0.01])


def test_calibration_shift_does_not_change_fixed_fpr_recall() -> None:
    pred, ink = _synthetic(3)
    region = np.ones_like(ink)
    shifted = np.clip(pred.astype(int) + 40, 0, 255).astype(np.uint8)  # same ranking, higher scores
    a = fixed_fpr_scores(pred, ink, region, [0.02])["points"][0]
    b = fixed_fpr_scores(shifted, ink, region, [0.02])["points"][0]
    assert b["threshold"] > a["threshold"] and b["tpr"] == pytest.approx(a["tpr"], abs=0.02)
    assert rate_at_threshold(shifted, ~ink, 128) > rate_at_threshold(pred, ~ink, 128)


def test_tile_recall_blank_and_units() -> None:
    pred = np.full((4, 8), 10, np.uint8)
    ink = np.zeros((4, 8), bool)
    ink[:, :2] = True  # left tile is text
    pred[0, 0] = 200  # one hit (1/16 px) in the text tile
    trusted = np.ones_like(ink)
    tiles = tile_table(pred, ink, trusted, np.ones_like(ink), 4)
    assert [t["cls"] for t in tiles] == ["text", "blank"]
    r = recall_at(tiles, 172, 0.05)
    assert r["recall"] == 1.0 and r["blank_pos"] == 0.0 and r["px_tpr"] == 0.125 and r["px_fpr"] == 0.0
    assert recall_at(tiles, 172, 0.1)["recall"] == 0.0
    units = merge_units([{**t, "piece": 0} for t in tiles], "piece")
    assert len(units) == 1 and units[0]["cls"] == "text"
    assert tile_table(pred, ink, np.zeros_like(ink), np.ones_like(ink), 4) == []
