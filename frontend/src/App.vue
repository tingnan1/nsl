<script setup>
import { computed, onMounted, ref } from 'vue'
import KpiGrid from './components/KpiGrid.vue'
import TrendChart from './components/TrendChart.vue'
import ActionBars from './components/ActionBars.vue'
import Double11Panel from './components/Double11Panel.vue'
import SegmentCards from './components/SegmentCards.vue'
import RankingTable from './components/RankingTable.vue'
import PredictForm from './components/PredictForm.vue'

const overview = ref(null)
const daily = ref([])
const actions = ref([])
const double11 = ref(null)
const segments = ref([])
const categories = ref([])
const sellers = ref([])
const sellerShare = ref(null)
const merchants = ref([])
const errors = ref([])
const model = ref(null)
const selectedBudget = ref('10%')
const budget = computed(() => model.value?.holdout_budgets.find(
  row => row.入选比例 === selectedBudget.value
))
const fmt = n => n.toLocaleString('zh-CN')

async function api(path) {
  const resp = await fetch(path)
  if (!resp.ok) {
    const body = await resp.json().catch(() => ({}))
    throw new Error(`${path} -> ${body.detail || resp.status}`)
  }
  return resp.json()
}

async function load() {
  const tasks = [
    ['model', '/api/model/info', (d) => (model.value = d)],
    ['overview', '/api/overview', (d) => (overview.value = d)],
    ['daily', '/api/daily?start=511&end=1112', (d) => (daily.value = d.rows)],
    ['actions', '/api/actions', (d) => (actions.value = d.rows)],
    ['double11', '/api/double11', (d) => (double11.value = d)],
    ['segments', '/api/segments', (d) => (segments.value = d.rows)],
    ['categories', '/api/top-categories?limit=10', (d) => (categories.value = d.rows)],
    ['sellers', '/api/top-sellers?limit=10', (d) => {
      sellers.value = d.rows
      const purchases = d.rows.reduce((sum, row) => sum + row.purchases, 0)
      sellerShare.value = d.total_purchases ? (100 * purchases / d.total_purchases).toFixed(2) : null
    }],
    ['merchants', '/api/merchant-health?limit=10', (d) => (merchants.value = d.rows)],
  ]
  await Promise.all(
    tasks.map(async ([name, path, apply]) => {
      try {
        apply(await api(path))
      } catch (e) {
        errors.value.push(`${name}: ${e.message}`)
      }
    })
  )
}

const categoryCols = [
  { key: 'cat_id', label: '品类 ID', mono: true },
  { key: 'purchases', label: '购买事件', type: 'number' },
  { key: 'share_pct', label: '占比', type: 'pct' },
  { key: 'cumulative_pct', label: '累计占比', type: 'pct' },
]

const sellerCols = [
  { key: 'seller_id', label: '商家 ID', mono: true },
  { key: 'purchases', label: '购买事件', type: 'number' },
  { key: 'buyers', label: '购买用户', type: 'number' },
  { key: 'share_pct', label: '占比', type: 'pct' },
]

const merchantCols = [
  { key: 'merchant_id', label: '商家 ID', mono: true },
  { key: 'samples', label: '官方样本数', type: 'number' },
  { key: 'repurchase', label: '复购样本', type: 'number' },
  { key: 'repurchase_rate', label: '商家复购率', type: 'pct' },
]

onMounted(load)
</script>

<template>
  <div class="app">
    <div class="hero">
      <h1>电商用户行为分析与复购预测看板</h1>
      <p>
        数据源：天猫复购预测公开数据集（阿里云天池），行为日志 54,925,330 行 / 424,170 用户。
        业务指标来自本地 MySQL，模型效果来自按用户划分的验证集。
      </p>
      <p>
        Vue 3 + Vite · FastAPI 后端 · MySQL 8.0 ·
        <a href="/docs" target="_blank" rel="noreferrer">接口文档</a>
      </p>
    </div>

    <div v-if="errors.length" class="caveat">
      <strong>部分数据加载失败：</strong>
      <div v-for="e in errors" :key="e" class="mono" style="margin-top: 4px">{{ e }}</div>
      <div style="margin-top: 6px">
        请确认后端已启动（<span class="mono">start_api.cmd</span>）且 MySQL 正在运行（<span class="mono">start_mysql.cmd</span>）。
      </div>
    </div>

    <div class="caveat">
      <strong>读图前必须知道的口径限制：</strong>
      ① 这份数据的 424,170 个用户全部是 11.11 当天有购买的用户，所以「购买用户占比 100%」没有信息量；
      ② 日志在 1111 结束（1112 仅 46 行），属于数据截断尾巴，<strong>不计入日均</strong>，有效窗口为 185 天；
      ③ 没有会话 ID / 订单号 / 金额，因此不存在会话级转化率、客单价、GMV；
      ④ 只有 mmdd 没有年份，所以没有工作日/周末维度。
    </div>

    <section class="section">
      <div class="section-head">
        <h2>全局概览</h2>
        <span class="hint">/api/overview</span>
      </div>
      <KpiGrid :overview="overview" />
    </section>

    <section class="section">
      <div class="section-head">
        <h2>每日行为趋势</h2>
        <span class="hint">/api/daily · 对数纵轴</span>
      </div>
      <div class="card">
        <TrendChart :rows="daily" metric="events" label="每日行为条数" color="#4c9be8" />
      </div>
      <div class="card" style="margin-top: 14px">
        <TrendChart :rows="daily" metric="purchases" label="每日购买事件" color="#e8834c" />
      </div>
      <div class="note">
        0519 → 0520 有一次 12.22 倍的跳变（18,430 → 225,198 条/天），前 9 天日均仅 21,680 条。
        前 9 天没有点击记录，跨段比较需谨慎。11 月 12 日只有 46 条点击，日均指标按此前 185 天计算。
      </div>
    </section>

    <section class="section">
      <div class="section-head">
        <h2>双十一对比</h2>
        <span class="hint">/api/double11 · 1111 当天 vs 前 7 天均值</span>
      </div>
      <Double11Panel :data="double11" />
    </section>

    <section class="section">
      <div class="section-head">
        <h2>行为结构</h2>
        <span class="hint">/api/actions · 186 天累计</span>
      </div>
      <div class="card">
        <ActionBars :rows="actions" />
      </div>
    </section>

    <section class="section">
      <div class="section-head">
        <h2>用户分层与复购率</h2>
        <span class="hint">/api/segments · 1111 前是否购买</span>
      </div>
      <SegmentCards :rows="segments" />
    </section>

    <section class="section">
      <div class="section-head">
        <h2>品类 TOP 10</h2>
        <span class="hint">/api/top-categories · 帕累托累计</span>
      </div>
      <div class="card">
        <RankingTable :columns="categoryCols" :rows="categories" />
      </div>
      <div class="note">
        <span v-if="categories.length">前十品类合计占全部购买事件的 {{ categories.at(-1).cumulative_pct }}%。</span>
      </div>
    </section>

    <section class="section">
      <div class="section-head">
        <h2>商家 TOP 10</h2>
        <span class="hint">/api/top-sellers</span>
      </div>
      <div class="card">
        <RankingTable :columns="sellerCols" :rows="sellers" />
      </div>
      <div v-if="sellerShare" class="note">前十商家合计占全部购买事件的 {{ sellerShare }}%。</div>
    </section>

    <section class="section">
      <div class="section-head">
        <h2>商家健康度</h2>
        <span class="hint">/api/merchant-health · 已过滤样本量不足的商家</span>
      </div>
      <div class="card">
        <RankingTable :columns="merchantCols" :rows="merchants" />
      </div>
      <div class="note">
        按复购率降序，但已排除样本量 &lt;30 的商家——那批商家里出现过 52.94% 的极端值，
        样本量较小，排名波动可能较大。
      </div>
    </section>

    <section v-if="model && budget" class="section">
      <div class="section-head">
        <h2>复购名单模拟</h2>
        <span class="hint">验证集共 {{ fmt(model.n_holdout_rows) }} 个样本对，涉及 {{ fmt(model.n_holdout_users) }} 名用户</span>
      </div>
      <div class="card">
        <div class="budget-options" role="group" aria-label="按模型分数从高到低选取">
          选取分数最高的
          <button v-for="row in model.holdout_budgets" :key="row.入选比例"
                  :aria-pressed="selectedBudget === row.入选比例"
                  :class="{ secondary: selectedBudget !== row.入选比例 }"
                  @click="selectedBudget = row.入选比例">{{ row.入选比例 }}</button>
        </div>
        <div class="grid cols-4" aria-live="polite">
          <div class="kpi">
            <div class="label">入选样本对</div>
            <div class="value">{{ fmt(budget.入选样本对) }}</div>
            <div class="sub">去重后 {{ fmt(budget.去重用户数) }} 名用户</div>
          </div>
          <div class="kpi">
            <div class="label">命中复购样本对</div>
            <div class="value">{{ fmt(budget.命中正例) }}</div>
            <div class="sub">比随机抽取期望多约 {{ fmt(budget.较随机多命中) }} 对</div>
          </div>
          <div class="kpi">
            <div class="label">入选样本复购率</div>
            <div class="value">{{ (budget.精确率 * 100).toFixed(2) }}%</div>
            <div class="sub">随机基线的 {{ budget.相对随机提升.toFixed(2) }} 倍</div>
          </div>
          <div class="kpi">
            <div class="label">召回率</div>
            <div class="value">{{ (budget.召回率 * 100).toFixed(2) }}%</div>
            <div class="sub">覆盖的复购样本对比例</div>
          </div>
        </div>
        <div class="note">每个样本对代表一名用户和一家商家。这里比较离线排序效果，触达后的增量需通过对照实验验证。</div>
      </div>
    </section>

    <section class="section">
      <div class="section-head">
        <h2>复购概率预测</h2>
        <span class="hint">POST /api/predict · 梯度提升模型</span>
      </div>
      <PredictForm />
    </section>

    <footer v-if="model">
      <div>
        {{ model.model_type }} 验证集 ROC-AUC {{ model.metrics.roc_auc_holdout.toFixed(4) }}，
        AP {{ model.metrics.pr_auc_holdout.toFixed(4) }}。
        按用户分组的五折 ROC-AUC 为 {{ model.metrics.cv_roc_auc_mean.toFixed(4) }}
        ± {{ model.metrics.cv_roc_auc_std.toFixed(4) }}。
      </div>
      <div>{{ model.caveat }}</div>
    </footer>
  </div>
</template>
