<script setup lang="ts">
import { computed } from 'vue'
import { economics, fmt, getNode, money, planHardware, planHasRent, planMetrics, planModel, resourceLabel, threshold, type EntryNode } from '../data'

const props = defineProps<{ id: string }>()
const matched = computed<EntryNode[]>(() => {
  const n = getNode(props.id)
  if (!n?.planIds?.length) return []
  return n.planIds.map((pid) => getNode(pid)).filter((x): x is EntryNode => Boolean(x))
})

function perGpuTps(p: EntryNode): number {
  const run = planMetrics(p)
  const gpus = Math.max(1, (p.data.nodes || 1) * (p.data.gpus_per_node || 1))
  return run.tpsPerGpu || (run.output_tps || 0) / gpus
}

function userSpeedTps(p: EntryNode): number {
  const run = planMetrics(p)
  const tpot = run.tpot_p95_ms ?? run.latency_ms ?? 0
  return run.userSpeedTps || (tpot > 0 ? 1000 / tpot : 0)
}
</script>

<template>
  <p v-if="!matched.length" class="iw-muted-note">暂未收录对应的自建最佳实践。</p>
  <div v-else class="iw-plan-list">
    <a v-for="p in matched" :key="p.id" :href="p.slug" :data-iw-entry="p.id" class="iw-plan-card">
      <div class="iw-plan-top">
        <div class="iw-row-name">
          <div style="min-width:0;">
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
              <strong class="c-plans">{{ p.title }}</strong>
              <span v-if="planMetrics(p).demo" class="iw-pill-demo">Demo</span>
            </div>
            <small>{{ planModel(p).title }} × {{ planHardware(p).title }}（{{ resourceLabel(p) }}，{{ p.data.routeLabel }}）</small>
          </div>
        </div>
        <div v-if="planHasRent(p)" class="iw-plan-profit">
          <small>扣租月余额</small>
          <strong :class="economics(p).net >= -0.005 ? 'iw-yes' : 'iw-no'">
            {{ economics(p).net > 0.005 ? '+' : '' }}{{ money(economics(p).net) }}
          </strong>
        </div>
        <div v-else class="iw-plan-profit">
          <small>单卡输出效率</small>
          <strong class="c-plans iw-mono">{{ fmt(perGpuTps(p), 0) }} tok/s</strong>
        </div>
        <span class="iw-ed-arrow">›</span>
      </div>
      <div class="iw-plan-stats">
        <div><small>拓扑</small><b>{{ p.data.layout }}</b></div>
        <div><small>输出 TPS</small><b class="c-plans">{{ fmt(planMetrics(p).output_tps, 0) }}</b></div>
        <div><small>TTFT P95</small><b>{{ fmt(planMetrics(p).ttft_p95_ms / 1000, 2) }} s</b></div>
        <div v-if="planHasRent(p)"><small>保本折扣 / 利用率</small><b>{{ threshold(economics(p).minDiscount, 10, ' 折') }} / {{ threshold(economics(p).minLoad, 100, '%') }}</b></div>
        <div v-else><small>单用户速度 (P95)</small><b>{{ fmt(userSpeedTps(p), 1) }} tok/s</b></div>
      </div>
    </a>
  </div>
</template>
