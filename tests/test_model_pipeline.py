"""离线和在线建模口径，使用小样本即可复现边界情况。"""

import numpy as np
import pandas as pd
import pytest

from python import build_features, train_model


def test_cutoff_applies_before_every_aggregation(tmp_path, monkeypatch):
    monkeypatch.setattr(build_features, "CLEAN_DIR", tmp_path)
    monkeypatch.setattr(build_features, "CHUNK_SIZE", 2)
    monkeypatch.setattr(build_features, "USER_MAX", 2)
    monkeypatch.setattr(build_features, "SELLER_MAX", 1)
    pd.DataFrame([
        (1, 1, 2, 315), (1, 1, 0, 315),
        (1, 1, 0, 316), (2, 1, 2, 316),
    ], columns=["user_id", "seller_id", "action_type", "day_of_year"]).to_csv(
        tmp_path / "user_log_format1_clean.csv", index=False)
    log = build_features.scan_log(np.array([1_000_001]))
    assert log["p_clicks"].tolist() == [1]
    assert log["p_last_doy"].tolist() == [315]
    assert log["user_events"].tolist() == [0, 2, 0]
    assert log["user_active_days"].tolist() == [0, 1, 0]
    assert log["seller_buys"][1] == log["seller_buyers"][1] == 1


@pytest.mark.parametrize("scores", [[0, 0, 0, 0], [3, 2, 2, 1]])
def test_equal_budget_even_when_scores_tie(scores):
    labels = pd.Series([1, 0, 1, 0])
    values = np.array(scores)
    result = train_model.rate_threshold_metrics("test", labels, values, 0.5)
    assert result["预测正例数"] == 2
    assert result == train_model.rate_threshold_metrics("test", labels, values, 0.5)
    top = train_model.top_frac_report(labels, values, 0.5)
    business = train_model.build_business_value(labels, values, (0.5,)).iloc[0]
    assert result["精确率"] == top["精确率"] == business["精确率"]


def test_validation_never_shares_users():
    users = np.repeat(np.arange(30), 2)
    assert hasattr(train_model, "user_splits")
    holdout, folds = train_model.user_splits(users)
    assert len(folds) == 15
    for train, valid in [holdout, *folds]:
        assert len(train) + len(valid) == len(users)
        assert set(users[train]).isdisjoint(users[valid])
    for start in range(0, 15, 5):
        covered = np.concatenate([valid for _, valid in folds[start:start + 5]])
        np.testing.assert_array_equal(np.sort(covered), np.arange(len(users)))
