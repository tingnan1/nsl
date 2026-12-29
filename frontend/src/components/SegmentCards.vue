<script setup>
const props = defineProps({
  rows: { type: Array, default: () => [] },
})

const fmt = (n) => Number(n).toLocaleString('zh-CN')
const isOld = (r) => r.segment.includes('老客')
</script>

<template>
  <div v-if="!rows.length" class="loading">加载中…</div>
  <div v-else>
    <div class="grid cols-2">
      <div v-for="r in rows" :key="r.segment" class="card kpi">
        <div class="label">{{ r.segment }}</div>
        <div class="value" :style="{ color: isOld(r) ? 'var(--green)' : 'var(--accent)' }">
          {{ r.repurchase_rate }}<span class="unit">%</span>
        </div>
        <div class="sub">
          {{ fmt(r.samples) }} 个样本对，其中复购 {{ fmt(r.repurchase) }} 对
        </div>
      </div>
    </div>
    <div class="note">
      按双十一前的全站购买记录分组。复购率按用户与商家组合计算，组间差异不能直接解释为因果关系。
    </div>
  </div>
</template>
