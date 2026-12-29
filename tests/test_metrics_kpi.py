"""按用户聚类的方差和有效日期边界。"""

import numpy as np
import pandas as pd
import pytest

from python import metrics_kpi as kpi


def test_duplicate_pairs_for_same_users_do_not_shrink_standard_error():
    pairs = pd.DataFrame({"user_id": [1, 2], "label": [1, 0]})
    for data in (pairs, pd.concat([pairs, pairs])):
        assert kpi.clustered_rate_se(data) == pytest.approx(0.5)


def test_cluster_se_preserves_pair_weighting():
    pairs = pd.DataFrame({"user_id": [1, 1, 2], "label": [1, 1, 0]})
    # 以 2/3 为中心，两用户的残差和分别为 2/3 和 -2/3。
    assert kpi.clustered_rate_se(pairs) == pytest.approx(4 / 9)


def test_purchase_check_detects_wrong_cutoff():
    r = {
        "total_rows": kpi.EXPECTED_TOTAL_ROWS,
        "events_by_action": list(kpi.EXPECTED_ACTIONS.values()),
        "purchases_by_user": np.array([3_292_144]),
        "pre_purchases_by_user": np.array([2_068_789]),
        "purchases_1111": 1_223_354,
    }
    assert kpi.self_check(r)[-1][-1] == "FAIL"
    r["pre_purchases_by_user"][0] += 1
    assert kpi.self_check(r)[-1][-1] == "PASS"
