"""验证本地配置与输入文件，不依赖真实凭据、原始日志或 MySQL。"""

import os

import pandas as pd
import pytest

from python import data_cleaning, data_quality_check
from python.db_config import mysql_config


def test_config_prefers_process_environment_without_mutating_it(tmp_path, monkeypatch):
    path = tmp_path / ".env"
    path.write_text("MYSQL_HOST = file\nMYSQL_PASSWORD=a=b\nMYSQL_PORT=3307\n", encoding="utf-8-sig")
    monkeypatch.delenv("MYSQL_HOST", raising=False)
    monkeypatch.delenv("MYSQL_PASSWORD", raising=False)
    monkeypatch.setenv("MYSQL_PORT", "3308")
    config = mysql_config(path)
    assert (config["host"], config["password"], config["port"]) == ("file", "a=b", 3308)
    assert "MYSQL_PASSWORD" not in os.environ
    assert mysql_config(tmp_path / "missing")["host"] == "127.0.0.1"


def test_quality_check_across_chunks(tmp_path, monkeypatch, capsys):
    path = tmp_path / data_quality_check.LOG
    path.write_text(
        "user_id,item_id,cat_id,seller_id,brand_id,time_stamp,action_type\n"
        "3,1,2,4,9,1111,2\n1,1,2,4,,0511,0\n5,1,2,4,7,1112,0\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(data_quality_check, "CHUNK_SIZE", 1)
    data_quality_check.inspect_file(path)
    output = capsys.readouterr().out
    assert "总行数：3" in output and "0511 ~ 1112" in output
    assert "user_id：1 ~ 5" in output and "brand_id：7 ~ 9" in output
    assert "'brand_id': 1" in output and "{0: 2, 2: 1}" in output


@pytest.mark.parametrize("split,field,value", [("train", "label", "1"), ("test", "prob", "")])
def test_clean_pairs_preserves_labels_and_blank_predictions(tmp_path, monkeypatch, split, field, value):
    name = f"{split}_format1.csv"
    (tmp_path / name).write_text(f"user_id,merchant_id,{field}\n" + f"1,2,{value}\n" * 2)
    monkeypatch.setattr(data_cleaning, "RAW_DIR", tmp_path)
    rows, original = data_cleaning.clean_pairs(name)
    assert original == 2 and len(rows) == 1
    if split == "train":
        assert rows.loc[0, field] == 1 and rows[field].dtype == "int8"
    else:
        assert pd.isna(rows.loc[0, field]) and "label" not in rows
