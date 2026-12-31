import { reactive } from 'vue'
import rawGraph from '../../.generated/graph.json'
import {
  computeEconomics, fmtNumber, formatMoney, formatThreshold, formatTokenRate,
  type CurrencyCode,
} from './economics'

export type { CurrencyCode }

export interface TextSegment {
  t: 'text' | 'link'
  v: string
  id?: string
}

export interface EntryNode {
  id: string
  type: 'model' | 'provider' | 'hardware' | 'plan' | 'dataset' | 'protocol' | 'harness' | 'concept' | 'doc'
  slug: string
  title: string
  titleZh?: string
  shortTitle: string
  aliases: string[]
  summary: string
  summarySegments: TextSegment[]
  category: string[]
  categoryTags?: Array<{ id: string; label: string; route: string; primary: boolean }>
  breadcrumb: Array<{ id: string; label: string; route: string; icon: string }>
  order: number
  icon: string
  hasOwnIcon?: boolean
  colorToken: string
  badge: string
  kicker: string
  status: 'verified' | 'archived' | 'draft'
  sources: Array<{ label: string; url: string }>
  infobox: Array<{ title: string; rows: Array<{ label: string; labelSegments?: TextSegment[]; value: string; segments: TextSegment[] }> }>
  plugins: string[]
  planIds: string[]
  planCount: number
  hasPlan: boolean
  data: Record<string, any>
  meta: { sourcePath?: string; readingMinutes?: number; updatedAt?: string }
}

export const BASE = ((import.meta as any).env?.BASE_URL || '/').replace(/\/$/, '')

export function siteHref(path: string): string {
  if (!path || !path.startsWith('/')) return path
  if (BASE && (path === BASE || path.startsWith(BASE + '/'))) return path
  return BASE + path
}

export function stripBase(path: string): string {
  if (!path || !BASE) return path
  if (path === BASE) return '/'
  return path.startsWith(BASE + '/') ? path.slice(BASE.length) : path
}

export const graph = rawGraph as any
export const nodes = graph.nodes as Record<string, EntryNode>

const iconFiles: Record<string, string> = graph.iconFiles || {}
const slugToNode = new Map<string, EntryNode>()
for (const n of Object.values(nodes)) {
  const bare = stripBase(n.slug).replace(/\/$/, '')
  slugToNode.set(bare, n)
  n.slug = siteHref(n.slug)
  for (const c of n.breadcrumb || []) c.route = siteHref(c.route)
  for (const t of n.categoryTags || []) t.route = siteHref(t.route)
  if (n.data?.bundle?.zipUrl) n.data.bundle.zipUrl = siteHref(n.data.bundle.zipUrl)
  if (n.data?.bundle?.filesUrl) n.data.bundle.filesUrl = siteHref(n.data.bundle.filesUrl)
}
for (const cnode of Object.values(graph.taxonomy?.nodes || {}) as any[]) {
  if (cnode?.route) cnode.route = siteHref(cnode.route)
}
if (graph.searchIndexUrl) graph.searchIndexUrl = siteHref(graph.searchIndexUrl)
for (const row of graph.home?.navRows || []) {
  if (row?.href) row.href = siteHref(row.href)
  for (const item of row?.links || []) {
    if (item && typeof item === 'object' && item.href) item.href = siteHref(item.href)
  }
}
for (const b of graph.home?.baseline || []) {
  if (b?.href) b.href = siteHref(b.href)
}

export function getNode(id: string): EntryNode | null {
  return nodes[id] || null
}

export function getNodeByHref(href: string): EntryNode | null {
  if (!href || !href.startsWith('/')) return null
  const clean = stripBase(href.split(/[?#]/)[0]).replace(/\/$/, '')
  return slugToNode.get(clean) || null
}

export function iconUrl(id: string): string {
  return siteHref(iconFiles[id] || iconFiles['concepts'] || `/icons/${id}.png`)
}

export function editSourceUrl(node: EntryNode | null | undefined): string {
  const repo = graph.home?.repoUrl
  const src = node?.meta?.sourcePath
  if (!repo || !src) return ''
  const branch = graph.home?.repoBranch || 'main'
  return `${repo}/edit/${branch}/${src}`
}

export function categoryNode(catId: string) {
  return graph.taxonomy?.nodes?.[catId] || null
}

export function categoryChildren(rootId: string) {
  const root = categoryNode(rootId)
  if (!root) return []
  return (root.children || []).map((cid: string) => categoryNode(cid)).filter(Boolean)
}

export function entriesInCategory(catId: string): EntryNode[] {
  const cnode = categoryNode(catId)
  if (!cnode) return []
  return (cnode.entries || []).map((id: string) => nodes[id]).filter(Boolean)
}

export function allEntriesInCategory(catId: string): EntryNode[] {
  const cnode = categoryNode(catId)
  if (!cnode) return []
  const ids: string[] = cnode.allEntries || cnode.entries || []
  return ids.map((id: string) => nodes[id]).filter(Boolean)
}

export function crossEntriesInCategory(catId: string, recursive = false): EntryNode[] {
  const cnode = categoryNode(catId)
  if (!cnode) return []
  const ids: string[] = (recursive ? cnode.allCrossEntries : cnode.crossEntries) || []
  return ids.map((id: string) => nodes[id]).filter(Boolean)
}

export function entriesByType(type: EntryNode['type'], includeArchived = false): EntryNode[] {
  const taxNodes = graph.taxonomy?.nodes || {}
  return Object.values(nodes)
    .filter((n) => n.type === type && (includeArchived || n.status === 'verified'))
    .sort((a, b) => {
      const ca = taxNodes[a.category.join('/')]?.order ?? 999
      const cb = taxNodes[b.category.join('/')]?.order ?? 999
      return ca - cb || a.order - b.order || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0)
    })
}

export function fmt(n: number | string, d = 2): string {
  return fmtNumber(n, d)
}

export function usdRate(): number {
  return Number(graph.scenario?.usd_rate || 7.2)
}

export function money(n: number): string {
  return formatMoney(n, simState.currency, usdRate())
}

export function rateMoney(n: number): string {
  return formatTokenRate(n, simState.currency, usdRate())
}

export function planMetrics(plan: EntryNode, runIdx = 0): Record<string, any> {
  const runs = plan.data.runs
  if (Array.isArray(runs) && runs.length) return runs[Math.min(runIdx, runs.length - 1)] || runs[0]
  return plan.data.metrics || {}
}

export function planRuns(plan: EntryNode): Array<Record<string, any>> {
  if (Array.isArray(plan.data.runs) && plan.data.runs.length) return plan.data.runs
  return plan.data.metrics ? [plan.data.metrics] : []
}

export function planHasRent(plan: EntryNode): boolean {
  const hw = planHardware(plan)
  return Boolean(hw?.data?.rent?.month > 0)
}

export function planTriadKey(run: Record<string, any>): string {
  return `${run.dataset || ''}|${run.protocol || ''}|${run.harness || ''}`
}

export function planModel(plan: EntryNode): EntryNode {
  return nodes[plan.data.modelId]
}

export function planHardware(plan: EntryNode): EntryNode {
  return nodes[plan.data.hardwareId]
}

export function resourceLabel(plan: EntryNode): string {
  const total = plan.data.nodes * plan.data.gpus_per_node
  const n = plan.data.nodes === 1 ? '单机' : plan.data.nodes === 2 ? '双机' : `${plan.data.nodes} 机`
  return `${n} ×${total} 卡`
}

export function scaleGroupLabel(plan: EntryNode): string {
  const total = plan.data.nodes * plan.data.gpus_per_node
  const hw = planHardware(plan)
  if (plan.data.nodes === 1 && hw && plan.data.gpus_per_node < hw.data.count) return `单机切分（×${total} 卡）`
  if (plan.data.nodes === 1) return `单机整机（×${total} 卡）`
  return `${plan.data.nodes === 2 ? '双机' : `${plan.data.nodes} 机`}集群（×${total} 卡）`
}

// Ephemeral in-memory 4-slider ROI simulator state
export const simState = reactive<{
  currency: CurrencyCode       // 币种切换 (CNY ¥ / USD $)
  discount: number | null      // Token 折扣 (1.0 - 10.0 折, 默认 scenario.discount = 3.5)
  gpuDiscount: number | null   // GPU 租金折扣 (1.0 - 12.0 折, 默认 10.0 折)
  utilization: number | null   // 机器利用率 (10 - 100%, 默认 scenario.utilization = 100)
  cacheOverride: boolean       // 勾选覆盖缓存命中（默认沿用方案实测）
  cache: number | null         // 手动覆盖缓存命中率 (0 - 100%)
}>({
  currency: 'CNY',
  discount: null,
  gpuDiscount: null,
  utilization: null,
  cacheOverride: false,
  cache: null,
})

export function activeScenario() {
  const p = graph.scenario
  return {
    days: p.days,
    discount: simState.discount ?? p.discount,
    gpuDiscount: simState.gpuDiscount ?? 10,
    utilization: simState.utilization ?? p.utilization,
    cacheOverride: simState.cacheOverride,
    cache: simState.cache ?? p.cache,
    peak: p.peak,
  }
}

export function isSimModified(): boolean {
  const p = graph.scenario
  return (
    (simState.discount != null && Math.abs(simState.discount - p.discount) > 1e-6) ||
    (simState.gpuDiscount != null && Math.abs(simState.gpuDiscount - 10) > 1e-6) ||
    (simState.utilization != null && Math.abs(simState.utilization - p.utilization) > 1e-6) ||
    simState.cacheOverride
  )
}

export function restoreScenario() {
  simState.discount = null
  simState.gpuDiscount = null
  simState.utilization = null
  simState.cacheOverride = false
  simState.cache = null
}

export function economics(plan: EntryNode, full = false, runIdx = 0) {
  const model = planModel(plan)
  const hw = planHardware(plan)
  const rentMonth = hw?.data?.rent?.month || 0
  return computeEconomics({
    rate: model.data.pricing,
    run: planMetrics(plan, runIdx),
    rentMonth,
    nodes: plan.data.nodes,
    gpusPerNode: plan.data.gpus_per_node,
    hwGpuCount: hw.data.count,
    fullNode: full,
    scenario: activeScenario(),
  })
}

export function threshold(value: number, max: number, unit: string): string {
  return formatThreshold(value, max, unit)
}
