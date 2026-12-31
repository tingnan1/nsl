# 国内电商用户行为分析与复购运营平台

[![CI](https://github.com/tingnan1/nsl/actions/workflows/ci.yml/badge.svg)](https://github.com/tingnan1/nsl/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

双十一买家中，哪些用户更可能回到同一家商家复购？本项目用 **54,925,330 条行为日志**分析用户与商家的互动，在有限名单预算下比较不同排序方法。

数据来自[阿里云天池「天猫复购预测」](https://tianchi.aliyun.com/dataset/161265)。日志覆盖 424,170 名双十一买家。复购标签由比赛提供，按**用户与商家的组合**统计。

[项目报告](docs/PROJECT_REPORT.md) · [运营建议](docs/BUSINESS_INSIGHTS.md) · [Excel 看板](dashboard/tmall_analytics.xlsx) · [模型评估](outputs/reports/phase8_model.md)

直接下载 Excel 即可查看汇总指标和五档名单模拟。运行网页看板见[本地运行](#本地运行)，重做分析见[复现分析](#复现分析)。

## 关键发现

- **复购名单**。按用户留出验证集，选分数最高的 10% 样本对，覆盖 7,364 名用户，命中 1,177 个复购样本对。命中率为 15.02%，是随机基线的 2.44 倍。实际触达产生的增量需通过实验测量。
- **用户分层**。双十一前有全站购买记录的样本复购率为 6.40%，无记录组为 4.90%。分组与复购存在关联，用户活跃度等因素也可能影响差异。
- **数据边界**。所有用户都在双十一当天购买过，不能用这批样本估计全站购买转化率。次日只有 46 条点击，日均指标和模型特征均截至双十一当天。

![Excel 看板核心指标](dashboard/preview_kpi.png)

## 复购预测

官方训练集有 212,062 名用户，测试集有 212,108 名，用户交集为空。内部验证同样**按用户划分**，留出 63,619 名用户的 78,379 个样本对。同一用户的不同商家记录始终在同一侧。行为特征仅用 0511 至 1111 的 54,925,284 条日志。

| 模型 | ROC-AUC | 平均精确率 AP | 固定名额 F1 |
|---|---:|---:|---:|
| 常量分数 | 0.5000 | 0.0617 | 0.0612 |
| 购买次数、占比和收藏规则 | 0.5529 | 0.0853 | 0.1259 |
| 逻辑回归 | 0.6230 | 0.1054 | 0.1478 |
| 随机森林 | 0.6442 | 0.1137 | 0.1557 |
| **梯度提升 HGB** | **0.6592** | **0.1235** | **0.1721** |

固定名额按训练子集正例率确定，每种方法均选 4,775 对。同分时按固定随机种子 42 排序，常量分数相当于一次随机抽取。报告和 API 里的 PR-AUC 用 scikit-learn 的平均精确率（AP）计算。

按用户五折交叉验证，重复三轮的 ROC-AUC 为 **0.6579 ± 0.0054**（折间标准差）。上线打分和测试集预测使用全量训练集重拟合的模型。测试集无标签，无法报告测试集效果。

[模型元数据](outputs/models/repurchase_model_meta.json) · [特征重要性与校准](outputs/reports/phase8_model.md) · [运营试点建议](docs/BUSINESS_INSIGHTS.md)

## 本地运行

Python 分块处理日志，MySQL 提供行为聚合和用户画像，FastAPI 在同一个端口提供 API 和 Vue 3 看板。以下命令使用 Windows PowerShell。

**本机已有数据库、聚合表和前端构建产物时**，双击 `start_all.cmd`，等待浏览器打开 <http://127.0.0.1:8000>。无需自动打开浏览器时，运行 `powershell -NoProfile -ExecutionPolicy Bypass -File .\start_all.ps1 -NoBrowser`。

### 首次安装

本机使用 Python 3.13、MySQL 8.0.46 和 Node.js 22。首次安装从项目根目录运行以下命令。已有虚拟环境和配置时跳过对应步骤。

```powershell
py -3.13 -m venv .venv
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

```powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
```

在 `.env` 中填写数据库连接参数。API、环境自检、BI 导出和 SQL 审计共用这份配置，同名环境变量优先。已有模型随仓库提供，使用看板无需重新训练。

- **已有数据**。运行 `.\start_all.cmd`，在[健康检查](http://127.0.0.1:8000/api/health)确认数据库和模型状态。
- **尚未导入数据**。先完成下面的[数据准备](#数据准备)和[建库导入](#建库导入)。仅查看模型指标可单独运行 `.\start_api.cmd`，打开 [模型信息](http://127.0.0.1:8000/api/model/info)。
- **前端开发**。启动 API 后另开窗口运行 `.\start_frontend.cmd`，访问 <http://127.0.0.1:5173>，Vite 自动代理 `/api` 请求。

[接口文档](http://127.0.0.1:8000/docs)列出全部 12 个接口。单对预测 `POST /api/predict` 需要 MySQL。若用户在双十一当天未在所选商家购买，接口返回 `in_scope=false`。品类和商家排名首次请求可能耗时数分钟，后续请求使用缓存。

### 数据准备

从[天池](https://tianchi.aliyun.com/dataset/161265)下载 format1 数据，把以下四个文件放入 `data/raw/tmall/data_format1/`。仓库不包含原始日志、个人配置或逐行预测。

| 文件 | 行数 | 内容 |
|---|---|---|
| `user_log_format1.csv` | **54,925,330** | 用户行为日志（1.78 GB 原始 / 2.30 GB 清洗后） |
| `user_info_format1.csv` | 424,170 | 用户画像（年龄区间、性别） |
| `train_format1.csv` | 260,864 | 训练样本（用户 × 商家 + 复购标签） |
| `test_format1.csv` | 261,477 | 测试样本（`prob` 全空，待预测） |

只查看表头和样例可运行 `python python/data_quality_check.py --preview`，无需安装第三方依赖。完整检查在一次日志扫描内汇总缺失值、行为分布、日期和 ID 范围。

```powershell
.\.venv\Scripts\python.exe python\data_quality_check.py
.\.venv\Scripts\python.exe python\data_cleaning.py
.\.venv\Scripts\python.exe python\clean_user_log.py
```

### 建库导入

已有 MySQL 实例时直接使用。仓库的 `start_mysql.cmd` 适用于已初始化、数据目录位于项目上一级的本地实例，可用 `MYSQL_DATA_DIR` 覆盖位置。该脚本在前台运行，后续命令请另开 PowerShell 窗口。

**仅首次建库或明确需要重建时运行导入。** `create_table.sql` 会清空同名表，请先确认目标为项目专用数据库。下面用 MySQL 客户端的 `source` 执行脚本，每次按提示输入密码。按本机配置调整账号、地址和端口。

```powershell
$mysql = "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
$mysqlArgs = @("-u", "root", "-p", "-h", "127.0.0.1", "-P", "3306", "--default-character-set=utf8mb4")
& $mysql @mysqlArgs --execute="source sql/create_table.sql"
& $mysql @mysqlArgs --local-infile=1 --execute="source sql/load_data.sql"
& $mysql @mysqlArgs --execute="source sql/build_dims.sql"
& $mysql @mysqlArgs --execute="source sql/verify_data.sql"
& $mysql @mysqlArgs --execute="source sql/build_aggregates.sql"
```

> **必须从项目根目录执行**（脚本用的是相对路径）。项目路径含中文时，`LOAD DATA` 用绝对路径会打不开文件。

完成后运行 `.\start_all.cmd`。更新源数据后需重建物化聚合表并重启 API，避免继续使用旧缓存。

## 复现分析

以下命令需要上一步的 MySQL 客户端变量及清洗后的 CSV。训练会更新本地模型、评估报告和测试集预测。

```powershell
& $mysql @mysqlArgs --execute="source sql/analysis.sql"

.\.venv\Scripts\python.exe python\analysis_stats.py
.\.venv\Scripts\python.exe python\metrics_kpi.py
.\.venv\Scripts\python.exe python\build_features.py
.\.venv\Scripts\python.exe python\train_model.py
```

### 导出 BI 数据与 Excel

```powershell
.\.venv\Scripts\python.exe python\export_bi.py
.\.venv\Scripts\python.exe python\build_excel_dashboard.py
```

BI 导出使用 MySQL 和 `outputs/tables/prediction_test.csv`。缺少预测文件时会跳过预测表，重建 Excel 前需补齐该表。工作簿读取 `outputs/bi/` 中的宽表和模型元数据。仓库提供 [Power BI 建模说明](docs/bi_export.md)，未包含 `.pbix`。

<details>
<summary>查看每日趋势预览</summary>

纵轴使用对数刻度，便于比较双十一以外的日期。最右端的下降来自 11 月 12 日仅有的 46 条点击。

![每日趋势](dashboard/preview_trend.png)

</details>

### 测试与环境自检

首次安装并构建前端后即可执行离线测试。

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pytest -m "not integration" -q
```

已导入 MySQL 的环境还可核对数据规模、脚本编码、API 聚合和预测结果。数据库不可用时集成测试会跳过。

```powershell
.\.venv\Scripts\python.exe python\check_env.py
.\.venv\Scripts\python.exe -m pytest tests -q -rs
```

## 文档与分析结果

| 主题 | 材料 |
|---|---|
| 数据与指标 | [数据字典](docs/data_dictionary.md) · [指标定义和限制](docs/metrics.md) |
| 数据库 | [建库与查询脚本](sql/) · [SQL 分析](outputs/reports/phase5_sql_analysis.md) · [执行计划与耗时](outputs/reports/phase5_explain_audit.md) |
| 行为与运营 | [统计报告](outputs/reports/phase6_summary.md) · [分群与商家指标](outputs/reports/phase7_metrics.md) · [分析图表](outputs/charts/) |
| 实现 | [Python 分析](python/) · [FastAPI](api/main.py) · [Vue 看板](frontend/src/) · [测试](tests/) |

## 许可证

代码采用 [MIT License](LICENSE)。
使用的「天猫复购预测」数据集版权归阿里云天池所有，**不在本许可证范围内**，也未提交到本仓库；使用前请遵守该数据集的原始条款。
