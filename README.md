# 国内电商用户行为分析与复购运营平台

[![CI](https://github.com/tingnan1/nsl/actions/workflows/ci.yml/badge.svg)](https://github.com/tingnan1/nsl/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

双十一买家中，哪些用户更可能回到同一家商家复购？本项目用 **54,925,330 条行为日志**分析用户与商家的互动，在有限名单预算下比较不同排序方法。

数据来自[阿里云天池「天猫复购预测」](https://tianchi.aliyun.com/dataset/161265)。日志覆盖 424,170 名双十一买家。复购标签由比赛提供，按**用户与商家的组合**统计。

[项目报告](docs/PROJECT_REPORT.md) · [运营建议](docs/BUSINESS_INSIGHTS.md) · [Excel 看板](dashboard/tmall_analytics.xlsx) · [模型评估](outputs/reports/phase8_model.md)

**快速查看**　下载 Excel 看板即可查看汇总指标和五档名单模拟，无需安装数据库。运行网页看板或复现训练请参考[本地运行说明](#8-怎么跑起来)。仓库不包含原始日志、个人配置和逐行预测文件。

## 1. 主要发现

- **复购名单**。按用户留出验证集，选分数最高的 10% 样本对，覆盖 7,364 名用户，命中 1,177 个复购样本对。命中率为 15.02%，是随机基线的 2.44 倍。实际触达产生的增量需通过实验测量。
- **用户分层**。双十一前有全站购买记录的样本复购率为 6.40%，无记录组为 4.90%。分组与复购存在关联，用户活跃度等因素也可能影响差异。
- **数据边界**。所有用户都在双十一当天购买过，不能用这批样本估计全站购买转化率。次日只有 46 条点击，日均指标和模型特征均截至双十一当天。
- **工程实现**。Python 分块扫描日志，MySQL 星型模型提供业务数据，FastAPI 和 Vue 3 支持分析、名单模拟和单对打分。训练、接口和 Excel 看板共用模型元数据。

![Excel 看板核心指标](dashboard/preview_kpi.png)

## 2. 数据规模（实测）

| 文件 | 行数 | 内容 |
|---|---|---|
| `user_log_format1.csv` | **54,925,330** | 用户行为日志（1.78 GB 原始 / 2.30 GB 清洗后） |
| `user_info_format1.csv` | 424,170 | 用户画像（年龄区间、性别） |
| `train_format1.csv` | 260,864 | 训练样本（用户 × 商家 + 复购标签） |
| `test_format1.csv` | 261,477 | 测试样本（`prob` 全空，待预测） |

行为类型分布（实测）：点击 48,550,713 / 加购 76,750 / 购买 3,292,144 / 收藏 3,005,723。
`brand_id` 缺失 91,015 条——**导入时用 `NULLIF` 转 NULL，绝不能写成 0**，否则「缺失」会变成「真实的零」。

## 3. 项目交付情况

| 阶段 | 内容 | 状态 |
|---|---|---|
| Phase 0–3 | 数据获取、质量检查、清洗 | ✅ 复跑验证，产物 SHA256 字节级一致 |
| Phase 4 | MySQL 星型模型（9 表，按月分区） | ✅ **19 项硬校验全部 PASS** |
| Phase 5 | SQL 分析（窗口函数、帕累托、分区裁剪） | ✅ 11 个章节，与 Python 结果交叉验证一致 |
| Phase 6 | Python 统计与可视化 | ✅ 11 张表 / 10 张图 / 报告 |
| Phase 7 | 运营指标体系 | ✅ 指标字典 + 5 张表 + 报告 |
| Phase 8 | 复购预测建模 | ✅ HGB ROC-AUC 0.6592，按用户五折 CV 0.6578 |
| Phase 9 | Power BI Dashboard | 🔶 数据导出完成（9 张 CSV），.pbix 需本机 Power BI Desktop |
| Phase 10 | FastAPI 后端 | ✅ 12 个接口，读取 MySQL 与模型产物 |
| Phase 11–12 | Vue 3 前端 + 联调 | ✅ 看板构建、名单模拟和预测交互已验证 |
| Phase 13–15 | 测试、部署、报告 | ✅ 单元与集成测试、单端口部署、项目报告 |

## 4. 关键发现（都可复现）

### 4.1 这份数据全部是「11.11 买家」

424,170 个用户**全部**在 1111 当天出现过，且**每人至少一次购买**。1111 当天的用户集合与全量用户集合**完全相等**（用两套独立实现交叉验证过）。

这意味着：`购买用户占比 = 100%` 是抽样口径的必然结果，**没有信息量**，谁把它当转化率讲都是错的。

### 4.2 特征窗口截至 1111

1112 只有 **46 行、0 次购买**。所以**无法用本日志构造「1111 之后是否再购买」的标签**——复购标签只能沿用比赛方给出的 `label`（其观测窗口不在我们拿到的数据里）。这直接决定了 Phase 8 的建模方式：特征只能用 1111 及之前的行为。

### 4.3 0519 → 0520 有 12.22 倍结构性断层

| 日期 | 行为条数 | 日环比（`LAG` 计算） |
|---|---|---|
| 0519 | 18,430 | -4.22% |
| **0520** | **225,198** | **+1121.91%** |

0511 至 0519 日均 21,680 条，没有点击记录。0520 至 1111 日均 310,967 条。日志无法确定跳变原因，趋势比较应分段。

### 4.4 双十一：购买放大 88.98 倍，远超行为总量的 8.97 倍

| 指标 | 前 7 天日均 | 1111 当天 | 倍数 |
|---|---|---|---|
| 行为条数 | 1,179,264 | 10,582,633 | 8.97× |
| 购买事件 | 13,749 | 1,223,354 | **88.98×** |

购买事件占全部行为的比例由前七天的 1.17% 上升至当天的 11.56%。同一用户可能有多次购买事件，不能由此推断用户转化率。

### 4.5 有全站购买记录的样本复购率更高

| 分层（1111 前全站是否购买） | 样本数 | 复购率 |
|---|---|---|
| 老客（有购买） | 211,874 | **6.40%** |
| 新客（无购买） | 48,990 | 4.90% |

两组相差 1.50 个百分点。按用户聚类的近似 95% 置信区间为 [1.28, 1.72] 个百分点。分层反映用户在平台上的购买记录，不能据此判断是否为某家店的老客。详见[分群报告](outputs/reports/phase7_metrics.md)。

### 4.6 不同样本量下的商家复购率

| 商家样本量分组 | 商家数 | 平均复购率 | 最高复购率 |
|---|---|---|---|
| ≥500 | 111 | **7.11%** | 29.04% |
| 100–499 | 476 | 5.42% | 28.19% |
| 30–99 | 927 | 5.22% | 43.24% |
| **<30（不参与排名）** | 479 | 5.57% | **52.94%** |

小样本组出现了 52.94% 的极端值。默认只给样本量达到 30 的商家排名，降低小样本波动的影响。

## 5. 复购预测模型

官方训练集有 212,062 名用户，测试集有 212,108 名，用户交集为空。内部验证同样**按用户划分**，留出 63,619 名用户的 78,379 个样本对。同一用户的不同商家记录始终在同一侧。行为特征仅用 0511 至 1111 的 54,925,284 条日志。

| 模型 | ROC-AUC | 平均精确率 AP | 固定名额 F1 |
|---|---:|---:|---:|
| 常量分数 | 0.5000 | 0.0617 | 0.0612 |
| 购买次数、占比和收藏规则 | 0.5529 | 0.0853 | 0.1259 |
| 逻辑回归 | 0.6230 | 0.1054 | 0.1478 |
| 随机森林 | 0.6442 | 0.1137 | 0.1557 |
| **梯度提升 HGB** | **0.6592** | **0.1235** | **0.1721** |

固定名额按训练子集正例率确定，每种方法均选 4,775 对。同分时按固定随机种子 42 排序，常量分数相当于一次随机抽取。报告和 API 里的 PR-AUC 用 scikit-learn 的平均精确率（AP）计算。

- **稳定性**。按用户随机分折，第一轮五折 ROC-AUC 为 0.6578 ± 0.0034。五折重复三轮为 **0.6579 ± 0.0054**，± 表示折间标准差。商家可跨折，本次也没有跨期验证。
- **名单效果**。验证集前 10% 共 7,837 对，命中 1,177 个正例，随机抽取期望命中 483.3 个。约 694 对的离线差额不能解释为新增人数。看板支持 1%、5%、10%、20%、50% 五档比较。
- **概率校准**。Brier 分数 0.05645，常数基准 0.05787。十分位分组最大偏差为 1.05 个百分点。建议用分数排序，避免对个人作概率承诺。
- **部署模型**。[模型元数据](outputs/models/repurchase_model_meta.json)记录特征顺序、版本和验证结果。部署与测试集预测均使用全量训练集重拟合的模型。测试集没有标签，不报告测试集效果。

更多结果见[建模报告](outputs/reports/phase8_model.md)，包括校准曲线、特征重要性与共线性分析。

## 6. 数据库设计

`tmall_analysis` 库，**9 张主表**（事实表 `fact_user_log` + 6 张维度表 + 2 张样本表），另加 **3 张物化聚合表**（`agg_daily` / `agg_action_summary` / `agg_segment_repurchase`，用于把接口从分钟级降到毫秒级）。

- **列类型由实测取值范围决定**：`user_id` 最大 424,170 → `MEDIUMINT`；`cat_id` 最大 1,671 → `SMALLINT`。5492 万行上比全用 `INT` 省约 440 MB。
- **事实表不建代理主键**：分析只做聚合，二级索引够用；重载用分区 `TRUNCATE`。再省近 1 GB。
- **按 `date_key` 分区**（不是按 `month`）：实测按 `month` 分区时，`date_key` 上的范围条件无法裁剪，`EXPLAIN` 显示 8 个分区全扫；改成 `RANGE(date_key)` 后只扫 `p11`，且 `Using index`。
- **`dim_date.is_weekend` 故意留 NULL**：数据没有年份，无法确定星期几。没有确凿出处就不编造。

### 6.1 SQL 执行计划与耗时

`python/explain_audit.py` 把 `sql/analysis.sql` 拆成 11 条查询逐条 `EXPLAIN` 并实测耗时，结果写在 [phase5_explain_audit.md](outputs/reports/phase5_explain_audit.md)：

| 查询 | 实测耗时 | 说明 |
|---|---|---|
| 总览（行数 + 去重用户） | **59.0 s** | 全期累计，走 `idx_month_action` 覆盖索引 |
| 每日趋势（含日环比、7 日移动平均） | **51.2 s** | 扫全部分区 |
| 双十一对比（当天 vs 前 7 天） | **60.7 s** | 只命中 `p11` |
| 行为结构（4 次 `COUNT(DISTINCT)`） | **376.0 s** | 最慢的一条 |
| 品类/商家 TOP10、购买频次、分层 | 11–18 s | 走索引 + 临时表排序 |

**0 条问题、3 条关注、8 条 OK**：没有百万行级的 `type=ALL` 全表扫描，日期范围查询的分区裁剪全部生效。3 条「关注」都是 `GROUP BY` 后排序取 TOP N 带来的临时表与文件排序——聚合语义的必要代价，不是索引缺失。

查询即使命中覆盖索引，全期累计时仍需读取大量历史记录。总览、行为结构和每日趋势接口改为读取物化结果，接口耗时见 §8.5。上表为分析 SQL 的独立测量，不能与 API 计时直接比较。数据更新后应重建聚合表并重启后端，刷新内存缓存。

最终规模：数据 2.7 GB + 索引 5.3 GB。

## 7. 目录结构

```text
├─ data/                          # 原始与清洗后数据（.gitignore 忽略，不入库）
│  ├─ raw/tmall/data_format1/
│  └─ clean/
├─ python/
│  ├─ probe_tmall_data.py         # 数据探针
│  ├─ data_quality_check.py       # 质量检查
│  ├─ data_cleaning.py            # 三小文件清洗
│  ├─ clean_user_log.py           # 5492 万行分块清洗
│  ├─ probe_id_ranges.py          # 实测 ID 范围（定列类型用）
│  ├─ analysis_stats.py           # Phase 6 统计与可视化
│  ├─ metrics_kpi.py              # Phase 7 指标计算
│  ├─ build_features.py           # Phase 8 特征构造
│  ├─ train_model.py              # Phase 8 建模评估
│  ├─ export_bi.py                # Phase 9 导出 Power BI 宽表
│  ├─ explain_audit.py            # 执行计划审计（逐条 EXPLAIN + 实测耗时）
│  ├─ build_excel_dashboard.py    # 生成 Excel 看板
│  └─ check_env.py                # 环境自检（15 项）
├─ sql/
│  ├─ create_table.sql            # 建库建表（分区 + 递归 CTE 日期维度）
│  ├─ load_data.sql               # 批量导入（先删索引再装）
│  ├─ build_dims.sql              # 维度反推
│  ├─ verify_data.sql             # 19 项硬校验
│  ├─ analysis.sql                # Phase 5 SQL 分析
│  └─ build_aggregates.sql        # 物化聚合表（后端提速用）
├─ api/
│  └─ main.py                     # Phase 10 FastAPI 后端（12 个接口）
├─ frontend/                      # Phase 11 Vue 3 看板
│  ├─ src/App.vue                 # 主页面与名单模拟
│  ├─ src/components/             # KPI 卡、趋势图、行为条、表格、预测表单
│  ├─ vite.config.js              # /api 代理到 127.0.0.1:8000
│  └─ package.json
├─ dashboard/
│  ├─ tmall_analytics.xlsx        # Excel 看板（双击可开，6 个工作表）
│  └─ preview_kpi.png / preview_trend.png   # 看板预览图
├─ tests/
│  ├─ test_units.py               # 接口、特征口径与静态路由
│  ├─ test_model_pipeline.py      # 截止日、固定预算、按用户分折
│  ├─ test_metrics_kpi.py         # 分群标准误和事件数核对
│  ├─ test_reports.py             # 报告、模型元数据与看板
│  ├─ test_export_bi.py           # BI 导出逻辑
│  └─ test_api.py                 # 真实 MySQL 集成测试
├─ .github/workflows/ci.yml       # CI：lint + 前端构建 + 单元测试
├─ docs/
│  ├─ PROJECT_REPORT.md           # 完整项目报告（一页看懂 + 全链路结论）
│  ├─ BUSINESS_INSIGHTS.md        # 业务洞察（发现 / 解释 / 动作 / 验证指标）
│  ├─ data_dictionary.md          # 数据字典
│  ├─ metrics.md                  # 运营指标字典（含「算不出来的指标」清单）
│  └─ bi_export.md                # Power BI 数据模型与建模建议
├─ outputs/
│  ├─ reports/                    # 分析报告（入库）
│  ├─ charts/                     # 图表（入库）
│  ├─ models/                    # 模型及验证元数据（入库）
│  └─ tables/ bi/                 # 可重建的中间表和导出数据
├─ start_all.cmd / .ps1          # 一键启动：MySQL → 等就绪 → API → 等健康检查 → 浏览器
├─ start_mysql.cmd / .ps1         # 免管理员启动本地 MySQL
├─ start_api.cmd                  # 启动 FastAPI 后端
├─ start_frontend.cmd             # 启动 Vue 3 开发服务器
└─ requirements.txt
```

## 8. 怎么跑起来

**已完成导入、聚合与前端构建后**，双击 `start_all.cmd`。它会检查 MySQL（没起就自动拉起）→ 等 3306 就绪 → 拉起 API → 等健康检查通过 → 打开浏览器；任何一步失败都会指明是哪一步。命令行下加 `-NoBrowser` 可只起服务：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\start_all.ps1 -NoBrowser
```

下面是分步说明。

### 8.1 环境

本机使用 Python 3.13、MySQL 8.0.46 和 Node.js 22。首次安装从项目根目录运行以下命令。已有虚拟环境和配置时跳过对应步骤。

```powershell
py -3.13 -m venv .venv
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

在 `.env` 中填写本机的数据库连接参数。已验证依赖包括 pandas 3.0.6、numpy 2.5.4、pyarrow 26.0.0、matplotlib 3.11.2、scikit-learn 1.9.1。

### 8.2 数据清洗（Phase 3）

从[天池数据集](https://tianchi.aliyun.com/dataset/161265)下载 format1 数据，将第 2 节列出的四个 CSV 放入 `data/raw/tmall/data_format1/`。以下命令均在项目根目录执行。

```powershell
.\.venv\Scripts\python.exe python\probe_tmall_data.py
.\.venv\Scripts\python.exe python\data_quality_check.py
.\.venv\Scripts\python.exe python\data_cleaning.py
.\.venv\Scripts\python.exe python\clean_user_log.py
```

### 8.3 建库导入（Phase 4）

已有 MySQL 实例时直接使用。仓库的 `start_mysql.cmd` 适用于已初始化、数据目录位于项目上一级的本地实例，可用 `MYSQL_DATA_DIR` 覆盖位置。该脚本在前台运行，后续命令请另开 PowerShell 窗口。

**仅首次建库或明确需要重建时运行导入。** `create_table.sql` 会清空同名表，请先确认目标为项目专用数据库。下面用 MySQL 客户端的 `source` 执行脚本，每次按提示输入密码。按本机配置调整账号、地址和端口。

```powershell
$mysql = "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
$mysqlArgs = @("-u", "root", "-p", "-h", "127.0.0.1", "-P", "3306", "--default-character-set=utf8mb4")
& $mysql @mysqlArgs --execute="source sql/create_table.sql"
& $mysql @mysqlArgs --local-infile=1 --execute="source sql/load_data.sql"
& $mysql @mysqlArgs --execute="source sql/build_dims.sql"
& $mysql @mysqlArgs --execute="source sql/verify_data.sql"
```

> **必须从项目根目录执行**（脚本用的是相对路径）。项目路径含中文时，`LOAD DATA` 用绝对路径会打不开文件。

实测耗时：建表 0.48 分钟、装载 4.83 分钟、维度 3.68 分钟、校验 6.12 分钟，**全流程约 15 分钟**。

### 8.4 分析与建模（Phase 5–8）

```powershell
& $mysql @mysqlArgs --execute="source sql/analysis.sql"

.\.venv\Scripts\python.exe python\analysis_stats.py
.\.venv\Scripts\python.exe python\metrics_kpi.py
.\.venv\Scripts\python.exe python\build_features.py
.\.venv\Scripts\python.exe python\train_model.py
```

### 8.5 启动后端 API（Phase 10）

先把物化聚合表建一次（数据不变时只需一次）：

```powershell
& $mysql @mysqlArgs --execute="source sql/build_aggregates.sql"
```

然后启动服务：

```powershell
.\start_api.cmd
```

- Swagger 文档：<http://127.0.0.1:8000/docs>
- 健康检查：<http://127.0.0.1:8000/api/health>

| 接口 | 说明 |
|---|---|
| `GET /api/health` | 数据库连通性、表数量、模型是否加载 |
| `GET /api/overview` | 全期总览（事件数、用户数、日期范围） |
| `GET /api/daily?start=1101&end=1111` | 每日行为量、购买事件、UV |
| `GET /api/actions` | 四类行为的事件数与去重用户数 |
| `GET /api/top-categories?limit=10` | 品类 TOP N + 帕累托累计占比 |
| `GET /api/top-sellers?limit=10` | 商家 TOP N + 去重买家数 |
| `GET /api/double11` | 1111 vs 前 7 日均值 |
| `GET /api/segments` | 老客/新客 × 复购率 |
| `GET /api/merchant-health?min_samples=30` | 商家健康度（小样本自动排除） |
| `GET /api/model/info` | 模型类型、特征列表、验证指标、五档名单统计 |
| `POST /api/predict` | 输入 `{user_id, merchant_id}`，返回复购概率 |
| `GET /api/sample-pairs?label=1` | 带真实标签的示例样本对 |

**历史性能实测**：`COUNT(DISTINCT user_id)` 在 5492 万行上要 100 秒以上，直接放进接口不可用。所以把 4 行的动作聚合、2 行的分层聚合、186 行的日聚合**物化成表**（`sql/build_aggregates.sql`），并给排名接口加内存缓存。品类和商家排名首次请求仍需扫描历史数据，可能需要数分钟。实测：`/api/actions` 100s → **0.04s**，`/api/daily` 58s → **0.03s**，`/api/overview` 36s → **0.004s**。

**预测接口**从 MySQL 现算特征，按模型内保存的列名排序，并与元数据交叉核对。示例 `34176 × 4356` 的分数为 0.166615。若双十一当天该用户没有在这家店购买，接口返回 `in_scope=false` 并提示外推风险。

### 8.6 启动前端看板（Phase 11）

```powershell
cd frontend
npm ci              # 按锁文件安装依赖
cd ..
.\start_frontend.cmd
```

打开 <http://127.0.0.1:5173>。

Vite 已把 `/api/*` 代理到 `127.0.0.1:8000`（见 `frontend/vite.config.js`），所以不需要处理跨域。

看板包含：全局 KPI、每日趋势（对数纵轴，跨三个数量级）、双十一对比、行为结构、用户分层复购率、品类/商家 TOP10、商家健康度、复购名单模拟、单对复购概率预测（可一键取真实样本）。

### 8.7 跑测试

静态路由测试使用前端构建产物。首次测试前按 §8.6 安装前端依赖。

```powershell
npm --prefix frontend run build
.\.venv\Scripts\python.exe -m pytest tests -v
.\.venv\Scripts\python.exe -m pytest -m "not integration" -v
.\.venv\Scripts\python.exe -m ruff check .
```

CI 运行无需 MySQL 的测试，覆盖时间边界、同分排序、用户隔离、接口类型、模型与报表一致性。真实库集成测试另行在本地运行。

集成测试**不打桩、直连真实数据库**，断言绑定的数字来自三套实现的交叉验证：
| 断言 | 期望值 |
|---|---|
| 行为总条数 | 54,925,330 |
| 四类行为 事件数 / 用户数 | 48,550,713·423,862 / 76,750·31,044 / 3,292,144·424,170 / 3,005,723·233,428 |
| 1111 当天 | 10,582,633 条 / 1,223,354 购买 / UV 424,170 |
| 双十一倍数 | 8.97× 行为 / 88.98× 购买 |
| 老客 / 新客复购率 | 6.40%（211,874 样本）/ 4.90%（48,990 样本） |
| 品类 TOP1 / 累计 TOP10 | cat_1213 95,353 次 / 23.21% |
| 商家 TOP1 | seller 3828，18,877 次、11,093 买家 |
| 预测（34176 × 4356） | 0.166615 ± 0.000001 |

数据库不可用时集成测试模块 **skip 而不是 fail**——环境问题不该被误判成代码回归。

#### 环境自检

换机器 / 重装后先跑这个，一把定位环境问题：

```powershell
.\.venv\Scripts\python.exe python\check_env.py
```

检查 15 项：Python 版本、9 个关键依赖、Node 与前端产物、原始与清洗数据完整性、MySQL 端口与库内容（会核对 `fact_user_log` 是否 54,925,330 行）、模型产物、PowerShell 执行策略、**启动脚本编码**（`.ps1` 必须带 BOM、`.cmd` 必须纯 ASCII + CRLF——这两个坑都踩过）。

有阻塞项返回退出码 1，可直接用在部署脚本里做前置检查。

### 8.8 单端口部署（Phase 14）

演示时不想开两个服务，可以把前端构建产物挂到 FastAPI 上，一个地址同时提供页面和接口：

```powershell
cd frontend
npm run build          # 产物在 frontend/dist
cd ..
.\start_api.cmd        # 只起这一个
```

然后打开 **<http://127.0.0.1:8000>** —— 页面和接口在同一个端口。

后端会自动做三件事（见 `api/main.py` 末尾）：

| 路径 | 行为 |
|---|---|
| `/` | 返回 `frontend/dist/index.html`；若未构建则返回 503 并提示构建命令 |
| `/assets/*` | 由 `StaticFiles` 提供带哈希的 JS/CSS |
| 其他任意路径 | SPA 兜底，返回 `index.html`（带路径穿越防护） |
| `/api/*` | **不会**被兜底吞掉，未命中直接 404 + JSON 说明 |

演示流程就三步（或者直接双击 `start_all.cmd`）：

```powershell
.\start_mysql.cmd     # 窗口 1：数据库
.\start_api.cmd       # 窗口 2：后端 + 页面
# 浏览器打开 http://127.0.0.1:8000
```

开发时仍可用 `.\start_frontend.cmd`（Vite，5173，带热更新，`/api` 代理到 8000）。

### 8.9 导出 Power BI 数据（Phase 9）

```powershell
.\.venv\Scripts\python.exe python\export_bi.py
```

约 2.3 分钟，产出 9 张扁平 CSV 到 `outputs/bi/`，Power BI 直接读文件即可，不用装 MySQL 连接器：

| 文件 | 行数 | 粒度 |
|---|---|---|
| `bi_dim_date.csv` | 186 | 一天 |
| `bi_daily.csv` | 186 | 一天（含四类行为分解、购买率） |
| `bi_action_summary.csv` | 4 | 一种行为 |
| `bi_category.csv` | 1,324 | 一个品类（含累计占比、排名） |
| `bi_seller.csv` | 4,995 | 一个商家（含累计占比、排名） |
| `bi_segments.csv` | 2 | 一个用户分层 |
| `bi_merchant_health.csv` | 1,993 | 一个商家（含小样本过滤标记） |
| `bi_label_distribution.csv` | 2 | 一个标签 |
| `bi_predictions_test.csv` | 261,477 | 一个样本对（概率 + 十分位） |

建模建议、推荐页面和**指标口径与限制**见 [docs/bi_export.md](docs/bi_export.md)。

导出后核对过的一致性：每日合计 54,925,330 事件 / 3,292,144 购买、1111 单日 10,582,633 / UV 424,170、品类 TOP1 cat_1213 95,353、商家 TOP1 seller 3828 18,877 / 11,093 买家、预测概率均值 0.0610。

### 8.10 生成 Excel 看板

```powershell
.\.venv\Scripts\python.exe python\build_excel_dashboard.py
```

产出 `dashboard/tmall_analytics.xlsx`，**双击即可打开，不需要装 Power BI 或起服务**。六个工作表：

| 工作表 | 内容 |
|---|---|
| 核心指标 | 9 项数据指标 + 7 项模型指标，每项附口径说明 |
| 每日趋势 | 186 天明细 + 对数轴折线图（线性轴会被 1111 的 1,058 万条压平） |
| 行为结构 | 四类行为的件数与去重用户数 + 柱状图 |
| 品类与商家 TOP10 | 两张排名表 + 品类柱状图，附集中度解读 |
| 用户分层与模型 | 老客/新客复购率、各档入选样本对、去重人数及命中正例 |
| 数据说明 | 10 条口径限制，先看这里再看数字 |

看板数据来自 `outputs/bi/` 的宽表和 `outputs/models/repurchase_model_meta.json`，所以要先跑 8.9 和建模步骤。

**每日趋势（对数轴）**——线性轴会被 1111 单日的 1,058 万条压平，用对数轴才能看清其余 185 天的真实走势；右端骤降是 1112 那 46 行的数据截断尾巴：

![Excel 看板：每日趋势](dashboard/preview_trend.png)

## 9. 这份数据算不出来的东西

严格列出，避免用替代口径硬凑（详见 [docs/metrics.md](docs/metrics.md)）：

| 指标 | 为什么算不出来 |
|---|---|
| GMV / 客单价 / ARPU | 没有金额字段 |
| 会话级转化率、跳出率 | 没有会话 ID |
| 订单量、退款率 | 没有订单号 |
| 留存率 | 没有注册日期，也没有 1111 之后的窗口 |
| 工作日 vs 周末 | 只有 mmdd，没有年份 |
| 小时级流量 | 没有小时字段 |
| 复购间隔（1111 之后） | 日志在 1111 结束 |

## 10. 踩过的坑（都记录了定位过程）

1. **中文计算机名让 mysqld 起不来**：MySQL 安装器把主机名写进 `log-error` / `log-bin` 等配置，非 ASCII 文件名创建失败（`OS errno 2` + `data directory is unusable`）。
2. **带索引装载慢 28 倍**：分区表 + 6 个二级索引逐行插入，20 分钟只进 650 万行（推算 3 小时）。改成「删索引 → 裸装 → 一次 ALTER 重建」后降到 4.83 分钟。
3. **分区白建**：按 `month` 分区时 `date_key` 条件无法裁剪，8 个分区全扫。
4. **PowerShell 5.1 按 GBK 解码无 BOM 的 .ps1**：中文注释吃掉换行符，变量变 `null`，`--datadir` 失效。
5. **`.cmd` 必须 ASCII + CRLF**：LF 换行 + 中文注释会让 cmd.exe 把命令行拆断。

## 11. 真实性约束

- 不编造数据来源、规模、订单量、金额。
- 不编造模型指标；测试集没有标签，就不报任何测试集指标。
- 不把相关性当因果。
- 未完成的功能不宣称已完成。
- 原始 ID 已脱敏，不涉及任何真实用户身份。

## 12. 复现说明

`data/` 目录不入库（体积大且受比赛条款约束）。复现时从天池下载原始数据放到 `data/raw/tmall/data_format1/`，按 §8 顺序执行即可。

已提供模型、报告和 Excel 看板。无需数据库即可查看报告、看板及 `/api/model/info`。单对预测接口 `/api/predict` 依赖 MySQL 的行为和画像数据。重建 Excel 只需完整的 `outputs/bi/` 导出与本次模型元数据。

## 13. 许可证

代码采用 [MIT License](LICENSE)。
使用的「天猫复购预测」数据集版权归阿里云天池所有，**不在本许可证范围内**，也未提交到本仓库；使用前请遵守该数据集的原始条款。
