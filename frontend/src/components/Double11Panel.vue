<script setup>
const props = defineProps({
  data: { type: Object, default: null },
})

const fmt = (n) => Number(n).toLocaleString('zh-CN')
const mult = (n) => (n == null ? '—' : Number(n).toFixed(2) + '×')
</script>

<template>
  <div v-if="!data" class="loading">加载中…</div>
  <div v-else>
    <div class="grid cols-3">
      <div class="card kpi">
        <div class="label">行为条数</div>
        <div class="value">{{ mult(data.events_multiple) }}</div>
        <div class="sub">
          {{ fmt(data.prev_events_avg) }} → {{ fmt(data.day_events) }}
        </div>
      </div>
      <div class="card kpi">
        <div class="label">购买事件</div>
        <div class="value" style="color: var(--accent-2)">{{ mult(data.purchases_multiple) }}</div>
        <div class="sub">
          {{ fmt(data.prev_purchases_avg) }} → {{ fmt(data.day_purchases) }}
        </div>
      </div>
      <div class="card kpi">
        <div class="label">活跃用户 UV</div>
        <div class="value">{{ mult(data.uv_multiple) }}</div>
        <div class="sub">
          {{ fmt(data.prev_uv_avg) }} → {{ fmt(data.day_uv) }}
        </div>
      </div>
    </div>
    <div class="note">
      购买事件占全部行为的比例从前七天的
      {{ (data.prev_purchases_avg / data.prev_events_avg * 100).toFixed(2) }}% 升至当天的
      {{ (data.day_purchases / data.day_events * 100).toFixed(2) }}%。同一用户可产生多次事件，不能据此计算用户转化率。
    </div>
  </div>
</template>
