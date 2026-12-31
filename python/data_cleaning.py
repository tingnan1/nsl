"""清洗训练样本、测试样本和画像。大文件由 clean_user_log.py 分块处理。"""

from datetime import datetime
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "tmall" / "data_format1"
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"


def clean_pairs(filename: str) -> tuple[pd.DataFrame, int]:
    """按整行去重。测试集保留空 prob，不引入标签。"""
    types = {"user_id": "int64", "merchant_id": "int64"}
    if filename == "train_format1.csv":
        types["label"] = "int8"
    df = pd.read_csv(RAW_DIR / filename, dtype=types)
    before = len(df)
    df = df.drop_duplicates()
    print(f"{filename}：清洗前 {before:,} 行，删除重复 {before - len(df):,} 行")
    return df, before


def clean_user_info() -> tuple[pd.DataFrame, int]:
    print("清洗 user_info_format1.csv ...")
    df = pd.read_csv(RAW_DIR / "user_info_format1.csv")

    before = len(df)

    # 先把缺失的 user_id 删除，因为无法关联用户画像。
    missing_user_id = int(df["user_id"].isna().sum())
    df = df.dropna(subset=["user_id"])
    df["user_id"] = df["user_id"].astype("int64")

    # 生成缺失标记，1 表示原始值为空，0 表示有值。
    df["age_range_missing"] = df["age_range"].isna().astype("int8")
    df["gender_missing"] = df["gender"].isna().astype("int8")

    # 可空整数类型允许存在 NaN，适合年龄和性别这种含缺失值的编码字段。
    df["age_range"] = df["age_range"].astype("Int64")
    df["gender"] = df["gender"].astype("Int64")

    # 如果 user_id 重复，只保留第一条，避免画像关联时产生一对多。
    duplicate_user_ids = int(df["user_id"].duplicated().sum())
    df = df.drop_duplicates(subset=["user_id"], keep="first")

    print(f"  清洗前 {before:,} 行，清洗后 {len(df):,} 行")
    print(f"  缺失 user_id 删除 {missing_user_id:,} 行")
    print(f"  重复 user_id 删除 {duplicate_user_ids:,} 行")
    return df, before


def save_clean(df: pd.DataFrame, filename: str) -> None:
    output_path = CLEAN_DIR / filename
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"  已保存：{output_path}")


def write_cleaning_log(train_before: int, train_after: int,
                       test_before: int, test_after: int,
                       user_info_before: int, user_info_after: int) -> None:
    log_path = CLEAN_DIR / "cleaning_log.txt"
    lines = [
        f"清洗时间：{datetime.now():%Y-%m-%d %H:%M:%S}",
        f"train_format1.csv：{train_before:,} -> {train_after:,}",
        f"test_format1.csv：{test_before:,} -> {test_after:,}",
        f"user_info_format1.csv：{user_info_before:,} -> {user_info_after:,}",
    ]
    log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"  清洗记录已保存：{log_path}")


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    train, train_before = clean_pairs("train_format1.csv")
    test, test_before = clean_pairs("test_format1.csv")
    user_info, user_info_before = clean_user_info()

    save_clean(train, "train_format1_clean.csv")
    save_clean(test, "test_format1_clean.csv")
    save_clean(user_info, "user_info_format1_clean.csv")

    write_cleaning_log(
        train_before=train_before,
        train_after=len(train),
        test_before=test_before,
        test_after=len(test),
        user_info_before=user_info_before,
        user_info_after=len(user_info),
    )

    print("\n小文件清洗完成。")


if __name__ == "__main__":
    main()
