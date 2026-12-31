"""Synthetic tests only. Never invoke the final evaluation in CI."""

import numpy as np
import pytest

from ml.surrogate.holdout import changes, interval, noise, reserve


def test_second_start_blocked_even_after_interruption(tmp_path):
    folder = tmp_path / "run"
    reserve(folder, {"example": "fixed"})
    with pytest.raises(FileExistsError):
        reserve(folder, {"example": "replaced"})
    assert "fixed" in (folder / "started.json").read_text()


def test_whole_point_interval_preserves_opposing_gains():
    assert interval([(300,), (300,), (400,), (400,)], [7, -7, 12, -12]) == [0, 0]
    assert interval([(300,), (400,)], [-2, 3]) == [-2, 3]


def test_match_numeric_features_and_seed():
    keys = [(500, 35, 0.1, 0), (500, 35, 0.1, 1), (500, 35, 0.1, 1), (500, 35, 0.2, 0)]
    result = changes(keys, [1, 2, 1, 2], [4, 1, 7, 5], [3, 3, 8, 5])
    assert result["matched_pairs"] == 1
    assert result["unmatched_rows"] == 2
    assert result["simulated_mean"] == 3
    assert result["predicted_mean"] == 5
    assert result["metrics"]["MAE"] == 2
    assert result["metrics"]["R2"] is None


def test_noise_uses_same_rows_and_sample_variances():
    y = np.array([1, 3, 5, 5, 5, 600])
    report = noise([(1,)] * 2 + [(2,)] * 3 + [(3,)], y, np.array([2, 4, 6, 6, 6, -100]))
    assert report["excluded_groups"] == report["excluded_rows"] == 1
    assert report["seed_noise"] == pytest.approx(np.sqrt(4 / 5))
    assert report["matched_rmse"] == 1
    assert report["rmse_over_noise"] == pytest.approx(np.sqrt(5 / 4))


def test_undefined_ratios_omitted():
    y = np.array([1, 1])
    assert "rmse_over_noise" not in noise([(1,), (1,)], y, y)
    assert "matched_rmse" not in noise([(1,), (2,)], y, y)


def test_published_results_are_served_and_valid():
    from backend.app.services.artifacts import ArtifactStore
    from ml.surrogate.holdout import OUT, SPLITS, TARGETS

    results = ArtifactStore(OUT, OUT).evaluations()
    expected = {(s, target) for splits in SPLITS.values() for s in splits for target in TARGETS}
    assert expected == {
        (r["split"], r["metrics"][0]["target"])
        for r in results
        if r["experiment"] == "RQ1" and r["split"] in {s for s, _ in expected}
    }
