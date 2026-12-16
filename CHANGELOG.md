# Changelog

版本号遵循[语义化版本](https://semver.org/lang/zh-CN/)，变更格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)。

## [Unreleased]

### Added

- **一键启动** `start_all.ps1` / `start_all.cmd`：检查 MySQL（没起就自动拉起）→ 等 3306 就绪 → 拉起 API → 等健康检查通过 → 打开浏览器；`-NoBrowser` 可只起服务
- 启动失败时明确指出是哪一步（MySQL 或 API 在 120 秒内未就绪），而不是只丢一句 "Check that MySQL is running"

### Removed

- 两份过程性文档：`docs/ENGINEERING_NOTES.md`（工程工作日志）、`docs/RESUME_BULLETS.md`（求职材料）；内容已在项目报告与简历里沉淀，保留只会让仓库显得杂乱
- 本地中间产物与残留：`outputs/logs/`、`outputs/tables/`（可重建）、`.pytest_cache/`、`.ruff_cache/`、`__pycache__/`、空的 `model/` 目录、`backup/pre-cleanup` 分支

### Changed

- `start_mysql.ps1` 不再硬编码数据目录：默认取项目上级目录下的 `mysql_data` / `mysql_tmp`，可用环境变量 `MYSQL_DATA_DIR` / `MYSQL_TMP_DIR` 覆盖；克隆到别的位置也能直接跑
- 移除启动脚本里残留的本机路径与中文主机名

### Fixed

- MySQL 未启动时直接运行 `start_api.cmd` 会立刻失败且只提示一句检查命令 → 现在 `start_all` 会自动拉起并等待就绪（实测停机后恢复用时 8.6 秒）

## [1.3.0] - 2026-11-25

补上「给人看」和「给人验证」两块：看板预览图、简历表述文档，以及 BI 导出逻辑的测试。

### Added

- **看板预览图** `dashboard/preview_kpi.png`、`dashboard/preview_trend.png`，直接嵌在 README 首屏，不用点开工作簿就能看到核心指标与趋势形态
- **`docs/RESUME_BULLETS.md`**：一句话概述、精简版（3 条）与展开版（5–6 条）简历写法、60 秒口述稿、8 个高频追问的答题要点，以及「不能说的话」红线清单
- **`tests/test_export_bi.py`**：6 项测试覆盖每日宽表的拼装逻辑（mmdd 补零、购买率为百分数、人均条数、`effective` 标记、列顺序、日期维度合并）

### Changed

- `python/export_bi.py` 抽出纯函数 `build_daily_table()`，让这段「算错也不报错」的拼装逻辑可以被单测
- 测试总数 34 → **40**（24 单元 + 16 集成）

## [1.2.0] - 2026-11-25

补齐「对外交付」这一层：可直接打开的 Excel 看板、面向业务动作的洞察文档，
以及 README 的项目亮点与分析问题清单。

### Added

- **Excel 看板** `dashboard/tmall_analytics.xlsx`（6 个工作表）：核心指标、每日趋势（对数轴折线图）、行为结构（柱状图）、品类与商家 TOP10（含集中度解读）、用户分层与模型、数据说明。由 `python/build_excel_dashboard.py` 从 `outputs/bi/` 与模型元信息生成，双击即可打开，不依赖 Power BI 或 Web 服务
- **`docs/BUSINESS_INSIGHTS.md`**：5 条洞察，每条按「发现 / 解释 / 可执行动作 / 可验证指标」四段式组织，并附「结论的使用边界」表，说明每条结论的成立条件与不能推出的东西
- **README 新增「项目亮点」与「具体回答的问题」**：8 个具体问题 + 5 条能力亮点，替代原先的概括式开头

### Changed

- `requirements.txt` 增加 `openpyxl>=3.1`
- Excel 趋势图使用对数纵轴——线性轴会被 1111 单日的 1,058 万条压平，其余 185 天不可见

## [1.1.0] - 2026-11-25

深化模型与数据库两个章节的可信度，补齐交付物一致性测试。

### Added

- **模型稳健性**：5 折 × 3 轮共 15 次重复交叉验证，ROC-AUC **0.6595 ± 0.0038**（范围 0.6501–0.6648），说明 0.66 附近是模型能力而非单次划分的偶然
- **业务价值换算**：在验证集上模拟 1%/5%/10%/20%/50% 触达预算；触达前 10% 时命中 1,133 个真实复购用户，比随机挑选多 654 个（2.37 倍）
- **特征共线性检查**：按特征逐个做线性回归计算 VIF；`seller_buys`(20.60) 与 `seller_buyers`(20.47) 相关系数 0.974，解释了 permutation 重要性为何在两者之间被摊薄
- **SQL 执行计划审计**（`python/explain_audit.py`）：解析 `analysis.sql` 逐条 `EXPLAIN`，支持 `--time` 实测耗时，生成 `phase5_explain_audit.md`。结果 0 问题 / 3 关注 / 8 OK，最慢查询 376 秒
- **交付物一致性测试**（`tests/test_reports.py`）：把报告中已核验的关键数字钉成断言，防止用不完整数据重新生成报告后静默提交
- 新增中间产物：`feature_vif.csv`、`feature_corr_pairs.csv`、`business_value.csv`、`analysis_query_timings.json`

### Changed

- 测试总数 26 → **34**（18 单元 + 16 集成）
- README 新增「执行计划审计」一节，把 59 s → 0.004 s 的物化收益连同实测耗时一起呈现

## [1.0.0] - 2026-11-25

首个完整版本：打通「原始数据 → 清洗 → MySQL 星型模型 → SQL 分析 → 统计建模 → 后端 → 看板」全链路。

### Added

- **数据管道**：数据探针、质量检查、三个小文件清洗、5492 万行日志分块清洗；另有 ID 取值范围实测脚本，用于确定数据库列类型
- **数据库**：星型模型 9 张表（1 事实 + 6 维度 + 2 样本），事实表按 `date_key` 分区；19 项硬性校验脚本；批量导入采用「删除索引 → 装载 → 一次性重建索引」
- **SQL 分析**：窗口函数（`LAG` / `RANK` / `DENSE_RANK` / `ROW_NUMBER` / `SUM() OVER`）、帕累托累计占比、分区裁剪验证，共 11 个分析章节
- **统计与可视化**：pandas 分块聚合 + 15 张图表（对数轴趋势、帕累托、ROC/PR、特征重要性、概率校准等）
- **指标体系**：指标字典（含 9 项无法计算的指标清单）、RF 分层（因数据无金额字段，不做 RFM）、HHI 集中度、商家健康度
- **预测模型**：21 个特征（剔除 3 个零方差特征）→ 梯度提升；ROC-AUC 0.6544、PR-AUC 0.1196、5 折 CV 0.6590 ± 0.0049；Brier 分数 0.05612 与十分位校准表
- **后端**：FastAPI 12 个接口；重聚合物化为 3 张表，`/api/actions` 由 100 秒降至 0.04 秒
- **前端**：Vue 3 + Vite 看板，不依赖图表库（手写 SVG），构建产物 85.6 kB（gzip 34 kB）
- **部署**：单端口部署，FastAPI 同时托管接口与前端构建产物，含 SPA 兜底路由
- **测试**：10 项单元测试（不依赖数据库）+ 16 项集成测试（直连真实数据，断言绑定已核验指标）
- **工具**：免管理员 MySQL 启动脚本、环境自检脚本（15 项检查）、Power BI 数据导出脚本（9 张 CSV）

### Fixed

- 模型产物与测试集预测来自不同训练集版本 → 统一为全量拟合版本，并附元信息 JSON 记录特征、训练规模与两套阈值指标
- 1112 仅有 46 行却计入日均（使日均低估 0.54%）→ 引入 `effective` 标记，日均按 185 天有效窗口计算
- 按 `month` 分区时 `date_key` 查询无法裁剪，`EXPLAIN` 扫描全部 8 个分区 → 改为 `RANGE(date_key)`
- 带索引直接装载耗时过长（20 分钟仅 650 万行，推算约 3 小时）→ 改为先删索引装载，再一次性重建，全量降至 4.83 分钟
- `LOAD DATA` 在含中文的项目路径下报 `OS errno 2` → 改用相对路径
- PowerShell 脚本缺失 BOM 导致变量被解析为 `null` → 统一存为 UTF-8 带 BOM

### Known issues

- Power BI 仪表板（.pbix）需在本机 Power BI Desktop 中制作，仓库仅提供导出数据与建模说明
- 无时间外验证：样本本身不带时间戳，只能用分层随机划分与 5 折交叉验证
- 前端无自动化测试，仅覆盖构建与接口层
- 部署为本地单端口方案，未包含容器化与云上部署配置
