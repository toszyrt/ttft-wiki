<script setup lang="ts">
import { computed } from 'vue'
import {
  economics, fmt, getNode, money, planHardware, planHasRent,
  planMetrics, planModel, planRuns, rateMoney, threshold,
} from '../data'
import RoiSimBar from './RoiSimBar.vue'

const props = defineProps<{ id: string; runIdx?: number }>()
const emit = defineEmits<{ (e: 'update:runIdx', idx: number): void }>()

const activeRunIdx = computed({
  get: () => props.runIdx ?? 0,
  set: (v: number) => emit('update:runIdx', v),
})

const plan = computed(() => getNode(props.id)!)
const runs = computed(() => planRuns(plan.value))
const run = computed(() => planMetrics(plan.value, activeRunIdx.value))
const hasRent = computed(() => planHasRent(plan.value))
const eco = computed(() => economics(plan.value, false, activeRunIdx.value))
const hw = computed(() => planHardware(plan.value))
const totalGpus = computed(() => Math.max(1, plan.value.data.nodes * plan.value.data.gpus_per_node))
const fullEco = computed(() =>
  hasRent.value && plan.value.data.gpus_per_node < hw.value.data.count
    ? economics(plan.value, true, activeRunIdx.value)
    : null
)
const model = computed(() => planModel(plan.value))
const dataset = computed(() => getNode(run.value.datasetId))
const protocol = computed(() => getNode(run.value.protocolId))
const harness = computed(() => (run.value.harnessId ? getNode(run.value.harnessId) : null))

const tpsPerGpu = computed(() => run.value.tpsPerGpu ?? (run.value.output_tps / totalGpus.value))
const userSpeed = computed(() => {
  if (run.value.userSpeedTps != null) return run.value.userSpeedTps
  const tpot = run.value.tpot_p95_ms ?? run.value.latency_ms
  return tpot > 0 ? 1000 / tpot : 0
})

const hwCostPerMOutput = computed(() => {
  if (!hasRent.value || !run.value.output_tps) return null
  const monthlyOutTokens = run.value.output_tps * 30 * 86400
  return monthlyOutTokens > 0 ? (eco.value.rent / monthlyOutTokens) * 1e6 : null
})
</script>

<template>
  <div v-if="plan && run">
    <!-- Multi-Run Switcher (only shown when plan has 2+ benchmark runs) -->
    <div v-if="runs.length > 1" class="iw-run-switcher">
      <span class="iw-run-switcher-lbl">评测口径</span>
      <div class="iw-seg">
        <button
          v-for="(r, idx) in runs"
          :key="(r.id || r.protocol || idx) + '-' + idx"
          type="button"
          :class="{ active: activeRunIdx === idx }"
          @click="activeRunIdx = idx"
        >
          {{ r.label || r.window || `口径 #${idx + 1}` }}
        </button>
      </div>
    </div>

    <!-- Clean 5-Column KPI Strip (Classic Pre-Topology Focus) -->
    <div class="iw-kpi-strip iw-kpi-strip--5">
      <div class="iw-kpi-box">
        <small>输出 TPS <span class="iw-muted">（单卡 {{ fmt(tpsPerGpu, tpsPerGpu >= 1000 ? 0 : 1) }}）</span></small>
        <strong class="c-plans">{{ fmt(run.output_tps, run.output_tps >= 10000 ? 0 : 1) }}</strong>
      </div>
      <div class="iw-kpi-box">
        <small>单用户速度 (P95)</small>
        <strong>{{ fmt(userSpeed, 1) }} <span class="iw-kpi-sub">tok/s</span></strong>
      </div>
      <div class="iw-kpi-box">
        <small>TTFT P95 / P99</small>
        <strong>{{ fmt(run.ttft_p95_ms / 1000, 2) }}s <span class="iw-kpi-sub">/ {{ run.ttft_p99_ms ? `${fmt(run.ttft_p99_ms / 1000, 2)}s` : '—' }}</span></strong>
      </div>
      <div class="iw-kpi-box">
        <small>TPOT P95 / P99</small>
        <strong>{{ fmt(run.tpot_p95_ms ?? run.latency_ms, 1) }}ms <span class="iw-kpi-sub">/ {{ run.tpot_p99_ms ? `${fmt(run.tpot_p99_ms, 1)}ms` : '—' }}</span></strong>
      </div>
      <div class="iw-kpi-box">
        <small>输入 TPS / 缓存命中</small>
        <strong class="c-hardware">{{ fmt(run.input_tps / 1e6, 2) }}M <span class="iw-kpi-sub">/ {{ run.cache_hit_rate != null ? `${fmt(run.cache_hit_rate, 1)}%` : '—' }}</span></strong>
      </div>
    </div>

    <div class="iw-meta-line">
      <span>并发 <strong>{{ run.concurrency }}</strong></span>
      <span v-if="run.window">窗口 {{ run.window }}</span>
      <span v-if="dataset">数据集 <a :href="dataset.slug" :data-iw-entry="dataset.id" class="iw-concept">{{ dataset.title }}</a></span>
      <span v-if="protocol">方法 <a :href="protocol.slug" :data-iw-entry="protocol.id" class="iw-concept">{{ protocol.title }}</a></span>
      <span v-if="harness">框架 <a :href="harness.slug" :data-iw-entry="harness.id" class="iw-concept">{{ harness.title }}</a></span>
    </div>

    <template v-if="hasRent">
      <RoiSimBar :run-cache="run.cache_hit_rate" />

      <table class="iw-clean-table">
        <thead>
          <tr>
            <th style="text-align:left;">月度经济性测算（对标官方价：{{ model.title }}）</th>
            <th style="text-align:right;">当前方案</th>
            <th v-if="fullEco" style="text-align:right;">按整机分摊</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>月度硬件租金</td>
            <td class="iw-num">{{ money(eco.rent) }}</td>
            <td v-if="fullEco" class="iw-num">{{ money(fullEco.rent) }}</td>
          </tr>
          <tr v-if="hwCostPerMOutput != null">
            <td>满载纯硬件输出成本（每百万输出 token）</td>
            <td class="iw-num iw-mono">{{ rateMoney(hwCostPerMOutput) }} / M</td>
            <td v-if="fullEco" class="iw-num iw-muted">—</td>
          </tr>
          <tr>
            <td>预计月销售额（含折扣与峰谷权重）</td>
            <td class="iw-num">{{ money(eco.sales) }}</td>
            <td v-if="fullEco" class="iw-num">{{ money(fullEco.sales) }}</td>
          </tr>
          <tr class="iw-cost-highlight-row">
            <td><strong>扣租月余额</strong></td>
            <td class="iw-num" :class="eco.net >= -0.005 ? 'iw-yes' : 'iw-no'">{{ eco.net > 0.005 ? '+' : '' }}{{ money(eco.net) }}</td>
            <td v-if="fullEco" class="iw-num" :class="fullEco.net >= -0.005 ? 'iw-yes' : 'iw-no'">{{ fullEco.net > 0.005 ? '+' : '' }}{{ money(fullEco.net) }}</td>
          </tr>
          <tr>
            <td>保本最低折扣（当前利用率下）</td>
            <td class="iw-num">{{ threshold(eco.minDiscount, 10, ' 折') }}</td>
            <td v-if="fullEco" class="iw-num">{{ threshold(fullEco.minDiscount, 10, ' 折') }}</td>
          </tr>
          <tr>
            <td>保本最低利用率（当前折扣下）</td>
            <td class="iw-num">{{ threshold(eco.minLoad, 100, '%') }}</td>
            <td v-if="fullEco" class="iw-num">{{ threshold(fullEco.minLoad, 100, '%') }}</td>
          </tr>
        </tbody>
      </table>
    </template>
    <p v-else class="iw-muted-note" style="margin-top:16px;">
      当前机型（{{ hw.title }}）未配置参考月租，本页仅展示公开实测性能指标。
    </p>
  </div>
</template>
