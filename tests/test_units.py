"""
Phase 13：不需要数据库的单元测试

这一组测试**不连 MySQL**，CI 里可以直接跑（`pytest -m "not integration"`）。
它们保护的是最容易静默出错、而且一错就全错的地方：

    1. clean() 的类型转换——pymysql 返回 Decimal，转错会让 JSON 里出现字符串数字
    2. 预测特征与训练产物的顺序、时间窗口和取值一致
    3. 静态前端的路由行为——SPA 兜底不能吞掉 /api
"""

import datetime
import json
import sqlite3
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

import api.main as main
from api.main import app

client = TestClient(app)


# ---------------------------------------------------------------------
# clean()：MySQL 驱动类型 → JSON 友好类型
# ---------------------------------------------------------------------
def test_clean_decimal_integer_becomes_int():
    """SUM()/COUNT() 返回 Decimal('1223354')，必须是 int 而不是 "1223354"。"""
    value = main.clean(Decimal("1223354"))
    assert value == 1223354
    assert isinstance(value, int)


def test_clean_decimal_fraction_becomes_float():
    value = main.clean(Decimal("6.40"))
    assert value == pytest.approx(6.40)
    assert isinstance(value, float)


def test_clean_passthrough_types():
    assert main.clean(None) is None
    assert main.clean(True) is True
    assert main.clean(3) == 3
    assert main.clean("x") == "x"


def test_clean_datetime_is_isoformat():
    assert main.clean(datetime.date(2026, 11, 11)) == "2026-11-11"
    assert main.clean(datetime.datetime(2026, 11, 11, 8, 30)) == "2026-11-11T08:30:00"


# ---------------------------------------------------------------------
# 特征列表：顺序与内容
# ---------------------------------------------------------------------
def test_feature_count_is_17():
    assert len(main.FEATURES) == 17
    assert main.FEATURE_SOURCE != ""


def test_feature_order_matches_model_and_metadata():
    meta = json.loads(main.MODEL_PATH.with_name("repurchase_model_meta.json").read_text("utf-8"))
    assert main.FEATURES == list(main.MODEL.feature_names_in_) == meta["features"]
    assert "features_train.csv" not in main.FEATURE_SOURCE


def test_model_info_reports_metadata_without_mysql():
    meta = json.loads(main.MODEL_PATH.with_name("repurchase_model_meta.json").read_text("utf-8"))
    data = client.get("/api/model/info").json()
    assert data["metrics"] == {
        "roc_auc_holdout": meta["holdout_metrics_at_0_5"]["ROC_AUC"],
        "pr_auc_holdout": meta["holdout_metrics_at_0_5"]["PR_AUC"],
        "cv_roc_auc_mean": meta["cv_roc_auc_mean"],
        "cv_roc_auc_std": meta["cv_roc_auc_std"],
    }
    assert data["feature_window_mmdd"] == [511, 1111]
    assert data["validation_unit"] == "user_id"
    assert data["n_holdout_rows"] == meta["n_holdout_rows"]
    assert data["n_holdout_users"] == meta["n_holdout_users"]


def test_predict_rejects_mismatched_metadata_before_querying(monkeypatch):
    monkeypatch.setattr(main, "MODEL_META", {"features": main.FEATURES[::-1]}, raising=False)
    assert client.get("/api/model/info").status_code == 503
    resp = client.post("/api/predict", json={"user_id": 1, "merchant_id": 1})
    assert resp.status_code == 503


@pytest.mark.parametrize("field,bad_value", [
    ("holdout_metrics_at_0_5", ["ROC_AUC"]),
    ("holdout_budgets", None),
    ("cv_roc_auc_mean", "0.5"),
])
def test_invalid_model_dashboard_data_returns_503(monkeypatch, field, bad_value):
    monkeypatch.setitem(main.MODEL_META, field, bad_value)
    resp = client.get("/api/model/info")
    assert resp.status_code == 503
    assert "元数据" in resp.json()["detail"]


def test_predict_window_and_sample_scope(monkeypatch):
    """在内存库执行预测 SQL，检查两端边界、分层聚合与相对占比的精度。"""
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE fact_user_log (user_id, seller_id, action_type, date_key, day_of_year);
        INSERT INTO fact_user_log VALUES
            (1, 1, 2, 510, 130), (1, 1, 0, 511, 131), (1, 2, 2, 512, 132),
            (1, 2, 2, 1109, 313), (1, 1, 2, 1111, 315), (1, 1, 0, 1112, 316),
            (2, 1, 2, 1111, 315), (2, 1, 2, 1111, 315), (3, 1, 2, 1112, 316);
        CREATE TABLE dim_user (user_id, age_range, gender, age_range_missing, gender_missing);
        INSERT INTO dim_user VALUES (1, 4, NULL, 0, 1);
    """)

    def query_one(sql, params):
        return db.execute(sql.replace("%s", "?"), params).fetchone()

    monkeypatch.setattr(main, "query_one", query_one)
    try:
        result = main.predict(main.PredictRequest(user_id=1, merchant_id=1))
        earlier = main.predict(main.PredictRequest(user_id=1, merchant_id=2))
        cold = main.predict(main.PredictRequest(user_id=1, merchant_id=3))
    finally:
        db.close()

    assert result["features"] == {
        "p_clicks": 1, "p_buys": 1, "p_carts": 0, "p_favs": 0, "p_has_cart": 0, "p_has_fav": 0,
        "user_events": 4, "user_buys": 3, "user_active_days": 4,
        "seller_buys": 3, "seller_buyers": 2,
        "p_buys_share_of_user": 0.333333, "p_buys_share_of_seller": 0.33333333,
        "age_range": 4, "gender": -1, "age_range_missing": 0, "gender_missing": 1,
    }
    assert result["in_scope"] and not result["cold_start"]
    assert not earlier["in_scope"] and not earlier["cold_start"]
    assert not cold["in_scope"] and cold["cold_start"]


def test_degenerate_features_are_excluded():
    """三个零方差特征 + 一个完全共线特征必须不在特征列表里。"""
    for dropped in ("p_has_buy", "p_last_buy_recency", "p_last_recency", "p_events"):
        assert dropped not in main.FEATURES
    for identifier in ("user_id", "merchant_id", "label"):
        assert identifier not in main.FEATURES


# ---------------------------------------------------------------------
# 静态前端路由（不查数据库）
# ---------------------------------------------------------------------
def test_frontend_index_served():
    resp = client.get("/")
    assert resp.status_code == 200
    assert '<div id="app">' in resp.text


def test_unknown_api_path_returns_404():
    """SPA 兜底路由不能把 /api/* 也吞掉，否则错误路径会静默返回页面。"""
    resp = client.get("/api/definitely-not-a-route")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "接口不存在"


def test_spa_fallback_for_deep_link():
    resp = client.get("/some/deep/link")
    assert resp.status_code == 200
    assert '<div id="app">' in resp.text
