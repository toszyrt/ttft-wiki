<script setup lang="ts">
import { computed, ref } from 'vue'
import {
  entriesByType, fmt, graph, iconUrl, money, rateMoney, simState, usdRate, type EntryNode,
} from '../data'

const props = defineProps<{ root: 'hardware' | 'model' | 'concept' }>()

const search = ref('')
const quickFilter = ref<string>('all')

type SortDir = 'asc' | 'desc'
const defaultSort: Record<'hardware' | 'model' | 'concept', { key: string; dir: SortDir }> = {
  hardware: { key: 'bandwidthTBs', dir: 'desc' },
  model: { key: 'outputPrice', dir: 'asc' },
  concept: { key: 'refCount', dir: 'desc' },
}
const sortKey = ref<string>(defaultSort[props.root].key)
const sortDir = ref<SortDir>(defaultSort[props.root].dir)

function toggleSort(key: string) {
  if (sortKey.value === key) {
    sortDir.value = sortDir.value === 'desc' ? 'asc' : 'desc'
  } else {
    sortKey.value = key
    sortDir.value = key === 'title' || key.endsWith('Price') || key === 'rentMonth' ? 'asc' : 'desc'
  }
}

function arrow(key: string): string {
  if (sortKey.value !== key) return '↕'
  return sortDir.value === 'desc' ? '▾' : '▴'
}

const rawItems = computed(() => entriesByType(props.root))

function semanticDegree(id: string): number {
  const semantic = new Set(['synergizes_with', 'requires', 'alternative_to'])
  const outs: any[] = graph.outlinks?.[id] || []
  const ins: any[] = graph.backlinks?.[id] || []
  const peers = new Set<string>()
  for (const e of outs) if (semantic.has(e.kind)) peers.add(e.to)
  for (const e of ins) if (semantic.has(e.kind)) peers.add(e.from)
  return peers.size
}

function mentionBacklinks(id: string): number {
  const ins: any[] = graph.backlinks?.[id] || []
  return ins.filter((e) => e.kind === 'mentions').length
}

const enriched = computed(() =>
  rawItems.value.map((n) => {
    const m = n.data?.tableMetrics || {}
    return {
      node: n,
      m,
      relCount: semanticDegree(n.id),
      refCount: mentionBacklinks(n.id),
    }
  })
)

const hwMax = computed(() => ({
  vram: Math.max(1, ...enriched.value.map((x) => Number(x.m.vramGiB || 0))),
  bw: Math.max(1, ...enriched.value.map((x) => Number(x.m.bandwidthTBs || 0))),
  fp8: Math.max(1, ...enriched.value.map((x) => Number(x.m.fp8Tflops || 0))),
  fp4: Math.max(1, ...enriched.value.map((x) => Number(x.m.fp4Tflops || 0))),
}))

const modelMax = computed(() => ({
  params: Math.max(1, ...enriched.value.map((x) => Number(x.m.totalParamsB || 0))),
  outPrice: Math.max(1, ...enriched.value.map((x) => Number(x.m.outputPrice || 0))),
}))

const filterPills = computed(() => {
  if (props.root === 'hardware') {
    return [
      { key: 'all', label: '全部机型' },
      { key: 'datacenter', label: '数据中心' },
      { key: 'consumer', label: '消费与工作站' },
      { key: 'nvlink', label: '支持 NVLink' },
      { key: 'fp4', label: '原生 FP4' },
    ]
  }
  if (props.root === 'model') {
    return [
      { key: 'all', label: '全部模型' },
      { key: 'viz', label: '支持 3D 透视' },
      { key: 'moe', label: 'MoE 架构' },
      { key: 'planned', label: '有实测方案' },
    ]
  }
  return [
    { key: 'all', label: '全部词条' },
    { key: 'withRel', label: '已建协同图谱' },
    { key: 'cache-perf', label: '缓存与评测' },
    { key: 'model-architecture', label: '模型与量化' },
    { key: 'serving-scheduling', label: '引擎与调度' },
    { key: 'hardware-interconnect', label: '硬件与互联' },
  ]
})

function sortValue(item: { node: EntryNode; m: Record<string, any>; relCount: number; refCount: number }, key: string): number | string | null {
  if (key === 'title') return item.node.title.toLowerCase()
  if (key === 'planCount') return item.node.planCount
  if (key === 'relCount') return item.relCount
  if (key === 'refCount') return item.refCount
  if (key === 'category') return item.node.badge || ''
  const v = item.m[key]
  return v === undefined ? null : v
}

const rows = computed(() => {
  const q = search.value.trim().toLowerCase()
  const f = quickFilter.value
  const filtered = enriched.value.filter((x) => {
    const n = x.node
    if (props.root === 'hardware') {
      if (f === 'datacenter' && n.category[1] !== 'datacenter') return false
      if (f === 'consumer' && n.category[1] !== 'consumer') return false
      if (f === 'nvlink' && !x.m.hasNvlink) return false
      if (f === 'fp4' && !(x.m.fp4Tflops > 0)) return false
    } else if (props.root === 'model') {
      if (f === 'viz' && !x.m.has3dViz) return false
      if (f === 'moe' && !String(x.m.arch || '').toLowerCase().includes('moe')) return false
      if (f === 'planned' && !n.hasPlan) return false
    } else {
      if (f === 'withRel' && x.relCount === 0) return false
      if (f !== 'all' && f !== 'withRel' && n.category[1] !== f) return false
    }
    if (!q) return true
    const hay = `${n.title} ${n.titleZh || ''} ${(n.aliases || []).join(' ')} ${n.badge} ${x.m.arch || ''} ${x.m.provider || ''} ${n.summary}`.toLowerCase()
    return hay.includes(q)
  })

  const key = sortKey.value
  const dir = sortDir.value === 'asc' ? 1 : -1
  return [...filtered].sort((a, b) => {
    const va = sortValue(a, key)
    const vb = sortValue(b, key)
    const aNull = va === null || va === '' || va === '—'
    const bNull = vb === null || vb === '' || vb === '—'
    if (aNull && bNull) return a.node.title.localeCompare(b.node.title)
    if (aNull) return 1
    if (bNull) return -1
    if (typeof va === 'number' && typeof vb === 'number') {
      return (va - vb) * dir || a.node.title.localeCompare(b.node.title)
    }
    return String(va).localeCompare(String(vb), 'zh-CN') * dir
  })
})

function pct(val: number | null | undefined, max: number): string {
  if (!val || val <= 0 || max <= 0) return '0%'
  return `${Math.max(4, Math.min(100, (val / max) * 100)).toFixed(1)}%`
}
</script>

<template>
  <div class="iw-codex-wrap">
    <div class="iw-codex-bar">
      <input
        v-model="search"
        type="search"
        class="iw-plans-search"
        :placeholder="root === 'hardware' ? '筛选机型 / 架构 / 互联...' : root === 'model' ? '筛选模型 / 厂商 / 精度...' : '筛选词条 / 别名 / 摘要...'"
        aria-label="筛选图鉴总表"
      />
      <div class="iw-plans-hw-pills">
        <button
          v-for="pill in filterPills"
          :key="pill.key"
          type="button"
          :class="{ active: quickFilter === pill.key }"
          @click="quickFilter = pill.key"
        >
          {{ pill.label }}
        </button>
      </div>
      <div v-if="root !== 'concept'" class="iw-cur-switch" :title="`参考汇率 1 USD = ${usdRate()} CNY`">
        <button type="button" :class="{ active: simState.currency === 'CNY' }" @click="simState.currency = 'CNY'">¥ CNY</button>
        <button type="button" :class="{ active: simState.currency === 'USD' }" @click="simState.currency = 'USD'">$ USD</button>
      </div>
      <span class="iw-codex-total iw-mono">{{ rows.length }} / {{ enriched.length }}</span>
    </div>

    <p v-if="!rows.length" class="iw-muted-note">没有匹配当前筛选条件的词条。</p>

    <div v-else class="iw-codex-scroll">
      <!-- HARDWARE MASTER CODEX TABLE -->
      <table v-if="root === 'hardware'" class="iw-codex-table">
        <thead>
          <tr>
            <th @click="toggleSort('title')">机型 <span class="iw-sort-ic">{{ arrow('title') }}</span></th>
            <th class="num" @click="toggleSort('vramGiB')">显存 <span class="iw-sort-ic">{{ arrow('vramGiB') }}</span></th>
            <th class="num" @click="toggleSort('bandwidthTBs')">带宽 <span class="iw-sort-ic">{{ arrow('bandwidthTBs') }}</span></th>
            <th class="num" @click="toggleSort('fp8Tflops')" title="单卡 FP8 TFLOPS">FP8 <span class="iw-sort-ic">{{ arrow('fp8Tflops') }}</span></th>
            <th class="num" @click="toggleSort('fp4Tflops')" title="单卡 FP4 TFLOPS">FP4 <span class="iw-sort-ic">{{ arrow('fp4Tflops') }}</span></th>
            <th class="num" @click="toggleSort('tdpW')">TDP <span class="iw-sort-ic">{{ arrow('tdpW') }}</span></th>
            <th class="num" @click="toggleSort('rentMonth')">月租 <span class="iw-sort-ic">{{ arrow('rentMonth') }}</span></th>
            <th class="num" @click="toggleSort('planCount')">方案 <span class="iw-sort-ic">{{ arrow('planCount') }}</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="x in rows" :key="x.node.id">
            <td>
              <a :href="x.node.slug" :data-iw-entry="x.node.id" class="iw-codex-cell-link">
                <img :src="iconUrl(x.node.icon)" class="iw-codex-ic" width="22" height="22" alt="" />
                <span class="iw-codex-cell-text">
                  <strong class="c-hardware">
                    {{ x.node.title }}
                    <i v-if="x.node.hasPlan" class="iw-dot ok" :title="`已有 ${x.node.planCount} 套方案`"></i>
                  </strong>
                  <small>{{ x.m.arch }} · {{ x.m.hasNvlink ? 'NVLink' : 'PCIe' }}</small>
                </span>
              </a>
            </td>
            <td class="num iw-mono">
              <div class="iw-stat-cell">
                <span>{{ x.m.vramLabel || '—' }}</span>
                <span class="iw-stat-bar"><i :style="{ width: pct(x.m.vramGiB, hwMax.vram) }"></i></span>
              </div>
            </td>
            <td class="num iw-mono">
              <div class="iw-stat-cell">
                <span>{{ x.m.bandwidthLabel || '—' }}</span>
                <span class="iw-stat-bar is-blue"><i :style="{ width: pct(x.m.bandwidthTBs, hwMax.bw) }"></i></span>
              </div>
            </td>
            <td class="num iw-mono">
              <div v-if="x.m.fp8Tflops" class="iw-stat-cell">
                <span>{{ fmt(x.m.fp8Tflops, 0) }}</span>
                <span class="iw-stat-bar is-violet"><i :style="{ width: pct(x.m.fp8Tflops, hwMax.fp8) }"></i></span>
              </div>
              <span v-else class="iw-muted">—</span>
            </td>
            <td class="num iw-mono">
              <div v-if="x.m.fp4Tflops" class="iw-stat-cell">
                <strong>{{ fmt(x.m.fp4Tflops, 0) }}</strong>
                <span class="iw-stat-bar is-amber"><i :style="{ width: pct(x.m.fp4Tflops, hwMax.fp4) }"></i></span>
              </div>
              <span v-else class="iw-muted">—</span>
            </td>
            <td class="num iw-mono">{{ x.m.tdpW ? `${fmt(x.m.tdpW, 0)} W` : '—' }}</td>
            <td class="num iw-mono">{{ x.m.rentMonth ? money(x.m.rentMonth) : '—' }}</td>
            <td class="num iw-mono">{{ x.node.planCount || '—' }}</td>
          </tr>
        </tbody>
      </table>

      <!-- MODEL MASTER CODEX TABLE -->
      <table v-else-if="root === 'model'" class="iw-codex-table">
        <thead>
          <tr>
            <th @click="toggleSort('title')">模型 <span class="iw-sort-ic">{{ arrow('title') }}</span></th>
            <th @click="toggleSort('arch')">架构 / 精度 <span class="iw-sort-ic">{{ arrow('arch') }}</span></th>
            <th class="num" @click="toggleSort('totalParamsB')">总参 / 激活 <span class="iw-sort-ic">{{ arrow('totalParamsB') }}</span></th>
            <th class="num" @click="toggleSort('contextK')">上下文 <span class="iw-sort-ic">{{ arrow('contextK') }}</span></th>
            <th class="num" @click="toggleSort('inputPrice')">输入 /M <span class="iw-sort-ic">{{ arrow('inputPrice') }}</span></th>
            <th class="num" @click="toggleSort('cachedPrice')">缓存 /M <span class="iw-sort-ic">{{ arrow('cachedPrice') }}</span></th>
            <th class="num" @click="toggleSort('outputPrice')">输出 /M <span class="iw-sort-ic">{{ arrow('outputPrice') }}</span></th>
            <th class="num" @click="toggleSort('planCount')">方案 <span class="iw-sort-ic">{{ arrow('planCount') }}</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="x in rows" :key="x.node.id">
            <td>
              <a :href="x.node.slug" :data-iw-entry="x.node.id" class="iw-codex-cell-link">
                <img :src="iconUrl(x.node.icon)" class="iw-codex-ic" width="22" height="22" alt="" />
                <span class="iw-codex-cell-text">
                  <strong class="c-models iw-codex-nowrap">
                    {{ x.node.title }}
                    <span v-if="x.m.has3dViz" class="iw-codex-tag-3d">3D</span>
                    <i v-if="x.node.hasPlan" class="iw-dot ok" :title="`已有 ${x.node.planCount} 套方案`"></i>
                  </strong>
                  <small>{{ x.m.provider }}</small>
                </span>
              </a>
            </td>
            <td class="iw-codex-arch-cell">
              <span class="iw-codex-arch-main">{{ x.m.arch }}</span>
              <small v-if="x.m.precision && x.m.precision !== '—'" class="iw-codex-arch-sub">{{ x.m.precision }}</small>
            </td>
            <td class="num iw-mono">
              <div v-if="x.m.totalParamsB" class="iw-stat-cell">
                <span>{{ x.m.totalParamsB }}B<small v-if="x.m.activeParamsB" class="iw-muted"> / {{ x.m.activeParamsB }}B</small></span>
                <span class="iw-stat-bar is-violet"><i :style="{ width: pct(x.m.totalParamsB, modelMax.params) }"></i></span>
              </div>
              <span v-else class="iw-muted">—</span>
            </td>
            <td class="num iw-mono">{{ x.m.contextLabel || '—' }}</td>
            <td class="num iw-mono">{{ rateMoney(x.m.inputPrice) }}</td>
            <td class="num iw-mono">{{ rateMoney(x.m.cachedPrice) }}</td>
            <td class="num iw-mono">
              <div class="iw-stat-cell">
                <span>
                  {{ rateMoney(x.m.outputPrice) }}
                  <small v-if="x.m.offpeak != null" class="iw-muted">({{ x.m.offpeak }}×)</small>
                </span>
                <span class="iw-stat-bar"><i :style="{ width: pct(x.m.outputPrice, modelMax.outPrice) }"></i></span>
              </div>
            </td>
            <td class="num iw-mono">{{ x.node.planCount || '—' }}</td>
          </tr>
        </tbody>
      </table>

      <!-- CONCEPT MASTER CODEX TABLE -->
      <table v-else class="iw-codex-table">
        <thead>
          <tr>
            <th @click="toggleSort('title')">词条 <span class="iw-sort-ic">{{ arrow('title') }}</span></th>
            <th @click="toggleSort('category')">主分类 <span class="iw-sort-ic">{{ arrow('category') }}</span></th>
            <th class="num" @click="toggleSort('relCount')">协同图谱 <span class="iw-sort-ic">{{ arrow('relCount') }}</span></th>
            <th class="num" @click="toggleSort('refCount')">全站引用 <span class="iw-sort-ic">{{ arrow('refCount') }}</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="x in rows" :key="x.node.id">
            <td>
              <a :href="x.node.slug" :data-iw-entry="x.node.id" class="iw-codex-cell-link">
                <img :src="iconUrl(x.node.icon)" class="iw-codex-ic" width="20" height="20" alt="" />
                <span class="iw-codex-cell-text">
                  <strong class="c-concepts">{{ x.node.title }}<span v-if="x.node.titleZh" class="iw-title-zh-sub"> {{ x.node.titleZh }}</span></strong>
                  <small>{{ x.node.summary }}</small>
                </span>
              </a>
            </td>
            <td><span class="iw-rel-badge">{{ x.node.badge }}</span></td>
            <td class="num iw-mono">
              <strong v-if="x.relCount" class="c-plans">{{ x.relCount }}</strong>
              <span v-else class="iw-muted">—</span>
            </td>
            <td class="num iw-mono">{{ x.refCount || '—' }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
