"""检查四份原始 CSV。--preview 只读取表头和样例，无需安装 pandas。"""

import argparse
import csv
from collections import Counter
from itertools import islice
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "raw" / "tmall" / "data_format1"
LOG = "user_log_format1.csv"
FILES = ("train_format1.csv", "test_format1.csv", "user_info_format1.csv", LOG)
CHUNK_SIZE = 1_000_000


def preview(path: Path) -> None:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        header = next(reader, None)
        if not header:
            raise ValueError(f"{path.name} 缺少表头")
        print(f"字段（{len(header)}）：{header}")
        for row in islice(reader, 3):
            print(row)


def update_ranges(ranges, frame) -> None:
    """合并分块 ID 范围。整块缺失时保留之前的范围。"""
    for col in frame.columns:
        if not col.endswith("_id"):
            continue
        series = frame[col]
        if not series.count():
            continue
        low, high = int(series.min()), int(series.max())
        old_low, old_high = ranges.get(col, (low, high))
        ranges[col] = min(old_low, low), max(old_high, high)


def inspect_file(path: Path) -> None:
    import pandas as pd

    ranges = {}
    if path.name != LOG:
        frame = pd.read_csv(path)
        update_ranges(ranges, frame)
        print(f"行数：{len(frame):,}，完全重复行数：{frame.duplicated().sum():,}")
        print(pd.DataFrame({"类型": frame.dtypes, "缺失": frame.isna().sum()}))
    else:
        total = 0
        missing, actions = Counter(), Counter()
        first = last = None
        # 保留 0511 等日期的前导零，ID 和动作分布随同一次扫描累计。
        types = dict.fromkeys(("user_id", "item_id", "cat_id", "seller_id", "brand_id"), "Int64")
        types.update(time_stamp="string", action_type="Int8")
        with pd.read_csv(path, dtype=types, chunksize=CHUNK_SIZE) as chunks:
            for chunk in chunks:
                total += len(chunk)
                if total % 5_000_000 == 0:
                    print(f"已处理 {total:,} 行", flush=True)
                update_ranges(ranges, chunk)
                missing.update(chunk.isna().sum().to_dict())
                counts = chunk["action_type"].value_counts()
                actions.update({int(key): int(n) for key, n in counts.items()})
                stamps = chunk["time_stamp"].dropna()
                if not stamps.empty:
                    low, high = stamps.min(), stamps.max()
                    first = low if first is None else min(first, low)
                    last = high if last is None else max(last, high)

        print(f"总行数：{total:,}，日期：{first} ~ {last}")
        print(f"缺失：{dict(missing)}")
        print(f"action_type 分布：{dict(sorted(actions.items()))}")

    for col, (low, high) in ranges.items():
        print(f"{col}：{low:,} ~ {high:,}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", help="仅显示文件大小、表头和前 3 行")
    args = parser.parse_args()
    missing = [name for name in FILES if not (DATA_DIR / name).is_file()]
    if missing:
        parser.error(f"{DATA_DIR} 缺少 {', '.join(missing)}")
    for name in FILES:
        path = DATA_DIR / name
        print(f"\n{name}（{path.stat().st_size / 1024**2:,.2f} MiB）")
        if args.preview:
            preview(path)
        else:
            inspect_file(path)


if __name__ == "__main__":
    main()
