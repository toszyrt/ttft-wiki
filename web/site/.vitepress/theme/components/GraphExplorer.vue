<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useData, useRouter } from 'vitepress'
import { getNode, graph, iconUrl, nodes, type EntryNode } from '../data'

interface SimNode {
  id: string
  entry: EntryNode
  x: number
  y: number
  vx: number
  vy: number
  radius: number
  degree: number
}

interface SimEdge {
  from: string
  to: string
  kind: string
  role?: string
  directed: boolean
}

const props = defineProps<{ embedded?: boolean }>()
const { isDark } = useData()
const router = useRouter()

const canvasRef = ref<HTMLCanvasElement | null>(null)
const containerRef = ref<HTMLElement | null>(null)

const focusId = ref<string>('')
const selectedId = ref<string>('')
const hoveredId = ref<string>('')
const includeMentions = ref<boolean>(false)
const quadrantLayout = ref<boolean>(true)
const hopDepth = ref<1 | 2>(1)
const searchText = ref<string>('')

const QUADRANTS = [
  { key: 'hw',     label: '硬件与互联', cx: -290, cy: -195, color: '#162a57' },
  { key: 'model',  label: '模型与量化', cx:  290, cy: -195, color: '#2b4785' },
  { key: 'engine', label: '引擎与调度', cx: -290, cy:  195, color: '#0c7c59' },
  { key: 'cache',  label: '缓存与评测', cx:  290, cy:  195, color: '#d4481e' },
]

function nodeQuadrant(entry: EntryNode) {
  const c1 = entry.category?.[1] || ''
  if (entry.type === 'hardware' || c1 === 'hardware-interconnect') return QUADRANTS[0]
  if (entry.type === 'model' || entry.type === 'provider' || c1 === 'model-architecture') return QUADRANTS[1]
  if (entry.type === 'plan' || c1 === 'serving-scheduling') return QUADRANTS[2]
  return QUADRANTS[3]
}

const activeDomains = ref<Record<string, boolean>>({
  concept: true,
  hardware: true,
  model: true,
  plan: true,
  provider: false,
  doc: false,
})

const activeEdgeKinds = ref<Record<string, boolean>>({
  synergizes_with: true,
  requires: true,
  alternative_to: true,
  runs_model: true,
  uses_hardware: true,
  produced_by: true,
})

const isTechTreeMode = computed(() =>
  activeEdgeKinds.value.requires &&
  !activeEdgeKinds.value.synergizes_with &&
  !activeEdgeKinds.value.alternative_to
)

function toggleTechTreeMode() {
  if (isTechTreeMode.value) {
    activeEdgeKinds.value.synergizes_with = true
    activeEdgeKinds.value.alternative_to = true
    activeEdgeKinds.value.requires = true
  } else {
    activeEdgeKinds.value.synergizes_with = false
    activeEdgeKinds.value.alternative_to = false
    activeEdgeKinds.value.requires = true
    activeEdgeKinds.value.runs_model = true
    activeEdgeKinds.value.uses_hardware = true
  }
}

function zoomToQuadrant(qKey: string) {
  const q = QUADRANTS.find((x) => x.key === qKey)
  if (!q) return
  const members = simNodes.filter((n) => nodeQuadrant(n.entry).key === qKey)
  if (!members.length) return
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity
  for (const n of members) {
    minX = Math.min(minX, n.x - n.radius - 40)
    maxX = Math.max(maxX, n.x + n.radius + 40)
    minY = Math.min(minY, n.y - n.radius - 16)
    maxY = Math.max(maxY, n.y + n.radius + 28)
  }
  const canvas = canvasRef.value
  const w = canvas?.clientWidth || 900
  const h = canvas?.clientHeight || 560
  const fitZ = Math.min((w - 56) / Math.max(120, maxX - minX), (h - 56) / Math.max(120, maxY - minY), 1.35)
  zoom.value = Math.max(0.45, Math.min(1.4, Number(fitZ.toFixed(2))))
  panX = -((minX + maxX) / 2)
  panY = -((minY + maxY) / 2)
  draw()
}

const DOMAIN_META: Record<string, { label: string; color: string }> = {
  concept:  { label: '核心概念', color: '#1c3a78' },
  hardware: { label: 'GPU 机型', color: '#d4481e' },
  model:    { label: '开源模型', color: '#395294' },
  plan:     { label: '最佳实践', color: '#0c7c59' },
  provider: { label: '模型团队', color: '#63537d' },
  doc:      { label: '专题指南', color: '#28527a' },
  dataset:  { label: '评测基准', color: '#1f5c7a' },
  protocol: { label: '测试方法', color: '#b85616' },
  harness:  { label: '压测框架', color: '#9c5222' },
}

const EDGE_META: Record<string, { label: string; color: string; dashed?: boolean; directed?: boolean }> = {
  synergizes_with: { label: '协同组合', color: '#0c7c59' },
  requires:        { label: '前置依赖', color: '#d4481e', directed: true },
  alternative_to:  { label: '路线对照', color: '#395294', dashed: true },
  runs_model:      { label: '部署模型', color: '#1c3a78', directed: true },
  uses_hardware:   { label: '使用机型', color: '#28527a', directed: true },
  produced_by:     { label: '所属厂商', color: '#63537d', directed: true },
  mentions:        { label: '正文引用', color: '#8a95ad', dashed: true },
}

// Camera transform (screen = center + (world + pan) * zoom)
const zoom = ref(1.0)
let panX = 0
let panY = 0
let simNodes: SimNode[] = []
let simNodeMap = new Map<string, SimNode>()
let simEdges: SimEdge[] = []
let rafId = 0
let alpha = 1.0
let draggingNode: SimNode | null = null
let panning = false
let pointerMoved = false
let lastPX = 0
let lastPY = 0
const iconCache = new Map<string, HTMLImageElement>()

function loadIconImg(iconKey: string): HTMLImageElement | null {
  if (!iconKey || typeof Image === 'undefined') return null
  const cached = iconCache.get(iconKey)
  if (cached) return cached.complete && cached.naturalWidth > 0 ? cached : null
  const img = new Image()
  img.src = iconUrl(iconKey)
  img.onload = () => { draw() }
  iconCache.set(iconKey, img)
  return null
}

const allSemanticEdges = computed<SimEdge[]>(() => {
  const out: SimEdge[] = []
  const seenUndirected = new Set<string>()
  const seenDirected = new Set<string>()
  const outMap: Record<string, any[]> = graph.outlinks || {}

  for (const [src, list] of Object.entries(outMap)) {
    for (const e of list || []) {
      if (e.kind === 'mentions') {
        if (!includeMentions.value) continue
      } else if (!activeEdgeKinds.value[e.kind]) {
        continue
      }
      if (e.kind === 'uses_dataset' || e.kind === 'uses_protocol' || e.kind === 'uses_harness') continue
      const meta = EDGE_META[e.kind]
      if (!meta) continue
      if (meta.directed) {
        const k = `${e.kind}|${src}|${e.to}`
        if (seenDirected.has(k)) continue
        seenDirected.add(k)
        out.push({ from: src, to: e.to, kind: e.kind, role: e.role, directed: true })
      } else {
        const [a, b] = src < e.to ? [src, e.to] : [e.to, src]
        const k = `${e.kind}|${a}|${b}`
        if (seenUndirected.has(k)) continue
        seenUndirected.add(k)
        out.push({ from: a, to: b, kind: e.kind, role: e.role, directed: false })
      }
    }
  }
  return out
})

const filteredGraph = computed(() => {
  const edges = allSemanticEdges.value
  const allowedDomains = activeDomains.value

  if (focusId.value && getNode(focusId.value)) {
    const kept = new Set<string>([focusId.value])
    let frontier = new Set<string>([focusId.value])
    for (let step = 0; step < hopDepth.value; step++) {
      const next = new Set<string>()
      for (const e of edges) {
        if (frontier.has(e.from) && !kept.has(e.to)) {
          const tn = getNode(e.to)
          if (tn && tn.status === 'verified' && (step === 0 || allowedDomains[tn.type] !== false)) {
            kept.add(e.to)
            next.add(e.to)
          }
        } else if (frontier.has(e.to) && !kept.has(e.from)) {
          const sn = getNode(e.from)
          if (sn && sn.status === 'verified' && (step === 0 || allowedDomains[sn.type] !== false)) {
            kept.add(e.from)
            next.add(e.from)
          }
        }
      }
      frontier = next
    }
    const subEdges = edges.filter((e) => kept.has(e.from) && kept.has(e.to))
    return { nodeIds: [...kept], edges: subEdges }
  }

  // Global view: show all verified nodes in enabled domains that participate in at least 1 edge
  const subEdges = edges.filter((e) => {
    const a = getNode(e.from)
    const b = getNode(e.to)
    return a && b && a.status === 'verified' && b.status === 'verified' && allowedDomains[a.type] && allowedDomains[b.type]
  })
  const kept = new Set<string>()
  for (const e of subEdges) {
    kept.add(e.from)
    kept.add(e.to)
  }
  return { nodeIds: [...kept], edges: subEdges }
})

const searchMatches = computed<EntryNode[]>(() => {
  const q = searchText.value.trim().toLowerCase()
  if (!q) return []
  return Object.values(nodes)
    .filter((n) => n.status === 'verified' && (
      n.title.toLowerCase().includes(q) ||
      (n.aliases || []).some((a) => a.toLowerCase().includes(q))
    ))
    .slice(0, 8)
})

const inspectNode = computed<EntryNode | null>(() => {
  const id = hoveredId.value || selectedId.value || focusId.value
  return id ? getNode(id) : null
})

const inspectNeighbors = computed(() => {
  const n = inspectNode.value
  if (!n) return []
  const list: Array<{ peer: EntryNode; kindLabel: string; color: string; note: string }> = []
  const seen = new Set<string>()
  for (const e of filteredGraph.value.edges) {
    if (e.from !== n.id && e.to !== n.id) continue
    const peerId = e.from === n.id ? e.to : e.from
    const peer = getNode(peerId)
    if (!peer) continue
    let kindLabel = EDGE_META[e.kind]?.label || e.kind
    if (e.kind === 'requires' && e.to === n.id) kindLabel = '赋能支撑'
    const key = `${kindLabel}|${peerId}`
    if (seen.has(key)) continue
    seen.add(key)
    list.push({
      peer,
      kindLabel,
      color: EDGE_META[e.kind]?.color || '#10b981',
      note: e.role || '',
    })
  }
  return list.slice(0, 14)
})

function fitToView() {
  const canvas = canvasRef.value
  if (!canvas || !simNodes.length) return
  const w = canvas.clientWidth || 900
  const h = canvas.clientHeight || 560
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity
  for (const n of simNodes) {
    minX = Math.min(minX, n.x - n.radius - 44)
    maxX = Math.max(maxX, n.x + n.radius + 44)
    minY = Math.min(minY, n.y - n.radius - 16)
    maxY = Math.max(maxY, n.y + n.radius + 30)
  }
  const bw = Math.max(120, maxX - minX)
  const bh = Math.max(120, maxY - minY)
  const fitZ = Math.min((w - 36) / bw, (h - 36) / bh, focusId.value ? 1.15 : 1.0)
  zoom.value = Math.max(0.32, Math.min(1.3, Number(fitZ.toFixed(2))))
  panX = -((minX + maxX) / 2)
  panY = -((minY + maxY) / 2)
  draw()
}

function rebuildSimulation() {
  const { nodeIds, edges } = filteredGraph.value
  const prevPos = new Map(simNodes.map((n) => [n.id, { x: n.x, y: n.y }]))
  const deg = new Map<string, number>()
  for (const e of edges) {
    deg.set(e.from, (deg.get(e.from) || 0) + 1)
    deg.set(e.to, (deg.get(e.to) || 0) + 1)
  }

  const count = Math.max(1, nodeIds.length)
  const spread = focusId.value ? Math.min(260, 115 + count * 6) : Math.min(230, 110 + count * 1.4)
  const useQuad = !focusId.value && quadrantLayout.value
  simNodes = nodeIds.map((id, idx) => {
    const entry = getNode(id)!
    const prev = prevPos.get(id)
    const angle = (idx / count) * Math.PI * 2
    const q = nodeQuadrant(entry)
    const ring = id === focusId.value ? 0 : spread * (0.35 + (idx % 4) * 0.2)
    const d = deg.get(id) || 1
    return {
      id,
      entry,
      x: prev && !useQuad ? prev.x : (useQuad ? q.cx + Math.cos(angle * 3.1) * ring : Math.cos(angle) * ring),
      y: prev && !useQuad ? prev.y : (useQuad ? q.cy + Math.sin(angle * 3.1) * ring : Math.sin(angle) * ring),
      vx: 0,
      vy: 0,
      radius: id === focusId.value ? 26 : Math.min(22, 14 + Math.sqrt(d) * 2.2),
      degree: d,
    }
  })
  simNodeMap = new Map(simNodes.map((n) => [n.id, n]))
  simEdges = edges
  alpha = 1.0
  // Warm-start physics synchronously so nodes separate cleanly before first paint, then auto-fit viewport
  for (let i = 0; i < 120; i++) stepPhysics()
  alpha = 0.2
  fitToView()
  startLoop()
}

function stepPhysics() {
  const n = simNodes.length
  if (!n) return
  const isDense = n > 28 && !focusId.value
  const repulsion = isDense ? 8800 : (focusId.value ? 5600 : 4800)
  const idealLen = isDense ? 155 : (focusId.value ? 150 : 130)
  const kSpring = isDense ? 0.016 : 0.022
  const gravity = isDense ? 0.008 : 0.012
  const minClearance = isDense ? 34 : 26

  for (let i = 0; i < n; i++) {
    const a = simNodes[i]
    for (let j = i + 1; j < n; j++) {
      const b = simNodes[j]
      let dx = b.x - a.x
      let dy = b.y - a.y
      let distSq = dx * dx + dy * dy
      if (distSq < 1) { dx = 0.7; dy = 0.7; distSq = 1 }
      const dist = Math.sqrt(distSq)
      let f = (repulsion / distSq) * Math.max(alpha, 0.12)
      const minDist = a.radius + b.radius + minClearance
      if (dist < minDist) {
        f += (minDist - dist) * 0.42
      }
      const fx = (dx / dist) * f
      const fy = (dy / dist) * f
      a.vx -= fx; a.vy -= fy
      b.vx += fx; b.vy += fy
    }
  }

  for (const e of simEdges) {
    const a = simNodeMap.get(e.from)
    const b = simNodeMap.get(e.to)
    if (!a || !b) continue
    const dx = b.x - a.x
    const dy = b.y - a.y
    const dist = Math.max(1, Math.sqrt(dx * dx + dy * dy))
    const targetLen = e.kind === 'mentions' ? idealLen * 1.35 : idealLen
    const f = (dist - targetLen) * kSpring * alpha
    const fx = (dx / dist) * f
    const fy = (dy / dist) * f
    a.vx += fx; a.vy += fy
    b.vx -= fx; b.vy -= fy
  }

  const useQuad = !focusId.value && quadrantLayout.value
  for (const node of simNodes) {
    if (node === draggingNode) {
      node.vx = 0; node.vy = 0
      continue
    }
    if (node.id === focusId.value) {
      node.vx += (0 - node.x) * 0.08
      node.vy += (0 - node.y) * 0.08
    } else if (useQuad) {
      const q = nodeQuadrant(node.entry)
      node.vx += (q.cx - node.x) * 0.026 * Math.max(alpha, 0.12)
      node.vy += (q.cy - node.y) * 0.026 * Math.max(alpha, 0.12)
    } else {
      node.vx -= node.x * gravity * alpha
      node.vy -= node.y * gravity * alpha
    }
    node.vx *= 0.82
    node.vy *= 0.82
    node.x += Math.max(-18, Math.min(18, node.vx))
    node.y += Math.max(-18, Math.min(18, node.vy))
  }
  alpha *= 0.988
}

function draw() {
  const canvas = canvasRef.value
  if (!canvas) return
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  const dpr = Math.min(window.devicePixelRatio || 1, 2)
  const w = canvas.clientWidth
  const h = canvas.clientHeight
  if (!w || !h) return
  if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
    canvas.width = Math.round(w * dpr)
    canvas.height = Math.round(h * dpr)
  }

  ctx.save()
  ctx.scale(dpr, dpr)
  const dark = isDark.value
  ctx.fillStyle = dark ? '#0d1117' : '#f8fafc'
  ctx.fillRect(0, 0, w, h)

  // Subtle dot grid
  const step = 32 * zoom.value
  if (step >= 14) {
    ctx.fillStyle = dark ? 'rgba(148,163,184,0.09)' : 'rgba(15,23,42,0.06)'
    const ox = ((w / 2 + panX * zoom.value) % step + step) % step
    const oy = ((h / 2 + panY * zoom.value) % step + step) % step
    for (let gx = ox; gx < w; gx += step) {
      for (let gy = oy; gy < h; gy += step) {
        ctx.fillRect(gx, gy, 1.5, 1.5)
      }
    }
  }

  ctx.translate(w / 2 + panX * zoom.value, h / 2 + panY * zoom.value)
  ctx.scale(zoom.value, zoom.value)

  // Subtle 4-quadrant sector crosshairs in global constellation mode (labels live cleanly in corner HUD!)
  if (!focusId.value && quadrantLayout.value) {
    ctx.save()
    ctx.strokeStyle = dark ? 'rgba(148,163,184,0.18)' : 'rgba(15,23,42,0.16)'
    ctx.lineWidth = 1.2 / zoom.value
    ctx.setLineDash([6 / zoom.value, 6 / zoom.value])
    ctx.beginPath()
    ctx.moveTo(-820, 0); ctx.lineTo(820, 0)
    ctx.moveTo(0, -600); ctx.lineTo(0, 600)
    ctx.stroke()
    ctx.restore()
  }

  const activeId = hoveredId.value || selectedId.value
  const activePeers = new Set<string>()
  if (activeId) {
    activePeers.add(activeId)
    for (const e of simEdges) {
      if (e.from === activeId) activePeers.add(e.to)
      if (e.to === activeId) activePeers.add(e.from)
    }
  }

  // Draw edges
  for (const e of simEdges) {
    const a = simNodeMap.get(e.from)
    const b = simNodeMap.get(e.to)
    if (!a || !b) continue
    const meta = EDGE_META[e.kind] || { color: '#64748b' }
    const isActive = !activeId || e.from === activeId || e.to === activeId
    ctx.save()
    ctx.globalAlpha = isActive ? (e.kind === 'mentions' ? 0.42 : 0.78) : 0.12
    ctx.strokeStyle = meta.color
    ctx.lineWidth = isActive && activeId ? 2.1 : (e.kind === 'mentions' ? 1.0 : 1.5)
    if (meta.dashed) ctx.setLineDash([5, 4])

    ctx.beginPath()
    ctx.moveTo(a.x, a.y)
    ctx.lineTo(b.x, b.y)
    ctx.stroke()

    if (e.directed) {
      const ang = Math.atan2(b.y - a.y, b.x - a.x)
      const tipX = b.x - Math.cos(ang) * (b.radius + 4)
      const tipY = b.y - Math.sin(ang) * (b.radius + 4)
      const sz = 6.5
      ctx.setLineDash([])
      ctx.fillStyle = meta.color
      ctx.beginPath()
      ctx.moveTo(tipX, tipY)
      ctx.lineTo(tipX - sz * Math.cos(ang - 0.45), tipY - sz * Math.sin(ang - 0.45))
      ctx.lineTo(tipX - sz * Math.cos(ang + 0.45), tipY - sz * Math.sin(ang + 0.45))
      ctx.closePath()
      ctx.fill()
    }

    // Crisp edge relationship pill when hovering/selecting a node
    if (activeId && isActive && e.kind !== 'mentions') {
      const mx = (a.x + b.x) / 2
      const my = (a.y + b.y) / 2
      const tag = e.kind === 'synergizes_with' ? '协同' : e.kind === 'requires' ? '依赖' : e.kind === 'alternative_to' ? '对照' : ''
      if (tag) {
        ctx.setLineDash([])
        ctx.font = '700 9.5px "Manrope", "PingFang SC", sans-serif'
        ctx.textAlign = 'center'
        ctx.textBaseline = 'middle'
        const tw = ctx.measureText(tag).width + 8
        ctx.fillStyle = dark ? '#0d1117' : '#ffffff'
        ctx.fillRect(mx - tw / 2, my - 7, tw, 14)
        ctx.strokeStyle = meta.color
        ctx.lineWidth = 1
        ctx.strokeRect(mx - tw / 2, my - 7, tw, 14)
        ctx.fillStyle = meta.color
        ctx.fillText(tag, mx, my + 0.5)
      }
    }
    ctx.restore()
  }

  // Draw nodes
  for (const node of simNodes) {
    const domColor = DOMAIN_META[node.entry.type]?.color || '#10b981'
    const dimmed = activeId && !activePeers.has(node.id)
    const highlighted = node.id === activeId || node.id === focusId.value

    ctx.save()
    ctx.globalAlpha = dimmed ? 0.22 : 1.0

    if (highlighted) {
      ctx.beginPath()
      ctx.arc(node.x, node.y, node.radius + 5, 0, Math.PI * 2)
      ctx.fillStyle = domColor + '33'
      ctx.fill()
    }

    ctx.beginPath()
    ctx.arc(node.x, node.y, node.radius, 0, Math.PI * 2)
    ctx.fillStyle = dark ? '#161b22' : '#ffffff'
    ctx.fill()
    ctx.lineWidth = highlighted ? 2.8 : 2.0
    ctx.strokeStyle = domColor
    ctx.stroke()

    // Draw sprite icon centered inside node circle
    const img = loadIconImg(node.entry.icon)
    if (img) {
      const sz = node.radius * 1.25
      ctx.drawImage(img, node.x - sz / 2, node.y - sz / 2, sz, sz)
    }

    // Label below node (trim long non-highlighted titles to avoid dense cluster overlap)
    ctx.font = `${highlighted ? '700' : '600'} 11.5px "Manrope", "PingFang SC", "Noto Sans SC", sans-serif`
    ctx.textAlign = 'center'
    ctx.textBaseline = 'top'
    const rawLabel = node.entry.shortTitle || node.entry.title
    const label = !highlighted && rawLabel.length > 15 ? `${rawLabel.slice(0, 14)}…` : rawLabel
    const tw = ctx.measureText(label).width
    const ly = node.y + node.radius + 5
    ctx.fillStyle = dark ? 'rgba(13,17,23,0.84)' : 'rgba(248,250,252,0.9)'
    ctx.fillRect(node.x - tw / 2 - 4, ly - 1, tw + 8, 15)
    ctx.fillStyle = highlighted ? (dark ? '#f8fafc' : '#0f172a') : (dark ? '#cbd5e1' : '#334155')
    ctx.fillText(label, node.x, ly)
    ctx.restore()
  }

  ctx.restore()
}

function startLoop() {
  cancelAnimationFrame(rafId)
  const tick = () => {
    if (alpha > 0.015 || draggingNode) {
      stepPhysics()
      draw()
      rafId = requestAnimationFrame(tick)
    } else {
      draw()
    }
  }
  rafId = requestAnimationFrame(tick)
}

function screenToWorld(clientX: number, clientY: number): [number, number] {
  const canvas = canvasRef.value!
  const rect = canvas.getBoundingClientRect()
  const sx = clientX - rect.left
  const sy = clientY - rect.top
  return [
    (sx - rect.width / 2) / zoom.value - panX,
    (sy - rect.height / 2) / zoom.value - panY,
  ]
}

function hitTest(wx: number, wy: number): SimNode | null {
  for (let i = simNodes.length - 1; i >= 0; i--) {
    const n = simNodes[i]
    const dx = wx - n.x
    const dy = wy - n.y
    if (dx * dx + dy * dy <= (n.radius + 5) ** 2) return n
  }
  return null
}

function onPointerDown(e: PointerEvent) {
  const [wx, wy] = screenToWorld(e.clientX, e.clientY)
  const hit = hitTest(wx, wy)
  pointerMoved = false
  lastPX = e.clientX
  lastPY = e.clientY
  if (hit) {
    draggingNode = hit
    alpha = Math.max(alpha, 0.35)
    startLoop()
  } else {
    panning = true
  }
  ;(e.target as HTMLElement)?.setPointerCapture?.(e.pointerId)
}

function onPointerMove(e: PointerEvent) {
  const dx = e.clientX - lastPX
  const dy = e.clientY - lastPY
  if (Math.abs(dx) + Math.abs(dy) > 3) pointerMoved = true
  lastPX = e.clientX
  lastPY = e.clientY

  if (draggingNode) {
    const [wx, wy] = screenToWorld(e.clientX, e.clientY)
    draggingNode.x = wx
    draggingNode.y = wy
    alpha = Math.max(alpha, 0.25)
    draw()
    return
  }
  if (panning) {
    panX += dx / zoom.value
    panY += dy / zoom.value
    draw()
    return
  }
  const [wx, wy] = screenToWorld(e.clientX, e.clientY)
  const hit = hitTest(wx, wy)
  const nextHover = hit ? hit.id : ''
  if (nextHover !== hoveredId.value) {
    hoveredId.value = nextHover
    draw()
  }
}

function onPointerUp(e: PointerEvent) {
  if (draggingNode && !pointerMoved) {
    selectedId.value = draggingNode.id
    draw()
  } else if (!draggingNode && !pointerMoved) {
    selectedId.value = ''
    draw()
  }
  draggingNode = null
  panning = false
  ;(e.target as HTMLElement)?.releasePointerCapture?.(e.pointerId)
}

function onDblClick(e: MouseEvent) {
  const [wx, wy] = screenToWorld(e.clientX, e.clientY)
  const hit = hitTest(wx, wy)
  if (hit) router.go(hit.entry.slug)
}

function onWheel(e: WheelEvent) {
  if (props.embedded && !e.ctrlKey && !e.metaKey) return
  e.preventDefault()
  const factor = e.deltaY < 0 ? 1.12 : 0.89
  zoom.value = Math.max(0.35, Math.min(2.4, Number((zoom.value * factor).toFixed(2))))
  draw()
}

function setFocus(id: string) {
  focusId.value = id
  selectedId.value = id
  searchText.value = ''
  if (!props.embedded && typeof window !== 'undefined') {
    const u = new URL(window.location.href)
    if (id) u.searchParams.set('focus', id)
    else u.searchParams.delete('focus')
    window.history.replaceState({}, '', u.toString())
  }
}

function stepZoom(delta: number) {
  zoom.value = Math.max(0.35, Math.min(2.4, Number((zoom.value + delta).toFixed(2))))
  draw()
}

function resetView() {
  fitToView()
}

function onResize() { draw() }

onMounted(() => {
  if (typeof window !== 'undefined') {
    if (!props.embedded) {
      const q = new URLSearchParams(window.location.search).get('focus')
      if (q && getNode(q)) {
        focusId.value = q
        selectedId.value = q
      }
    }
    window.addEventListener('resize', onResize)
  }
  rebuildSimulation()
  if (typeof requestAnimationFrame !== 'undefined') {
    requestAnimationFrame(() => fitToView())
  }
})

onUnmounted(() => {
  cancelAnimationFrame(rafId)
  if (typeof window !== 'undefined') window.removeEventListener('resize', onResize)
})

watch([focusId, includeMentions, quadrantLayout, hopDepth, activeDomains, activeEdgeKinds], () => rebuildSimulation(), { deep: true })
watch(isDark, () => draw())
</script>

<template>
  <!-- EMBEDDED HOMEPAGE CENTERPIECE MODE -->
  <section v-if="embedded" class="iw-moe-card iw-home-graph-card">
    <div class="iw-home-graph-head">
      <div class="iw-moe-sec-bar" style="margin-bottom:0;">
        <h2>知识图谱</h2>
        <span class="iw-home-graph-count iw-mono">{{ filteredGraph.nodeIds.length }} 节点 · {{ filteredGraph.edges.length }} 关系</span>
      </div>

      <div class="iw-home-graph-tools">
        <div class="iw-graph-search-box iw-home-graph-search">
          <input
            v-model="searchText"
            type="search"
            class="iw-plans-search"
            placeholder="定位节点（PD / FP4 / B300）..."
            aria-label="定位图谱节点"
          />
          <div v-if="searchMatches.length" class="iw-graph-search-menu">
            <button
              v-for="m in searchMatches"
              :key="m.id"
              type="button"
              @click="setFocus(m.id)"
            >
              <img :src="iconUrl(m.icon)" width="16" height="16" alt="" />
              <span>{{ m.title }}</span>
              <small>{{ m.badge }}</small>
            </button>
          </div>
        </div>

        <button v-if="focusId" type="button" class="iw-btn-ghost" @click="setFocus('')">返回全局</button>
        <button
          type="button"
          class="iw-btn-ghost"
          :class="{ 'is-tech-tree': isTechTreeMode }"
          @click="toggleTechTreeMode"
        >
          {{ isTechTreeMode ? '✓ 依赖树' : '依赖树' }}
        </button>
        <a :href="$u(focusId ? `/graph/?focus=${encodeURIComponent(focusId)}` : '/graph/')" class="iw-home-graph-full">
          全屏探索 ↗
        </a>
      </div>
    </div>

    <div class="iw-home-graph-pills">
      <div class="iw-graph-pills">
        <button
          v-for="dom in ['concept', 'hardware', 'model', 'plan']"
          :key="dom"
          type="button"
          class="iw-graph-dom-pill"
          :class="{ active: activeDomains[dom] }"
          :style="{ '--dom-c': DOMAIN_META[dom].color }"
          @click="activeDomains[dom] = !activeDomains[dom]"
        >
          <i class="iw-graph-dot"></i>
          {{ DOMAIN_META[dom].label }}
        </button>
      </div>
      <div class="iw-graph-legend">
        <button
          v-for="ek in ['synergizes_with', 'requires', 'alternative_to']"
          :key="ek"
          type="button"
          class="iw-graph-edge-btn"
          :class="{ active: activeEdgeKinds[ek] }"
          @click="activeEdgeKinds[ek] = !activeEdgeKinds[ek]"
        >
          <i :style="{ background: EDGE_META[ek].color }"></i>{{ EDGE_META[ek].label }}
        </button>
      </div>
    </div>

    <div ref="containerRef" class="iw-home-graph-stage">
      <canvas
        ref="canvasRef"
        class="iw-graph-canvas"
        :class="{ pointer: Boolean(hoveredId) }"
        @pointerdown="onPointerDown"
        @pointermove="onPointerMove"
        @pointerup="onPointerUp"
        @dblclick="onDblClick"
        @wheel="onWheel"
      />

      <div v-if="!focusId && quadrantLayout" class="iw-graph-quad-hud">
        <button type="button" class="iw-q-badge is-tl" @click="zoomToQuadrant('hw')">硬件与互联</button>
        <button type="button" class="iw-q-badge is-tr" @click="zoomToQuadrant('model')">模型与量化</button>
        <button type="button" class="iw-q-badge is-bl" @click="zoomToQuadrant('engine')">引擎与调度</button>
        <button type="button" class="iw-q-badge is-br" @click="zoomToQuadrant('cache')">缓存与评测</button>
      </div>

      <div class="iw-graph-zoom-tools">
        <button type="button" title="放大" @click="stepZoom(0.2)">+</button>
        <button type="button" title="缩小" @click="stepZoom(-0.2)">−</button>
        <button type="button" title="重置视角" @click="resetView">⟲</button>
      </div>

      <!-- Translucent Floating Node Inspector HUD (Bottom-Left) -->
      <div v-if="inspectNode" class="iw-graph-float-hud">
        <div class="iw-gfh-top">
          <img :src="iconUrl(inspectNode.icon)" width="26" height="26" alt="" class="iw-gfh-ic" />
          <div style="min-width:0;flex:1;">
            <strong :class="inspectNode.colorToken">{{ inspectNode.title }}</strong>
            <small>{{ inspectNode.badge }}</small>
          </div>
          <a :href="inspectNode.slug" class="iw-btn-primary" style="padding:4px 10px;font-size:12px;">打开词条 →</a>
          <button
            v-if="focusId !== inspectNode.id"
            type="button"
            class="iw-btn-ghost"
            style="padding:3px 8px;font-size:11.5px;"
            @click="setFocus(inspectNode.id)"
          >聚焦</button>
        </div>
        <p class="iw-gfh-desc">{{ inspectNode.summary }}</p>
      </div>
      <div v-else class="iw-graph-float-hint">
        拖拽节点 · 双击直达词条 · 点击四角象限缩放
      </div>
    </div>
  </section>

  <!-- STANDALONE FULL-PAGE GRAPH EXPLORER (/graph/) -->
  <div v-else class="iw-graph-page">
    <header class="iw-graph-header">
      <div class="iw-graph-title-area">
        <h1>交互知识图谱</h1>
        <p>
          拖拽节点、滚轮缩放、双击进入词条页。当前视图：<strong>{{ filteredGraph.nodeIds.length }}</strong> 个节点 / <strong>{{ filteredGraph.edges.length }}</strong> 条关系边。
        </p>
      </div>

      <div class="iw-graph-controls">
        <div class="iw-graph-search-box">
          <input
            v-model="searchText"
            type="search"
            class="iw-plans-search"
            placeholder="定位节点（如 PD 分离 / B300 / FP4）..."
            aria-label="定位图谱节点"
          />
          <div v-if="searchMatches.length" class="iw-graph-search-menu">
            <button
              v-for="m in searchMatches"
              :key="m.id"
              type="button"
              @click="setFocus(m.id)"
            >
              <img :src="iconUrl(m.icon)" width="16" height="16" alt="" />
              <span>{{ m.title }}</span>
              <small>{{ m.badge }}</small>
            </button>
          </div>
        </div>

        <button v-if="focusId" type="button" class="iw-btn-ghost" @click="setFocus('')">
          退出邻域聚焦（看全局）
        </button>

        <div v-if="focusId" class="iw-seg">
          <button type="button" :class="{ active: hopDepth === 1 }" @click="hopDepth = 1">1 跳邻域</button>
          <button type="button" :class="{ active: hopDepth === 2 }" @click="hopDepth = 2">2 跳扩散</button>
        </div>

        <label v-if="!focusId" class="iw-graph-toggle">
          <input v-model="quadrantLayout" type="checkbox" />
          <span>四象限星域</span>
        </label>

        <button
          type="button"
          class="iw-btn-ghost"
          :class="{ 'is-tech-tree': isTechTreeMode }"
          @click="toggleTechTreeMode"
        >
          {{ isTechTreeMode ? '✓ 仅技术依赖树' : '技术依赖树模式' }}
        </button>

        <label class="iw-graph-toggle">
          <input v-model="includeMentions" type="checkbox" />
          <span>含正文引用边</span>
        </label>
      </div>

      <div class="iw-graph-filters">
        <div class="iw-graph-pills">
          <button
            v-for="dom in ['concept', 'hardware', 'model', 'plan', 'provider', 'doc']"
            :key="dom"
            type="button"
            class="iw-graph-dom-pill"
            :class="{ active: activeDomains[dom] }"
            :style="{ '--dom-c': DOMAIN_META[dom].color }"
            @click="activeDomains[dom] = !activeDomains[dom]"
          >
            <i class="iw-graph-dot"></i>
            {{ DOMAIN_META[dom].label }}
          </button>
        </div>

        <div class="iw-graph-legend">
          <button
            v-for="ek in ['synergizes_with', 'requires', 'alternative_to', 'runs_model']"
            :key="ek"
            type="button"
            class="iw-graph-edge-btn"
            :class="{ active: activeEdgeKinds[ek] }"
            @click="activeEdgeKinds[ek] = !activeEdgeKinds[ek]; if (ek === 'runs_model') activeEdgeKinds.uses_hardware = activeEdgeKinds[ek]"
          >
            <i :style="{ background: EDGE_META[ek].color }"></i>{{ EDGE_META[ek].label }}
          </button>
        </div>
      </div>
    </header>

    <div ref="containerRef" class="iw-graph-stage">
      <div class="iw-graph-canvas-wrap">
        <canvas
          ref="canvasRef"
          class="iw-graph-canvas"
          :class="{ pointer: Boolean(hoveredId) }"
          @pointerdown="onPointerDown"
          @pointermove="onPointerMove"
          @pointerup="onPointerUp"
          @dblclick="onDblClick"
          @wheel.prevent="onWheel"
        />
        <div v-if="!focusId && quadrantLayout" class="iw-graph-quad-hud">
          <button type="button" class="iw-q-badge is-tl" @click="zoomToQuadrant('hw')">硬件与互联</button>
          <button type="button" class="iw-q-badge is-tr" @click="zoomToQuadrant('model')">模型与量化</button>
          <button type="button" class="iw-q-badge is-bl" @click="zoomToQuadrant('engine')">引擎与调度</button>
          <button type="button" class="iw-q-badge is-br" @click="zoomToQuadrant('cache')">缓存与评测</button>
        </div>

        <div class="iw-graph-zoom-tools">
          <button type="button" title="放大" @click="stepZoom(0.2)">+</button>
          <button type="button" title="缩小" @click="stepZoom(-0.2)">−</button>
          <button type="button" title="重置视角" @click="resetView">⟲</button>
        </div>
      </div>

      <aside class="iw-graph-panel">
        <template v-if="inspectNode">
          <div class="iw-gp-head">
            <img :src="iconUrl(inspectNode.icon)" width="36" height="36" alt="" class="iw-gp-icon" />
            <div>
              <strong class="iw-gp-title" :class="inspectNode.colorToken">{{ inspectNode.title }}</strong>
              <span class="iw-gp-badge">{{ inspectNode.badge }}</span>
            </div>
          </div>
          <p class="iw-gp-desc">{{ inspectNode.summary }}</p>
          <div class="iw-gp-actions">
            <a :href="inspectNode.slug" class="iw-btn-primary">打开词条页 →</a>
            <button v-if="focusId !== inspectNode.id" type="button" class="iw-btn-ghost" @click="setFocus(inspectNode.id)">
              聚焦邻域
            </button>
          </div>

          <div v-if="inspectNeighbors.length" class="iw-gp-rels">
            <h3>关联节点（{{ inspectNeighbors.length }}）</h3>
            <ul>
              <li v-for="nb in inspectNeighbors" :key="nb.kindLabel + nb.peer.id">
                <span class="iw-gp-kind" :style="{ color: nb.color }">{{ nb.kindLabel }}</span>
                <button type="button" class="iw-gp-peer" @click="setFocus(nb.peer.id)">
                  <img :src="iconUrl(nb.peer.icon)" width="14" height="14" alt="" />
                  {{ nb.peer.shortTitle || nb.peer.title }}
                </button>
                <small v-if="nb.note">{{ nb.note }}</small>
              </li>
            </ul>
          </div>
        </template>
        <div v-else class="iw-gp-empty">
          <strong>点击或悬停任意节点</strong>
          <p>查看该词条的协同组合、前置依赖、路线对照与实测方案关联，或通过顶部输入框直接聚焦某一核心概念。</p>
          <div class="iw-gp-stats-grid">
            <div><small>当前节点</small><strong class="iw-mono">{{ filteredGraph.nodeIds.length }}</strong></div>
            <div><small>关系连边</small><strong class="iw-mono">{{ filteredGraph.edges.length }}</strong></div>
            <div><small>操作方式</small><strong>拖拽 / 滚轮</strong></div>
            <div><small>进入词条</small><strong>双击节点</strong></div>
          </div>
          <div class="iw-gp-quick-lbl">常用枢纽入口</div>
          <div class="iw-gp-quick">
            <button type="button" @click="setFocus('concept:pd')">PD 分离</button>
            <button type="button" @click="setFocus('concept:fp4')">FP4 / NVFP4</button>
            <button type="button" @click="setFocus('concept:mla')">MLA</button>
            <button type="button" @click="setFocus('hardware:b300')">B300 SXM6</button>
            <button type="button" @click="setFocus('model:deepseek/deepseek-r1')">DeepSeek-R1</button>
            <button type="button" @click="setFocus('concept:roofline-model')">Roofline</button>
            <button type="button" @click="setFocus('concept:parallelism')">并行策略</button>
          </div>
        </div>
      </aside>
    </div>
  </div>
</template>
