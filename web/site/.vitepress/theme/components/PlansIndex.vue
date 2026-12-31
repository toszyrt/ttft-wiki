<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import {
  economics, entriesByType, fmt, getNode, isSimModified, money,
  planHardware, planHasRent, planMetrics, planModel, planTriadKey,
  resourceLabel, threshold, type EntryNode,
} from '../data'
import RoiSimBar from './RoiSimBar.vue'
import ParetoChart from './ParetoChart.vue'

const allPlans = entriesByType('plan')
const datasets = entriesByType('dataset')
const protocols = entriesByType('protocol')
const harnesses = entriesByType('harness')

const viewMode = ref<'list' | 'compare' | 'pareto'>('list')
const showSim = ref(false)
const searchQuery = ref('')
const hwFilter = ref('all')
const realOnly = ref(false)

const compareIds = ref<string[]>(allPlans.slice(0, Math.min(2, allPlans.length)).map((p) => p.id))
const openSlot = ref<number | null>(null)

function onDocClick() { openSlot.value = null }
onMounted(() => document.addEventListener('click', onDocClick))
onUnmounted(() => document.removeEventListener('click', onDocClick))

const simChanged = computed(() => isSimModified())

function isComparing(id: string) { return compareIds.value.includes(id) }

function toggleCompare(id: string, e: Event) {
  e.preventDefault()
  e.stopPropagation()
  const idx = compareIds.value.indexOf(id)
  if (idx >= 0) {
    if (compareIds.value.length > 2) compareIds.value.splice(idx, 1)
  } else if (compareIds.value.length < 4) {
    compareIds.value.push(id)
  } else {
    compareIds.value = [...compareIds.value.slice(0, 3), id]
  }
}

function replaceSlot(slotIdx: number, id: string) {
  const next = [...compareIds.value]
  const existing = next.indexOf(id)
  if (existing >= 0 && existing !== slotIdx) next[existing] = next[slotIdx]
  next[slotIdx] = id
  compareIds.value = next
  openSlot.value = null
}

function addCompareSlot() {
  const next = allPlans.find((p) => !compareIds.value.includes(p.id))
  if (next && compareIds.value.length < 4) compareIds.value.push(next.id)
}

function removeCompareSlot(slotIdx: number) {
  if (compareIds.value.length > 2) compareIds.value.splice(slotIdx, 1)
}

const hwOptions = computed(() => {
  const seen = new Map<string, EntryNode>()
  for (const p of allPlans) seen.set(planHardware(p).id, planHardware(p))
  return [...seen.values()]
})

const filtered = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  return allPlans
    .filter((p) => {
      if (realOnly.value && planMetrics(p).demo) return false
      if (hwFilter.value !== 'all' && p.data.hardwareId !== hwFilter.value) return false
      if (!q) return true
      const hay = `${p.title} ${p.data.code || ''} ${planModel(p).title} ${planHardware(p).title} ${p.data.layout} ${p.data.routeLabel}`.toLowerCase()
      return hay.includes(q)
    })
    .sort((a, b) => Date.parse(b.data.date || '') - Date.parse(a.data.date || '') || (b.title < a.title ? -1 : b.title > a.title ? 1 : 0))
})

// Group plans cleanly by Model so the Right Floating TOC scales cleanly to 100+ plans
const modelGroups = computed(() => {
  const map = new Map<string, { key: string; model: EntryNode; plans: EntryNode[] }>()
  for (const p of filtered.value) {
    const m = planModel(p)
    if (!map.has(m.id)) {
      map.set(m.id, { key: m.data.modelKey || m.id.replace(/[:/]/g, '-'), model: m, plans: [] })
    }
    map.get(m.id)!.plans.push(p)
  }
  return [...map.values()]
})

function formatRouter(p: EntryNode): string {
  const r = p.data.config?.router
  if (typeof r === 'string' && r.trim()) return r
  if (r && typeof r === 'object') {
    const parts = [r.policy, r.decode_policy || r.balanced_by].filter(Boolean)
    if (parts.length) return parts.join(' / ')
  }
  return p.data.routeLabel || '—'
}

const compared = computed(() =>
  compareIds.value
    .map((id) => getNode(id))
    .filter((x): x is EntryNode => Boolean(x))
    .map((p) => {
      const run = planMetrics(p)
      const totalGpus = p.data.nodes * p.data.gpus_per_node
      const tpot = run.tpot_p95_ms ?? run.latency_ms
      return {
        p,
        m: planModel(p),
        h: planHardware(p),
        run,
        hasRent: planHasRent(p),
        eco: economics(p),
        tpsPerGpu: totalGpus > 0 ? run.output_tps / totalGpus : 0,
        userSpeed: tpot > 0 ? 1000 / tpot : 0,
        triad: planTriadKey(run),
        router: formatRouter(p),
      }
    })
)

const triadsAligned = computed(() => {
  const set = new Set(compared.value.map((x) => x.triad))
  return set.size <= 1
})

const hasAnyDemoCompared = computed(() => compared.value.some((x) => x.run.demo))

function bestIdx(values: number[], higherIsBetter: boolean): number {
  if (values.length < 2) return -1
  let best = -1
  let bestVal = higherIsBetter ? -Infinity : Infinity
  for (let i = 0; i < values.length; i++) {
    const v = values[i]
    if (!Number.isFinite(v)) continue
    if ((higherIsBetter && v > bestVal) || (!higherIsBetter && v < bestVal)) {
      bestVal = v
      best = i
    }
  }
  return values.every((v) => Math.abs(v - bestVal) < 1e-6) ? -1 : best
}

const winners = computed(() => {
  const c = compared.value
  const aligned = triadsAligned.value
  return {
    output: aligned ? bestIdx(c.map((x) => x.run.output_tps), true) : -1,
    perGpu: aligned ? bestIdx(c.map((x) => x.tpsPerGpu), true) : -1,
    ttft: aligned ? bestIdx(c.map((x) => x.run.ttft_p95_ms), false) : -1,
    tpot: aligned ? bestIdx(c.map((x) => x.run.tpot_p95_ms ?? x.run.latency_ms), false) : -1,
    net: aligned && c.every((x) => x.hasRent) ? bestIdx(c.map((x) => x.eco.net), true) : -1,
    minDiscount: aligned && c.every((x) => x.hasRent) ? bestIdx(c.map((x) => x.eco.minDiscount), false) : -1,
  }
})

function tpsShort(p: EntryNode): string {
  const v = planMetrics(p).output_tps
  return v >= 1000 ? `${fmt(v / 1000, 1)}k` : fmt(v, 0)
}

function perGpuShort(p: EntryNode): string {
  const total = p.data.nodes * p.data.gpus_per_node
  const v = total > 0 ? planMetrics(p).output_tps / total : 0
  return v >= 1000 ? `${fmt(v / 1000, 1)}k` : fmt(v, 0)
}
</script>

<template>
  <!-- Calm Single-Line Standards Triad Bar -->
  <p class="iw-calm-lead">
    共 <strong>{{ allPlans.length }}</strong> 套已验证推理方案，按开源模型分组；当前评测基准：
    <template v-for="(d, i) in datasets" :key="d.id"><span v-if="i > 0"> / </span><a :href="d.slug" :data-iw-entry="d.id" class="iw-concept">{{ d.title }}</a></template>
    <span>；</span>
    <template v-for="(pr, i) in protocols" :key="pr.id"><span v-if="i > 0"> / </span><a :href="pr.slug" :data-iw-entry="pr.id" class="iw-concept">{{ pr.title }}</a></template>
    <template v-if="harnesses.length">
      <span>；</span>
      <template v-for="(h, i) in harnesses" :key="h.id"><span v-if="i > 0"> / </span><a :href="h.slug" :data-iw-entry="h.id" class="iw-concept">{{ h.title }}</a></template>
    </template>
    <span>。</span>
    <a :href="$u('/router/')" class="iw-cat-hub-jump">路由与 PD 实测看板 →</a>
  </p>

  <!-- Quiet 2-Row Mode + Filter Toolbar -->
  <div class="iw-plans-toolbar iw-plans-toolbar--clean">
    <div class="iw-plans-bar-top">
      <div class="iw-seg">
        <button type="button" :class="{ active: viewMode === 'list' }" @click="viewMode = 'list'">
          方案目录 ({{ filtered.length }})
        </button>
        <button type="button" :class="{ active: viewMode === 'compare' }" @click="viewMode = 'compare'">
          并排对比 ({{ compareIds.length }})
        </button>
        <button type="button" :class="{ active: viewMode === 'pareto' }" @click="viewMode = 'pareto'">
          帕累托前沿
        </button>
      </div>

      <input
        v-if="viewMode === 'list'"
        v-model="searchQuery"
        type="search"
        class="iw-plans-search iw-plans-search--wide"
        placeholder="筛选方案名 / 机型 / 拓扑..."
        aria-label="筛选最佳实践"
      />

      <button
        type="button"
        class="iw-sim-toggle-btn"
        :class="{ active: showSim || simChanged }"
        @click="showSim = !showSim"
      >
        {{ showSim ? '收起回本试算 ▴' : (simChanged ? '回本试算（已调参）▾' : '回本试算 ▾') }}
      </button>
    </div>

    <div v-if="viewMode === 'list'" class="iw-plans-hw-pills iw-plans-bar-sub">
      <button type="button" :class="{ active: hwFilter === 'all' }" @click="hwFilter = 'all'">全部机型</button>
      <button v-for="h in hwOptions" :key="h.id" type="button" :class="{ active: hwFilter === h.id }" @click="hwFilter = h.id">
        {{ h.title }}
      </button>
      <span class="iw-plans-bar-sep" aria-hidden="true">|</span>
      <button type="button" :class="{ active: realOnly }" @click="realOnly = !realOnly">
        {{ realOnly ? '✓ 仅正式实测' : '仅正式实测' }}
      </button>
    </div>
  </div>

  <div v-if="showSim" class="iw-sim-drawer">
    <RoiSimBar />
  </div>

  <!-- VIEW 1: Calm Model-Grouped Plan Directory (Right TOC automatically lists each Model!) -->
  <div v-if="viewMode === 'list'" class="iw-calm-sections">
    <p v-if="!modelGroups.length" class="iw-muted-note">没有匹配当前筛选条件的方案。</p>

    <section v-for="g in modelGroups" :key="g.model.id" class="iw-calm-sec">
      <div class="iw-calm-sec-head">
        <h2 :id="g.key" class="iw-calm-h2">{{ g.model.title }}</h2>
        <span class="iw-calm-count">{{ g.plans.length }}</span>
        <a :href="g.model.slug" :data-iw-entry="g.model.id" class="iw-calm-more">模型详情 ›</a>
      </div>

      <div class="iw-calm-plan-list">
        <a v-for="p in g.plans" :key="p.id" :href="p.slug" :data-iw-entry="p.id" class="iw-calm-plan-row">
          <div class="iw-calm-plan-id">
            <div class="iw-calm-plan-name-line">
              <strong class="c-plans">{{ p.title }}</strong>
              <span v-if="planMetrics(p).demo" class="iw-pill-demo">Demo</span>
            </div>
            <small>{{ planHardware(p).title }} {{ resourceLabel(p) }}（{{ p.data.layout }}） · <code style="font-size:11px;">{{ p.data.code }}</code></small>
          </div>

          <div class="iw-calm-plan-kpis">
            <div>
              <small>输出 / 单卡 TPS</small>
              <b class="iw-mono c-plans">{{ tpsShort(p) }} <span class="iw-muted" style="font-weight:500;">/ {{ perGpuShort(p) }}</span></b>
            </div>
            <div>
              <small>扣租月余额</small>
              <b v-if="planHasRent(p)" class="iw-mono" :class="economics(p).net >= -0.005 ? 'iw-yes' : 'iw-no'">
                {{ economics(p).net > 0.005 ? '+' : '' }}{{ money(economics(p).net) }}
              </b>
              <b v-else class="iw-mono iw-muted">仅性能</b>
            </div>
          </div>

          <button
            type="button"
            class="iw-cmp-toggle"
            :class="{ active: isComparing(p.id) }"
            :title="isComparing(p.id) ? '已加入并排对比' : '加入并排对比'"
            @click="toggleCompare(p.id, $event)"
          >
            {{ isComparing(p.id) ? '✓ 对比' : '+ 对比' }}
          </button>
          <span class="iw-calm-arrow" aria-hidden="true">›</span>
        </a>
      </div>
    </section>
  </div>

  <!-- VIEW 2: Focused Side-by-Side Comparison Tab -->
  <div v-else-if="viewMode === 'compare'">
    <div class="iw-cmp-section-head" style="margin-top:8px;">
      <small style="color:var(--vp-c-text-3);font-size:13px;">点击表头切换任意方案，支持 2–4 套同屏对比（绿色标记当前领先项）</small>
      <button
        v-if="compareIds.length < allPlans.length && compareIds.length < 4"
        type="button"
        class="iw-btn-ghost"
        @click="addCompareSlot"
      >
        + 添加对比列 ({{ compareIds.length }}/{{ Math.min(4, allPlans.length) }})
      </button>
    </div>

    <div v-if="!triadsAligned" class="iw-demo-banner" style="margin:10px 0;">
      <strong>评测口径未对齐</strong>：当前选中的方案使用了不同的数据集、测试协议或压测框架版本，已自动关闭吞吐/延迟领先标记，请结合具体口径阅读。
    </div>
    <div v-else-if="hasAnyDemoCompared" class="iw-demo-banner" style="margin:10px 0;">
      <strong>含演示口径数据</strong>：当前并排对比中包含标注为 Demo 的方案，经济性与吞吐结论请以正式实测为准。
    </div>

    <div class="iw-cmp-wrap">
      <table class="iw-cmp-table">
        <thead>
          <tr>
            <th class="iw-cmp-label-col">对比维度</th>
            <th v-for="(item, idx) in compared" :key="item.p.id + '-' + idx" class="iw-cmp-plan-th">
              <div class="iw-cmp-th-inner" @click.stop>
                <button type="button" class="iw-cmp-dropdown-btn" @click="openSlot = openSlot === idx ? null : idx">
                  <span class="iw-cmp-th-name iw-mono">{{ item.p.title }}</span>
                  <span class="iw-cmp-caret">▾</span>
                </button>
                <button v-if="compared.length > 2" type="button" class="iw-cmp-close" title="移除此列" @click="removeCompareSlot(idx)">×</button>
                <div v-if="openSlot === idx" class="iw-cmp-menu">
                  <button
                    v-for="cand in allPlans"
                    :key="cand.id"
                    type="button"
                    class="iw-cmp-menu-item"
                    :class="{ current: cand.id === item.p.id }"
                    @click="replaceSlot(idx, cand.id)"
                  >
                    <span class="iw-mono">{{ cand.title }}</span>
                    <small>{{ resourceLabel(cand) }}</small>
                  </button>
                </div>
              </div>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td class="iw-cmp-dim">模型 × 机型</td>
            <td v-for="item in compared" :key="'mh-' + item.p.id">
              <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
                <a :href="item.m.slug" :data-iw-entry="item.m.id" class="iw-concept c-models">{{ item.m.title }}</a>
                <span class="iw-muted">×</span>
                <a :href="item.h.slug" :data-iw-entry="item.h.id" class="iw-concept c-hardware">{{ item.h.title }}</a>
              </div>
            </td>
          </tr>
          <tr>
            <td class="iw-cmp-dim">规模与拓扑</td>
            <td v-for="item in compared" :key="'sc-' + item.p.id">
              <strong>{{ resourceLabel(item.p) }}</strong>
              <span class="iw-muted" style="margin-left:6px;font-size:12.5px;">{{ item.p.data.layout }}</span>
            </td>
          </tr>
          <tr>
            <td class="iw-cmp-dim">输入 TPS / 缓存命中</td>
            <td v-for="item in compared" :key="'in-' + item.p.id" class="iw-mono">
              {{ fmt(item.run.input_tps, 0) }} <span class="iw-muted">/ {{ item.run.cache_hit_rate != null ? `${fmt(item.run.cache_hit_rate, 2)}%` : '—' }}</span>
            </td>
          </tr>
          <tr>
            <td class="iw-cmp-dim">输出总吞吐 / 单卡效率</td>
            <td v-for="(item, idx) in compared" :key="'out-' + item.p.id" class="iw-mono" :class="{ 'iw-cmp-win': winners.output === idx || winners.perGpu === idx }">
              <strong>{{ fmt(item.run.output_tps, item.run.output_tps >= 10000 ? 0 : 1) }}</strong>
              <span class="iw-muted"> / {{ fmt(item.tpsPerGpu, item.tpsPerGpu >= 1000 ? 0 : 1) }} tok/s·GPU</span>
            </td>
          </tr>
          <tr>
            <td class="iw-cmp-dim">单用户速度 (P95)</td>
            <td v-for="item in compared" :key="'usr-' + item.p.id" class="iw-mono">
              <strong>{{ fmt(item.userSpeed, 1) }}</strong> <span class="iw-muted">tok/s</span>
            </td>
          </tr>
          <tr>
            <td class="iw-cmp-dim">TTFT P95 / P99</td>
            <td v-for="(item, idx) in compared" :key="'ttft-' + item.p.id" class="iw-mono" :class="{ 'iw-cmp-win': winners.ttft === idx }">
              <strong>{{ fmt(item.run.ttft_p95_ms / 1000, 2) }} s</strong> <span class="iw-muted">/ {{ item.run.ttft_p99_ms ? `${fmt(item.run.ttft_p99_ms / 1000, 2)} s` : '—' }}</span>
            </td>
          </tr>
          <tr>
            <td class="iw-cmp-dim">TPOT P95 / P99</td>
            <td v-for="(item, idx) in compared" :key="'tpot-' + item.p.id" class="iw-mono" :class="{ 'iw-cmp-win': winners.tpot === idx }">
              <strong>{{ fmt(item.run.tpot_p95_ms ?? item.run.latency_ms, 2) }} ms</strong> <span class="iw-muted">/ {{ item.run.tpot_p99_ms ? `${fmt(item.run.tpot_p99_ms, 2)} ms` : '—' }}</span>
            </td>
          </tr>
          <tr>
            <td class="iw-cmp-dim">月租 / 预计月售</td>
            <td v-for="item in compared" :key="'rs-' + item.p.id" class="iw-mono">
              <template v-if="item.hasRent">{{ money(item.eco.rent) }} <span class="iw-muted">/ {{ money(item.eco.sales) }}</span></template>
              <span v-else class="iw-muted">未配月租</span>
            </td>
          </tr>
          <tr>
            <td class="iw-cmp-dim">扣租月余额</td>
            <td v-for="(item, idx) in compared" :key="'net-' + item.p.id" class="iw-mono" :class="[item.hasRent ? (item.eco.net >= -0.005 ? 'iw-yes' : 'iw-no') : 'iw-muted', { 'iw-cmp-win': winners.net === idx }]">
              <template v-if="item.hasRent">{{ item.eco.net > 0.005 ? '+' : '' }}{{ money(item.eco.net) }}</template>
              <template v-else>—</template>
            </td>
          </tr>
          <tr>
            <td class="iw-cmp-dim">保本折扣 / 利用率</td>
            <td v-for="(item, idx) in compared" :key="'be-' + item.p.id" class="iw-mono" :class="{ 'iw-cmp-win': winners.minDiscount === idx }">
              <template v-if="item.hasRent">{{ threshold(item.eco.minDiscount, 10, ' 折') }} <span class="iw-muted">/ {{ threshold(item.eco.minLoad, 100, '%') }}</span></template>
              <span v-else class="iw-muted">—</span>
            </td>
          </tr>
          <tr>
            <td class="iw-cmp-dim">路由与详情</td>
            <td v-for="item in compared" :key="'rt-' + item.p.id">
              <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;">
                <span style="font-size:12.5px;">{{ item.router }}</span>
                <a :href="item.p.slug" style="font-size:12.5px;font-weight:600;text-decoration:none;white-space:nowrap;">详情 →</a>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>

  <!-- VIEW 3: Interactive Pareto Frontier Chart (tok/s/GPU vs tok/s/user) -->
  <div v-else>
    <ParetoChart />
  </div>
</template>
