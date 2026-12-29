"""
生成 Excel 看板

做什么：
    读取 outputs/bi/ 下的宽表与 outputs/models/ 下的训练元数据，生成一个可直接双击
    打开的 dashboard/tmall_analytics.xlsx，包含核心指标、每日趋势、行为结构、
    品类/商家 TOP10、用户分层与模型效果六张表，并为趋势与排名配图。

为什么单独做一个 Excel：
    Power BI 的 .pbix 需要本机安装 Power BI Desktop 才能打开，Vue 看板需要起服务。
    Excel 是唯一「发给任何人都能立刻打开」的载体，适合随简历一起提交。

用法：
    .\\.venv\\Scripts\\python.exe python\\build_excel_dashboard.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BI_DIR = PROJECT_ROOT / "outputs" / "bi"
MODEL_DIR = PROJECT_ROOT / "outputs" / "models"
OUT_PATH = PROJECT_ROOT / "dashboard" / "tmall_analytics.xlsx"

# 视觉规范：深蓝表头 + 浅灰斑马纹，数字右对齐
HEADER_FILL = PatternFill("solid", fgColor="1F3864")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
TITLE_FONT = Font(bold=True, size=14, color="1F3864")
NOTE_FONT = Font(italic=True, size=9, color="7F7F7F")
THIN = Side(style="thin", color="D9D9D9")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def load_bi(name: str) -> pd.DataFrame:
    return pd.read_csv(BI_DIR / name, encoding="utf-8-sig")


def fetch_kpi() -> list[tuple]:
    """使用同一批 BI 文件，避免混用数据库当前值和历史导出。"""
    daily = load_bi("bi_daily.csv")
    effective = daily[daily.effective == 1]
    actions = load_bi("bi_action_summary.csv").set_index("action_type")
    labels = load_bi("bi_label_distribution.csv").set_index("label")
    events, purchases = int(daily.events.sum()), int(daily.purchases.sum())
    if events != actions.events.sum() or purchases != actions.loc[2, "events"]:
        raise ValueError("按天和按行为类型汇总的结果不一致，请重新导出 BI 数据")
    # 这份样本中所有用户都买过，购买用户数即全量用户数。
    users = int(actions.loc[2, "users"])
    train_rows, train_pos = int(labels.samples.sum()), int(labels.loc[1, "samples"])
    test_rows = len(pd.read_csv(BI_DIR / "bi_predictions_test.csv", usecols=["prob"]))
    return [
        ("行为事件总数", events, "汇总每日行为记录，含末日截断数据"),
        ("去重用户数", users, "样本中的用户均在双十一当天购买过"),
        ("购买事件数", purchases, f"占全部行为 {purchases / events:.2%}"),
        ("观测天数", len(daily), f"{daily.date_key.min():04d} 至 {daily.date_key.max():04d}"),
        ("有效天数", len(effective), "11 月 12 日数据截断，不计入日均"),
        ("日均行为条数", round(effective.events.mean()), "仅含有效日期"),
        ("训练样本对", train_rows, "一个用户与一家商家的组合"),
        ("测试样本对", test_rows, "无标签，仅预测"),
        ("训练样本复购率", train_pos / train_rows, f"{train_pos:,} / {train_rows:,}"),
    ]


def model_metrics(meta: dict) -> list[tuple]:
    holdout = meta["holdout_metrics_at_0_5"]
    at_rate = meta["holdout_metrics_at_rate_threshold"]
    return [
        ("模型", meta["algorithm_label"], meta["model_type"]),
        ("ROC-AUC", holdout["ROC_AUC"],
         f"按用户分组，五折均值 {meta['cv_roc_auc_mean']:.4f} ± {meta['cv_roc_auc_std']:.4f}"),
        ("平均精确率 AP", holdout["PR_AUC"], "验证集精确率与召回率曲线的汇总指标"),
        ("固定名额精确率", at_rate["精确率"], f"按训练子集正例率选取前 {at_rate['预测正例数']:,} 对"),
        ("固定名额召回率", at_rate["召回率"], "入选正例占验证集全部正例的比例"),
        ("Brier 分数", meta["brier_score"], f"常数基准为 {meta['brier_baseline']:.5f}，越低越好"),
        ("训练特征数", meta["n_features"], "行为窗口截至双十一当天"),
    ]


def style_header(ws, row: int, ncols: int) -> None:
    for col in range(1, ncols + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = BORDER


def style_body(ws, first_row: int, last_row: int, ncols: int,
               left_align_cols: tuple[int, ...] = ()) -> None:
    """
    正文样式：加边框；数字列右对齐，文字列左对齐。

    left_align_cols 必须显式指定——说明类文字右对齐会贴着单元格右侧，
    在窄列下看起来像串到了前一列。
    """
    for row in range(first_row, last_row + 1):
        for col in range(1, ncols + 1):
            cell = ws.cell(row=row, column=col)
            cell.border = BORDER
            horizontal = "left" if col in left_align_cols else "right"
            cell.alignment = Alignment(horizontal=horizontal, vertical="center")


def write_table(ws, start_row: int, headers: list[str], rows: list[list],
                left_align_cols: tuple[int, ...] = ()) -> int:
    """从 start_row 起写一张带表头样式的表，返回最后一行行号。"""
    for col, name in enumerate(headers, 1):
        ws.cell(row=start_row, column=col, value=name)
    style_header(ws, start_row, len(headers))

    for offset, values in enumerate(rows, 1):
        for col, value in enumerate(values, 1):
            ws.cell(row=start_row + offset, column=col, value=value)
    last = start_row + len(rows)
    style_body(ws, start_row + 1, last, len(headers), left_align_cols)
    return last


def autosize(ws, widths: list[int]) -> None:
    for idx, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(idx)].width = width


def main() -> int:
    if not BI_DIR.exists():
        print("缺少 outputs/bi，先运行 python/export_bi.py")
        return 1

    meta = json.loads((MODEL_DIR / "repurchase_model_meta.json").read_text(encoding="utf-8"))
    wb = Workbook()
    wb.calculation.calcMode = "autoNoTable"
    wb.calculation.iterate = True
    wb.calculation.iterateCount = 100
    wb.calculation.iterateDelta = 0.001

    # ---------------- Sheet 1：核心指标 ----------------
    ws = wb.active
    ws.title = "核心指标"
    ws["A1"] = "天猫复购预测数据分析 — 核心指标"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = "数据源：天猫复购预测公开数据集（阿里云天池）"
    ws["A2"].font = NOTE_FONT

    last = write_table(ws, 4, ["指标", "数值", "口径说明"],
                       [list(r) for r in fetch_kpi()], left_align_cols=(3,))
    ws.cell(row=last + 2, column=1, value="模型效果（按用户划分，留出 30% 验证）").font = Font(bold=True)
    write_table(ws, last + 3, ["指标", "数值", "说明"],
                [list(r) for r in model_metrics(meta)], left_align_cols=(3,))
    for row in range(5, 13):
        ws[f"B{row}"].number_format = "#,##0"
    ws["B13"].number_format = "0.00%"
    for row in range(18, 22):
        ws[f"B{row}"].number_format = "0.0000"
    ws["B22"].number_format = "0.00000"
    autosize(ws, [26, 20, 52])
    ws.freeze_panes = "A5"

    # ---------------- Sheet 2：每日趋势 ----------------
    daily = load_bi("bi_daily.csv")
    ws = wb.create_sheet("每日趋势")
    ws["A1"] = "每日行为量与购买事件（0511–1112）"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = "注意：1112 仅 46 行，为数据截断尾巴；前 9 天（0511–0519）无点击记录，与 0519→0520 的结构性跳变一致"
    ws["A2"].font = NOTE_FONT

    rows = [[int(r.date_key), int(r.events), int(r.purchases), int(r.uv),
             int(r.clicks), int(r.carts), int(r.favs)] for r in daily.itertuples()]
    last = write_table(ws, 4, ["日期(mmdd)", "行为条数", "购买事件", "UV",
                               "点击", "加购", "收藏"], rows)
    autosize(ws, [12, 14, 12, 12, 12, 12, 12])

    chart = LineChart()
    chart.title = "每日行为量与购买事件（对数轴）"
    chart.y_axis.title = "条数"
    chart.x_axis.title = "日期（mmdd）"
    chart.height, chart.width = 8, 20
    # 1111 单日 1,058 万条，线性轴会把其余 185 天压成一条平线，
    # 所以用对数轴——这也是 Python 侧图表采用同样处理的原因。
    chart.y_axis.scaling.logBase = 10
    chart.x_axis.tickLblSkip = 20
    data = Reference(ws, min_col=2, max_col=3, min_row=4, max_row=last)
    cats = Reference(ws, min_col=1, min_row=5, max_row=last)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    ws.add_chart(chart, "I4")

    # ---------------- Sheet 3：行为结构 ----------------
    actions = load_bi("bi_action_summary.csv")
    ws = wb.create_sheet("行为结构")
    ws["A1"] = "四类行为的事件数与去重用户数（186 天累计）"
    ws["A1"].font = TITLE_FONT
    rows = [[r.action_name, int(r.events), int(r.users), float(r.event_share_pct)]
            for r in actions.itertuples()]
    last = write_table(ws, 3, ["行为", "事件数", "去重用户数", "事件占比%"], rows)
    autosize(ws, [14, 16, 16, 14])

    bar = BarChart()
    bar.title = "行为事件数"
    bar.y_axis.title = "事件数"
    bar.height, bar.width = 7, 12
    bar.add_data(Reference(ws, min_col=2, min_row=3, max_row=last), titles_from_data=True)
    bar.set_categories(Reference(ws, min_col=1, min_row=4, max_row=last))
    ws.add_chart(bar, "F3")
    ws.cell(row=last + 2, column=1,
            value="说明：全部 424,170 个用户都在 1111 有购买，因此「购买用户占比」恒为 100%，"
                  "没有信息量；这里用事件数占比才有区分度。").font = NOTE_FONT

    # ---------------- Sheet 4：品类与商家 TOP10 ----------------
    ws = wb.create_sheet("品类与商家TOP10")
    ws["A1"] = "购买事件 TOP10"
    ws["A1"].font = TITLE_FONT

    cats = load_bi("bi_category.csv").head(10)
    rows = [[int(r.rank), int(r.cat_id), int(r.purchases), int(r.buyers),
             float(r.share_pct), float(r.cumulative_pct)] for r in cats.itertuples()]
    last = write_table(ws, 3, ["排名", "品类ID", "购买事件", "买家数",
                               "份额%", "累计份额%"], rows)

    sellers = load_bi("bi_seller.csv").head(10)
    rows2 = [[int(r.rank), int(r.seller_id), int(r.purchases), int(r.buyers),
              float(r.share_pct), float(r.cumulative_pct)] for r in sellers.itertuples()]
    last2 = write_table(ws, last + 3, ["排名", "商家ID", "购买事件", "买家数",
                                       "份额%", "累计份额%"], rows2)
    autosize(ws, [10, 14, 14, 12, 10, 12])

    bar = BarChart()
    bar.title = "品类购买事件 TOP10"
    bar.height, bar.width = 8, 14
    bar.add_data(Reference(ws, min_col=3, min_row=3, max_row=last), titles_from_data=True)
    bar.set_categories(Reference(ws, min_col=2, min_row=4, max_row=last))
    ws.add_chart(bar, "H3")
    ws.cell(row=last2 + 2, column=1,
            value=f"按购买事件统计，前十品类占 {cats.iloc[-1].cumulative_pct:.2f}%，"
                  f"前十商家占 {sellers.iloc[-1].cumulative_pct:.2f}%。").font = NOTE_FONT

    # ---------------- Sheet 5：用户分层与模型 ----------------
    ws = wb.create_sheet("用户分层与模型")
    ws["A1"] = "双十一前全站购买记录与样本复购率"
    ws["A1"].font = TITLE_FONT
    seg = load_bi("bi_segments.csv")
    rows = [[r.segment, int(r.samples), int(r.repurchase), float(r.repurchase_rate)]
            for r in seg.itertuples()]
    last = write_table(ws, 3, ["分层", "样本数", "复购样本数", "复购率%"], rows)

    ws.cell(row=last + 2, column=1,
            value="分组依据是全站购买记录。复购率按用户和商家组合统计，组间差异不能说明因果。").font = NOTE_FONT

    ws.cell(row=last + 4, column=1,
            value=f"验证集排序效果（{meta['n_holdout_rows']:,} 个样本对，{meta['n_holdout_users']:,} 名用户）"
            ).font = Font(bold=True)
    rows = [[float(r["入选比例"].rstrip("%")) / 100, r["入选样本对"], r["去重用户数"],
             r["命中正例"], r["精确率"], r["相对随机提升"], r["较随机多命中"]]
            for r in meta["holdout_budgets"]]
    last = write_table(ws, last + 5,
                       ["入选比例", "入选样本对", "去重用户数", "命中正例", "精确率",
                        "随机基线倍数", "较随机多命中"], rows)
    for row in range(11, last + 1):
        for col, fmt in zip("ABCDEFG", ["0%", "#,##0", "#,##0", "#,##0", "0.00%", '0.00"×"', "#,##0"]):
            ws[f"{col}{row}"].number_format = fmt
    ws.cell(row=last + 2, column=1,
            value="命中数按样本对统计。与随机抽取的差额用于比较排序效果，实际增量需用随机对照实验验证。"
            ).font = NOTE_FONT
    autosize(ws, [30, 15, 15, 14, 14, 17, 17])

    # ---------------- Sheet 6：数据说明 ----------------
    ws = wb.create_sheet("数据说明")
    ws["A1"] = "数据口径与限制（先看这里）"
    ws["A1"].font = TITLE_FONT
    notes = [
        ("数据来源", "阿里云天池「天猫复购预测」公开数据集，版权归原始提供方所有"),
        ("样本性质", "424,170 个用户全部是 11.11 当天有购买的用户"),
        ("观测窗口", "0511–1112 共 186 天；1112 仅 46 行、0 次购买，为数据截断尾巴"),
        ("有效窗口", "185 天，所有日均类指标均按此口径"),
        ("时间粒度", "只有 mmdd，没有年份、没有小时"),
        ("无会话概念", "没有会话 ID，因此不存在会话级转化率、跳出率"),
        ("无金额字段", "因此不存在 GMV、客单价、ARPU"),
        ("复购标签", "来自比赛官方 label，观测窗口在数据之外，日志本身无法构造"),
        ("测试集", "无标签，只输出预测概率，不报任何准确率/AUC"),
        ("模型定位", "按用户与商家组合排序。实际触达前需按用户去重"),
    ]
    last = write_table(ws, 3, ["项目", "说明"], [list(n) for n in notes])
    autosize(ws, [16, 78])
    for row in range(4, last + 1):
        ws.cell(row=row, column=2).alignment = Alignment(horizontal="left", wrap_text=True)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT_PATH)
    print(f"已生成 Excel 看板：{OUT_PATH}")
    print(f"工作表：{[s.title for s in wb.worksheets]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
