<script setup lang="ts">
import { computed } from 'vue'
import { graph, simState, activeScenario, isSimModified, restoreScenario, usdRate } from '../data'

const props = defineProps<{ runCache?: number | null }>()

const sc = computed(() => activeScenario())
const modified = computed(() => isSimModified())

function snapDiscount(raw: number, min: number, max: number): number {
  const nearestHalf = Math.round(raw * 2) / 2
  const snapped = Math.abs(raw - nearestHalf) <= 0.08 ? nearestHalf : Math.round(raw * 10) / 10
  return Math.max(min, Math.min(max, Number(snapped.toFixed(1))))
}

function snapPercent(raw: number, min: number, max: number): number {
  const nearestFive = Math.round(raw / 5) * 5
  const snapped = Math.abs(raw - nearestFive) <= 1.2 ? nearestFive : Math.round(raw)
  return Math.max(min, Math.min(max, snapped))
}

function onTokenInput(e: Event) {
  const val = snapDiscount(Number((e.target as HTMLInputElement).value), 1, 10)
  simState.discount = Math.abs(val - graph.scenario.discount) < 1e-6 ? null : val
}

function onGpuInput(e: Event) {
  const val = snapDiscount(Number((e.target as HTMLInputElement).value), 1, 12)
  simState.gpuDiscount = Math.abs(val - 10) < 1e-6 ? null : val
}

function onUtilInput(e: Event) {
  const val = snapPercent(Number((e.target as HTMLInputElement).value), 10, 100)
  simState.utilization = val === graph.scenario.utilization ? null : val
}

function onCacheToggle(e: Event) {
  const checked = (e.target as HTMLInputElement).checked
  simState.cacheOverride = checked
  if (checked && simState.cache == null) {
    simState.cache = props.runCache != null ? Math.round(props.runCache) : graph.scenario.cache
  }
}

function onCacheInput(e: Event) {
  simState.cache = snapPercent(Number((e.target as HTMLInputElement).value), 0, 100)
}

function pct(val: number, min: number, max: number) {
  return `${Math.max(0, Math.min(100, ((val - min) / (max - min)) * 100))}%`
}

function fmtFold(v: number) {
  return `${Number.isInteger(v) ? v : v.toFixed(1)} 折`
}

const displayCacheVal = computed(() => {
  if (sc.value.cacheOverride) return sc.value.cache
  return props.runCache != null ? Number(props.runCache.toFixed(1)) : graph.scenario.cache
})
</script>

<template>
  <div class="iw-sim" :class="{ modified }">
    <div class="iw-sim-head">
      <div>
        <strong>临时回本试算</strong>
        <small>{{ modified ? '已调整参数，实时重算中（仅本页内存生效）' : '拖动滑块实时测算回本敏感度，0.5 与整数位支持轻吸附' }}</small>
      </div>
      <div class="iw-sim-actions">
        <div class="iw-cur-switch" :title="`参考汇率 1 USD = ${usdRate()} CNY`">
          <button type="button" :class="{ active: simState.currency === 'CNY' }" @click="simState.currency = 'CNY'">¥ CNY</button>
          <button type="button" :class="{ active: simState.currency === 'USD' }" @click="simState.currency = 'USD'">$ USD</button>
        </div>
        <button v-if="modified" type="button" class="iw-sim-reset" @click="restoreScenario()">恢复默认假设</button>
      </div>
    </div>

    <div class="iw-sim-grid">
      <label class="iw-slider-field">
        <div class="iw-slider-top">
          <span>Token 折扣</span>
          <span class="iw-slider-val" :class="{ changed: sc.discount !== graph.scenario.discount }">
            {{ fmtFold(sc.discount) }}
            <em v-if="sc.discount === graph.scenario.discount">默认</em>
          </span>
        </div>
        <input
          type="range"
          class="iw-range"
          min="1"
          max="10"
          step="0.02"
          :value="sc.discount"
          :style="{ '--pct': pct(sc.discount, 1, 10) }"
          @input="onTokenInput"
        />
        <div class="iw-slider-ticks">
          <span>1 折</span>
          <span>默认 {{ fmtFold(graph.scenario.discount) }}</span>
          <span>10 折</span>
        </div>
      </label>

      <label class="iw-slider-field">
        <div class="iw-slider-top">
          <span>GPU 折扣</span>
          <span class="iw-slider-val" :class="{ changed: sc.gpuDiscount !== 10 }">
            {{ fmtFold(sc.gpuDiscount) }}
            <em v-if="sc.gpuDiscount === 10">原价</em>
            <em v-else-if="sc.gpuDiscount > 10" class="warn">+{{ Math.round((sc.gpuDiscount - 10) * 10) }}%</em>
          </span>
        </div>
        <input
          type="range"
          class="iw-range"
          min="1"
          max="12"
          step="0.02"
          :value="sc.gpuDiscount"
          :style="{ '--pct': pct(sc.gpuDiscount, 1, 12) }"
          @input="onGpuInput"
        />
        <div class="iw-slider-ticks">
          <span>1 折</span>
          <span>原价 10 折</span>
          <span>12 折 (+20%)</span>
        </div>
      </label>

      <label class="iw-slider-field">
        <div class="iw-slider-top">
          <span>机器利用率</span>
          <span class="iw-slider-val" :class="{ changed: sc.utilization !== graph.scenario.utilization }">
            {{ sc.utilization }}%
            <em v-if="sc.utilization === graph.scenario.utilization">默认</em>
          </span>
        </div>
        <input
          type="range"
          class="iw-range"
          min="10"
          max="100"
          step="1"
          :value="sc.utilization"
          :style="{ '--pct': pct(sc.utilization, 10, 100) }"
          @input="onUtilInput"
        />
        <div class="iw-slider-ticks">
          <span>10%</span>
          <span>默认 {{ graph.scenario.utilization }}%</span>
          <span>100%</span>
        </div>
      </label>

      <div class="iw-slider-field" :class="{ disabled: !sc.cacheOverride }">
        <div class="iw-slider-top">
          <label class="iw-check-inline" title="默认直接沿用各最佳实践的实测缓存命中率；勾选后可统一覆盖试算">
            <input type="checkbox" :checked="sc.cacheOverride" @change="onCacheToggle" />
            <span>缓存命中</span>
          </label>
          <span class="iw-slider-val" :class="{ changed: sc.cacheOverride }">
            <template v-if="sc.cacheOverride">{{ sc.cache }}%</template>
            <template v-else-if="runCache != null">{{ Number(runCache.toFixed(2)) }}% <em>实测</em></template>
            <template v-else><em>按实测</em></template>
          </span>
        </div>
        <input
          type="range"
          class="iw-range"
          min="0"
          max="100"
          step="1"
          :disabled="!sc.cacheOverride"
          :value="displayCacheVal"
          :style="{ '--pct': pct(displayCacheVal, 0, 100) }"
          @input="onCacheInput"
        />
        <div class="iw-slider-ticks">
          <span>0%</span>
          <span>{{ sc.cacheOverride ? '已手动覆盖' : '默认按方案实测' }}</span>
          <span>100%</span>
        </div>
      </div>
    </div>
  </div>
</template>
