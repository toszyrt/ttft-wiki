<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vitepress'
import {
  entriesByType, fmt, getNode, planHardware, planModel, planRuns,
  planTriadKey, resourceLabel, type EntryNode,
} from '../data'
import { computeParetoFrontier } from '../planner'

interface ParetoPoint {
  key: string
  plan: EntryNode
  model: EntryNode
  hw: EntryNode
  run: Record<string, any>
  runIdx: number
  triadKey: string
  x: number // tok/s/user
  y: number // tok/s/GPU
  totalTps: number
  tpotMs: number
  ttftSec: number
  demo: boolean
  label: string
  color: string
}

const router = useRouter()

const HW_COLORS: Record<string, string> = {
  'hardware:b300': '#d4481e',
  'hardware:b200': '#0c7c59',
  'hardware:h200': '#1c3a78',
  'hardware:h100': '#3b5399',
  'hardware:h20-141': '#256085',
  'hardware:h20-96': '#396b8c',
  'hardware:a800': '#526178',
  'hardware:rtx5090': '#b8621c',
  'hardware:rtx4090': '#8c5630',
}

function hwColor(hwId: string): string {
  return HW_COLORS[hwId] || '#1c3a78'
}

const allPoints = computed<ParetoPoint[]>(() => {
  const pts: ParetoPoint[] = []
  for (const p of entriesByType('plan')) {
    const hw = planHardware(p)
    const model = planModel(p)
    const totalGpus = Math.max(1, (p.data.nodes || 1) * (p.data.gpus_per_node || 1))
    const runs = planRuns(p)
    runs.forEach((run, runIdx) => {
      const tpot = Number(run.tpot_p95_ms ?? run.latency_ms ?? 0)
      const outTps = Number(run.output_tps ?? 0)
      if (!(tpot > 0 && outTps > 0)) return
      const x = 1000 / tpot
      const y = outTps / totalGpus
      const shortRun = runs.length > 1 && run.label ? ` · ${String(run.label).split('（')[0].slice(0, 14)}` : ''
      pts.push({
        key: `${p.id}#${runIdx}`,
        plan: p,
        model,
        hw,
        run,
        runIdx,
        triadKey: planTriadKey(run),
        x,
        y,
        totalTps: outTps,
        tpotMs: tpot,
        ttftSec: Number(run.ttft_p95_ms || 0) / 1000,
        demo: Boolean(run.demo),
        label: `${hw.shortTitle || hw.title}${shortRun}`,
        color: hwColor(hw.id),
      })
    })
  }
  return pts
})

interface TriadGroup {
  key: string
  datasetTitle: string
  protocolTitle: string
  harnessTitle: string
  label: string
  points: ParetoPoint[]
  realCount: number
}

const triadGroups = computed<TriadGroup[]>(() => {
  const map = new Map<string, ParetoPoint[]>()
  for (const pt of allPoints.value) {
    if (!map.has(pt.triadKey)) map.set(pt.triadKey, [])
    map.get(pt.triadKey)!.push(pt)
  }
  const groups: TriadGroup[] = []
  for (const [key, points] of map.entries()) {
    const [dsId, prId, hId] = key.split('|')
    const ds = getNode(`dataset:${dsId}`)?.title || dsId || '默认数据集'
    const pr = getNode(`protocol:${prId}`)?.title || prId || '默认协议'
    const hr = getNode(`harness:${hId}`)?.title || hId || ''
    groups.push({
      key,
      datasetTitle: ds,
      protocolTitle: pr,
      harnessTitle: hr,
      label: `${ds} · ${pr}`,
      points,
      realCount: points.filter((p) => !p.demo).length,
    })
  }
  return groups.sort((a, b) => b.realCount - a.realCount || b.points.length - a.points.length || a.label.localeCompare(b.label))
})

const selectedTriad = ref<string>('')
const hideDemo = ref<boolean>(false)
const logY = ref<boolean>(false)
const activeKey = ref<string>('')

watch(
  triadGroups,
  (gs) => {
    if (gs.length && !gs.some((g) => g.key === selectedTriad.value)) {
      selectedTriad.value = gs[0].key
    }
  },
  { immediate: true }
)

const activeGroup = computed(() => triadGroups.value.find((g) => g.key === selectedTriad.value) || triadGroups.value[0] || null)

const visiblePoints = computed<ParetoPoint[]>(() => {
  const pts = activeGroup.value?.points || []
  return hideDemo.value ? pts.filter((p) => !p.demo) : pts
})

// Pareto frontier ONLY connects verified non-demo points
const frontierPoints = computed<ParetoPoint[]>(() =>
  computeParetoFrontier(visiblePoints.value.filter((p) => !p.demo))
)
const frontierKeys = computed(() => new Set(frontierPoints.value.map((p) => p.key)))

// Chart dimensions
const W = 840
const H = 410
const PAD = { top: 30, right: 34, bottom: 54, left: 76 }
const plotW = W - PAD.left - PAD.right
const plotH = H - PAD.top - PAD.bottom

function niceBounds(vals: number[], minFloor = 0): [number, number] {
  if (!vals.length) return [0, 100]
  const lo = Math.min(...vals)
  const hi = Math.max(...vals)
  if (Math.abs(hi - lo) < 1e-6) {
    const pad = Math.max(lo * 0.25, 10)
    return [Math.max(minFloor, lo - pad), hi + pad]
  }
  const span = hi - lo
  return [Math.max(minFloor, lo - span * 0.16), hi + span * 0.18]
}

const xBounds = computed<[number, number]>(() => {
  const xs = visiblePoints.value.map((p) => p.x)
  const [lo, hi] = niceBounds(xs, 0)
  // Give a slightly wider minimum span when points cluster tightly around e.g. 50 tok/s
  if (hi - lo < 12) {
    const mid = (lo + hi) / 2
    return [Math.max(0, mid - 8), mid + 8]
  }
  return [lo, hi]
})

const yBounds = computed<[number, number]>(() => {
  const ys = visiblePoints.value.map((p) => p.y)
  if (logY.value && ys.length) {
    const lo = Math.max(10, Math.min(...ys) * 0.7)
    const hi = Math.max(...ys) * 1.45
    return [lo, hi]
  }
  const [, hi] = niceBounds(ys, 0)
  return [0, hi]
})

function sx(val: number): number {
  const [lo, hi] = xBounds.value
  const t = (val - lo) / Math.max(1e-6, hi - lo)
  return PAD.left + Math.max(0, Math.min(1, t)) * plotW
}

function sy(val: number): number {
  const [lo, hi] = yBounds.value
  let t: number
  if (logY.value) {
    const lLo = Math.log10(Math.max(1, lo))
    const lHi = Math.log10(Math.max(lo + 1, hi))
    t = (Math.log10(Math.max(1, val)) - lLo) / Math.max(1e-6, lHi - lLo)
  } else {
    t = (val - lo) / Math.max(1e-6, hi - lo)
  }
  return PAD.top + (1 - Math.max(0, Math.min(1, t))) * plotH
}

const xTicks = computed(() => {
  const [lo, hi] = xBounds.value
  const count = 5
  return Array.from({ length: count }, (_, i) => {
    const v = lo + ((hi - lo) * i) / (count - 1)
    return { v, px: sx(v), label: v >= 100 ? fmt(v, 0) : fmt(v, 1) }
  })
})

const yTicks = computed(() => {
  const [lo, hi] = yBounds.value
  if (logY.value) {
    const lLo = Math.log10(Math.max(1, lo))
    const lHi = Math.log10(Math.max(lo + 1, hi))
    const count = 5
    return Array.from({ length: count }, (_, i) => {
      const v = Math.pow(10, lLo + ((lHi - lLo) * i) / (count - 1))
      return { v, py: sy(v), label: v >= 1000 ? `${fmt(v / 1000, 1)}k` : fmt(v, 0) }
    })
  }
  const count = 5
  return Array.from({ length: count }, (_, i) => {
    const v = lo + ((hi - lo) * i) / (count - 1)
    return { v, py: sy(v), label: v >= 1000 ? `${fmt(v / 1000, 1)}k` : fmt(v, 0) }
  })
})

// Compute plotted points with gentle vertical label collision avoidance
const plotted = computed(() => {
  const raw = visiblePoints.value.map((pt) => ({
    pt,
    cx: sx(pt.x),
    cy: sy(pt.y),
    isFrontier: frontierKeys.value.has(pt.key),
    dx: 11,
    dy: -10,
    anchor: 'start' as 'start' | 'end',
  }))

  // Flip label to left if close to right margin
  for (const item of raw) {
    if (item.cx > W - PAD.right - 135) {
      item.dx = -11
      item.anchor = 'end'
    }
    if (item.cy < PAD.top + 28) {
      item.dy = 16
    }
  }

  // Nudge colliding labels apart
  raw.sort((a, b) => a.cy - b.cy)
  for (let i = 1; i < raw.length; i++) {
    const prev = raw[i - 1]
    const cur = raw[i]
    if (Math.abs(cur.cx - prev.cx) < 110 && Math.abs((cur.cy + cur.dy) - (prev.cy + prev.dy)) < 18) {
      cur.dy = prev.dy + 19
    }
  }
  return raw
})

// Connect multiple runs from the same plan with a subtle dashed trajectory path
const planTrajectories = computed(() => {
  const byPlan = new Map<string, ParetoPoint[]>()
  for (const pt of visiblePoints.value) {
    if (!byPlan.has(pt.plan.id)) byPlan.set(pt.plan.id, [])
    byPlan.get(pt.plan.id)!.push(pt)
  }
  const paths: Array<{ id: string; color: string; d: string }> = []
  for (const [id, pts] of byPlan.entries()) {
    if (pts.length < 2) continue
    const sorted = [...pts].sort((a, b) => a.x - b.x || a.y - b.y)
    const d = sorted.map((p, i) => `${i === 0 ? 'M' : 'L'} ${sx(p.x).toFixed(1)} ${sy(p.y).toFixed(1)}`).join(' ')
    paths.push({ id, color: sorted[0].color, d })
  }
  return paths
})

const frontierPath = computed(() => {
  if (frontierPoints.value.length < 2) return ''
  return frontierPoints.value
    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${sx(p.x).toFixed(1)} ${sy(p.y).toFixed(1)}`)
    .join(' ')
})

const legendHws = computed(() => {
  const seen = new Map<string, { id: string; title: string; color: string }>()
  for (const pt of visiblePoints.value) {
    if (!seen.has(pt.hw.id)) {
      seen.set(pt.hw.id, { id: pt.hw.id, title: pt.hw.shortTitle || pt.hw.title, color: pt.color })
    }
  }
  return [...seen.values()]
})

const activePoint = computed<ParetoPoint | null>(() => {
  if (activeKey.value) {
    const found = visiblePoints.value.find((p) => p.key === activeKey.value)
    if (found) return found
  }
  return frontierPoints.value[0] || visiblePoints.value[0] || null
})

function openPlan(pt: ParetoPoint) {
  router.go(pt.plan.slug)
}
</script>

<template>
  <div class="iw-pareto-wrap">
    <!-- Triad Selector & Chart Controls -->
    <div class="iw-pareto-bar">
      <div class="iw-pareto-triads">
        <span class="iw-pareto-bar-lbl">评测口径（严格隔离）：</span>
        <button
          v-for="g in triadGroups"
          :key="g.key"
          type="button"
          class="iw-pareto-triad-btn"
          :class="{ active: g.key === selectedTriad }"
          @click="selectedTriad = g.key; activeKey = ''"
        >
          <span>{{ g.label }}</span>
          <small class="iw-mono">{{ g.points.length }}</small>
        </button>
      </div>
      <div class="iw-pareto-toggles">
        <button type="button" class="iw-pareto-chip" :class="{ active: logY }" @click="logY = !logY">
          {{ logY ? '✓ 对数 Y 轴' : '对数 Y 轴' }}
        </button>
        <button type="button" class="iw-pareto-chip" :class="{ active: hideDemo }" @click="hideDemo = !hideDemo">
          {{ hideDemo ? '✓ 仅正式实测' : '隐藏 Demo' }}
        </button>
      </div>
    </div>

    <div v-if="!visiblePoints.length" class="iw-muted-note" style="padding:24px 0;">
      当前筛选口径下暂无可绘制的实测数据点。
    </div>

    <template v-else>
      <div class="iw-pareto-card">
        <svg
          :viewBox="`0 0 ${W} ${H}`"
          class="iw-pareto-svg"
          role="img"
          aria-label="单用户速度与单卡输出吞吐帕累托前沿散点图"
        >
          <!-- Subtle Grid Lines -->
          <g class="iw-pareto-grid">
            <line
              v-for="t in yTicks"
              :key="'yg-' + t.v"
              :x1="PAD.left"
              :x2="W - PAD.right"
              :y1="t.py"
              :y2="t.py"
            />
            <line
              v-for="t in xTicks"
              :key="'xg-' + t.v"
              :x1="t.px"
              :x2="t.px"
              :y1="PAD.top"
              :y2="H - PAD.bottom"
            />
          </g>

          <!-- Axes -->
          <line class="iw-pareto-axis" :x1="PAD.left" :x2="W - PAD.right" :y1="H - PAD.bottom" :y2="H - PAD.bottom" />
          <line class="iw-pareto-axis" :x1="PAD.left" :x2="PAD.left" :y1="PAD.top" :y2="H - PAD.bottom" />

          <!-- Axis Tick Labels -->
          <g class="iw-pareto-ticks">
            <text
              v-for="t in xTicks"
              :key="'xt-' + t.v"
              :x="t.px"
              :y="H - PAD.bottom + 20"
              text-anchor="middle"
            >{{ t.label }}</text>
            <text
              v-for="t in yTicks"
              :key="'yt-' + t.v"
              :x="PAD.left - 10"
              :y="t.py + 4"
              text-anchor="end"
            >{{ t.label }}</text>
          </g>

          <!-- Axis Titles -->
          <text class="iw-pareto-axis-title" :x="PAD.left + plotW / 2" :y="H - 12" text-anchor="middle">
            单用户生成速度 (tok/s/user = 1000 / TPOT P95) → 交互越流畅
          </text>
          <text
            class="iw-pareto-axis-title"
            :x="18"
            :y="PAD.top + plotH / 2"
            text-anchor="middle"
            :transform="`rotate(-90 18 ${PAD.top + plotH / 2})`"
          >
            单卡输出吞吐 (tok/s / GPU{{ logY ? ' · Log' : '' }}) ↑
          </text>

          <!-- Better Direction Watermark -->
          <text class="iw-pareto-hint" :x="W - PAD.right - 8" :y="PAD.top + 16" text-anchor="end">
            右上角帕累托更优（高交互 × 高单卡效率）↗
          </text>

          <!-- Crosshair for Active Point -->
          <g v-if="activePoint" class="iw-pareto-crosshair">
            <line :x1="sx(activePoint.x)" :x2="sx(activePoint.x)" :y1="PAD.top" :y2="H - PAD.bottom" />
            <line :x1="PAD.left" :x2="W - PAD.right" :y1="sy(activePoint.y)" :y2="sy(activePoint.y)" />
          </g>

          <!-- Multi-Run Trajectory Lines (same plan across tuning / concurrency sweeps) -->
          <path
            v-for="tr in planTrajectories"
            :key="'tr-' + tr.id"
            :d="tr.d"
            fill="none"
            :stroke="tr.color"
            stroke-width="1.6"
            stroke-dasharray="4 4"
            opacity="0.65"
          />

          <!-- Verified Pareto Frontier Curve -->
          <path
            v-if="frontierPath"
            :d="frontierPath"
            fill="none"
            stroke="#d4481e"
            stroke-width="2.3"
            stroke-linecap="round"
            stroke-linejoin="round"
            class="iw-pareto-frontier-line"
          />

          <!-- Plotted Points -->
          <g
            v-for="item in plotted"
            :key="item.pt.key"
            class="iw-pareto-dot-group"
            :class="{ active: activePoint?.key === item.pt.key }"
            @mouseenter="activeKey = item.pt.key"
            @focus="activeKey = item.pt.key"
            @click="openPlan(item.pt)"
            tabindex="0"
          >
            <!-- Outer Frontier Halo -->
            <circle
              v-if="item.isFrontier"
              :cx="item.cx"
              :cy="item.cy"
              r="10.5"
              fill="none"
              stroke="#d4481e"
              stroke-width="1.4"
              opacity="0.65"
            />
            <!-- Data Circle (solid for verified real, hollow dashed for demo) -->
            <circle
              :cx="item.cx"
              :cy="item.cy"
              :r="activePoint?.key === item.pt.key ? 8 : 6.5"
              :fill="item.pt.demo ? 'var(--moe-paper, #fff)' : item.pt.color"
              :stroke="item.pt.color"
              :stroke-width="item.pt.demo ? 2.2 : 2"
              :stroke-dasharray="item.pt.demo ? '3 2' : undefined"
            />
            <text
              class="iw-pareto-pt-label"
              :x="item.cx + item.dx"
              :y="item.cy + item.dy"
              :text-anchor="item.anchor"
            >
              {{ item.pt.label }} ({{ fmt(item.pt.y, item.pt.y >= 1000 ? 0 : 1) }})
            </text>
          </g>
        </svg>

        <!-- Compact Legend -->
        <div class="iw-pareto-legend">
          <span v-for="hw in legendHws" :key="hw.id" class="iw-pareto-leg-item">
            <i class="iw-pareto-leg-dot" :style="{ background: hw.color }"></i>
            {{ hw.title }}
          </span>
          <span class="iw-pareto-leg-sep">|</span>
          <span class="iw-pareto-leg-item"><i class="iw-pareto-leg-line"></i>帕累托前沿（仅实测）</span>
          <span class="iw-pareto-leg-item"><i class="iw-pareto-leg-demo"></i>Demo 演示口径</span>
          <span class="iw-pareto-leg-note">交互范式借鉴 SemiAnalysis InferenceX（Apache-2.0），点击任意散点进入方案详情</span>
        </div>
      </div>

      <!-- Live Inspector Strip for Hovered / Focused Point -->
      <div v-if="activePoint" class="iw-pareto-inspector">
        <div class="iw-pareto-insp-main">
          <div class="iw-pareto-insp-title">
            <span class="iw-pareto-insp-dot" :style="{ background: activePoint.color }"></span>
            <a :href="activePoint.plan.slug" :data-iw-entry="activePoint.plan.id" class="c-plans">
              <strong>{{ activePoint.plan.title }}</strong>
            </a>
            <span v-if="frontierKeys.has(activePoint.key)" class="iw-badge ok">帕累托前沿</span>
            <span v-if="activePoint.demo" class="iw-pill-demo">Demo</span>
            <span v-if="activePoint.run.label" class="iw-pareto-run-tag">{{ activePoint.run.label }}</span>
          </div>
          <small>
            {{ activePoint.model.title }} × {{ activePoint.hw.title }} · {{ resourceLabel(activePoint.plan) }}（{{ activePoint.plan.data.layout }}）
            <template v-if="activeGroup?.harnessTitle"> · 框架 {{ activeGroup.harnessTitle }}</template>
          </small>
        </div>

        <div class="iw-pareto-insp-kpis">
          <div>
            <small>单卡输出吞吐</small>
            <strong class="iw-mono c-plans">{{ fmt(activePoint.y, activePoint.y >= 1000 ? 0 : 1) }} <span class="iw-kpi-unit">tok/s/GPU</span></strong>
          </div>
          <div>
            <small>单用户速度</small>
            <strong class="iw-mono">{{ fmt(activePoint.x, 1) }} <span class="iw-kpi-unit">tok/s/user</span></strong>
          </div>
          <div>
            <small>TPOT / TTFT P95</small>
            <strong class="iw-mono">{{ fmt(activePoint.tpotMs, 1) }} ms / {{ activePoint.ttftSec > 0 ? `${fmt(activePoint.ttftSec, 2)} s` : '—' }}</strong>
          </div>
          <div>
            <small>集群总输出</small>
            <strong class="iw-mono">{{ fmt(activePoint.totalTps, 0) }} <span class="iw-kpi-unit">tok/s</span></strong>
          </div>
        </div>

        <a :href="activePoint.plan.slug" class="iw-btn-ghost" style="white-space:nowrap;margin-left:auto;">方案详情 →</a>
      </div>
    </template>
  </div>
</template>
