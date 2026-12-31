<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useData } from 'vitepress'
import { fmt, getNode } from '../data'

interface LayerCell {
  index: number
  kind: string
  color: string
  groupLabel: string
  attn: string
  ffn: string
  isMoe: boolean
  specials: string[]
}

interface HitPoly {
  layerIndex: number
  pts: Array<[number, number]>
  depth: number
}

const props = defineProps<{ id: string }>()
const { isDark } = useData()
const node = computed(() => getNode(props.id))
const viz = computed(() => node.value?.data?.architectureViz || null)

const canvasRef = ref<HTMLCanvasElement | null>(null)
const selectedLayer = ref<number>(1)
const hoveredLayer = ref<number | null>(null)
const activeLegend = ref<string | null>(null)
const animateFlow = ref<boolean>(true)

// 3D Orbit camera state (radians)
const yaw = ref<number>(-0.52)
const pitch = ref<number>(0.36)
const zoom = ref<number>(1.0)
let dragging = false
let dragMoved = false
let lastX = 0
let lastY = 0
let rafId = 0
let pulsePos = 0
let hitPolys: HitPoly[] = []
const explodeOffsets = new Map<number, number>()

const legendMap = computed(() => {
  const m = new Map<string, any>()
  for (const item of viz.value?.layerLegend || []) m.set(item.key, item)
  return m
})

const layers = computed<LayerCell[]>(() => {
  const v = viz.value
  if (!v) return []
  const out: LayerCell[] = []
  const specialsMap: Record<string, string[]> = v.specialLayers || {}
  for (const g of v.layerGroups || []) {
    for (let i = g.from; i <= g.to; i++) {
      let kind = g.kind || 'default'
      if (g.pattern?.length) {
        kind = g.pattern[(i - g.from) % g.pattern.length]
      }
      const leg = legendMap.value.get(kind)
      const attn = (g.attnByKind && g.attnByKind[kind]) || g.attn || ''
      const ffn = g.ffn || ''
      out.push({
        index: i,
        kind,
        color: leg?.color || '#059669',
        groupLabel: g.label || '',
        attn,
        ffn,
        isMoe: /moe/i.test(ffn),
        specials: specialsMap[String(i)] || [],
      })
    }
  }
  return out
})

const currentLayer = computed(() => {
  const idx = hoveredLayer.value ?? selectedLayer.value
  return layers.value.find((l) => l.index === idx) || layers.value[0] || null
})

const activeRatio = computed(() => {
  const v = viz.value
  if (!v || !v.totalParamsB) return 100
  return Math.min(100, Math.max(2, (v.activeParamsB / v.totalParamsB) * 100))
})

const dataflowNodes = computed(() =>
  (viz.value?.dataflow || []).map((step: any) => ({
    ...step,
    target: step.conceptId ? getNode(step.conceptId) : null,
  }))
)

const vitNode = computed(() => (viz.value?.visionEncoder?.conceptId ? getNode(viz.value.visionEncoder.conceptId) : null))
const moeNode = computed(() => (viz.value?.moe?.conceptId ? getNode(viz.value.moe.conceptId) : null))

function isHighlighted(layer: LayerCell): boolean {
  if (!activeLegend.value) return true
  return layer.kind === activeLegend.value || layer.specials.includes(activeLegend.value)
}

function toggleLegend(key: string) {
  activeLegend.value = activeLegend.value === key ? null : key
}

function setPreset(mode: 'iso' | 'front' | 'top' | 'reset') {
  if (mode === 'iso' || mode === 'reset') {
    yaw.value = -0.52
    pitch.value = 0.36
    zoom.value = 1.0
  } else if (mode === 'front') {
    yaw.value = -0.08
    pitch.value = 0.14
    zoom.value = 1.05
  } else if (mode === 'top') {
    yaw.value = -0.52
    pitch.value = 1.05
    zoom.value = 1.05
  }
}

function stepZoom(delta: number) {
  zoom.value = Math.max(0.68, Math.min(1.65, Number((zoom.value + delta).toFixed(2))))
}

// Color utilities for 3D directional shading
function hexToRgb(hex: string): [number, number, number] {
  const clean = hex.replace('#', '')
  const n = parseInt(clean.length === 3 ? clean.split('').map((c) => c + c).join('') : clean, 16)
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255]
}

function shade(hex: string, factor: number, alpha = 1): string {
  const [r, g, b] = hexToRgb(hex)
  const clamp = (x: number) => Math.max(0, Math.min(255, Math.round(x)))
  return `rgba(${clamp(r * factor)}, ${clamp(g * factor)}, ${clamp(b * factor)}, ${alpha})`
}

function pointInPoly(px: number, py: number, pts: Array<[number, number]>): boolean {
  let inside = false
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const [xi, yi] = pts[i]
    const [xj, yj] = pts[j]
    const intersect = yi > py !== yj > py && px < ((xj - xi) * (py - yi)) / (yj - yi + 1e-9) + xi
    if (intersect) inside = !inside
  }
  return inside
}

// Project right-handed 3D point (x right, y up, z toward viewer) to 2D screen + depth (+z2 = closer)
function project(
  x: number, y: number, z: number,
  cx: number, cy: number, scale: number,
  cyaw: number, syaw: number, cpitch: number, spitch: number
): [number, number, number] {
  // Rotate around Y (yaw): positive yaw rotates front (+z) toward right (+x)
  const x1 = x * cyaw + z * syaw
  const z1 = -x * syaw + z * cyaw
  // Rotate around X (pitch): positive pitch tilts top (+y) toward viewer (+z) and front (+z) downward
  const y2 = y * cpitch - z1 * spitch
  const z2 = y * spitch + z1 * cpitch
  const fov = 920
  const persp = fov / Math.max(180, fov + 240 - z2)
  return [cx + x1 * scale * persp, cy - y2 * scale * persp, z2]
}

interface DrawFace {
  pts: Array<[number, number]>
  depth: number
  fill: string
  stroke: string
  lineWidth: number
  layerIndex?: number
}

function pushBox(
  faces: DrawFace[],
  x0: number, y0: number, z0: number,
  x1: number, y1: number, z1: number,
  color: string,
  alpha: number,
  strokeColor: string,
  lineWidth: number,
  proj: (x: number, y: number, z: number) => [number, number, number],
  layerIndex?: number,
  glowBoost = 1.0
) {
  const v = [
    proj(x0, y0, z0), // 0
    proj(x1, y0, z0), // 1
    proj(x1, y0, z1), // 2
    proj(x0, y0, z1), // 3
    proj(x0, y1, z0), // 4
    proj(x1, y1, z0), // 5
    proj(x1, y1, z1), // 6
    proj(x0, y1, z1), // 7
  ]
  const quads: Array<{ idx: [number, number, number, number]; shadeF: number }> = [
    { idx: [4, 7, 6, 5], shadeF: 1.18 * glowBoost }, // top (+y)
    { idx: [0, 1, 2, 3], shadeF: 0.58 * glowBoost }, // bottom (-y)
    { idx: [3, 2, 6, 7], shadeF: 0.96 * glowBoost }, // front (+z)
    { idx: [0, 4, 5, 1], shadeF: 0.72 * glowBoost }, // back (-z)
    { idx: [2, 1, 5, 6], shadeF: 0.84 * glowBoost }, // right (+x)
    { idx: [0, 3, 7, 4], shadeF: 0.78 * glowBoost }, // left (-x)
  ]
  for (const q of quads) {
    const p0 = v[q.idx[0]]
    const p1 = v[q.idx[1]]
    const p2 = v[q.idx[2]]
    const p3 = v[q.idx[3]]
    // Backface culling in screen space (outward-facing right-handed quads have cross < 0)
    const cross = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
    if (cross >= 0 && alpha > 0.45) continue
    const depth = (p0[2] + p1[2] + p2[2] + p3[2]) * 0.25
    faces.push({
      pts: [[p0[0], p0[1]], [p1[0], p1[1]], [p2[0], p2[1]], [p3[0], p3[1]]],
      depth,
      fill: shade(color, q.shadeF, alpha),
      stroke: strokeColor,
      lineWidth,
      layerIndex,
    })
  }
}

function renderScene() {
  const canvas = canvasRef.value
  const list = layers.value
  if (!canvas || !list.length) return
  const wrap = canvas.parentElement
  if (!wrap) return
  const dpr = Math.min(window.devicePixelRatio || 1, 2)
  const W = wrap.clientWidth
  const H = wrap.clientHeight
  if (W < 10 || H < 10) return
  const w = Math.round(W * dpr)
  const h = Math.round(H * dpr)
  if (canvas.width !== w || canvas.height !== h) {
    canvas.width = w
    canvas.height = h
  }
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)

  const dark = isDark.value

  // Subtle radial backdrop
  const bg = ctx.createRadialGradient(W * 0.48, H * 0.42, 20, W * 0.5, H * 0.5, Math.max(W, H) * 0.72)
  if (dark) {
    bg.addColorStop(0, '#132028')
    bg.addColorStop(1, '#0b1218')
  } else {
    bg.addColorStop(0, '#f7fbfa')
    bg.addColorStop(1, '#eaf2f0')
  }
  ctx.fillStyle = bg
  ctx.fillRect(0, 0, W, H)

  const cyaw = Math.cos(yaw.value)
  const syaw = Math.sin(yaw.value)
  const cpitch = Math.cos(pitch.value)
  const spitch = Math.sin(pitch.value)

  const n = list.length
  const totalHeight = 270
  const pitchStep = totalHeight / Math.max(n, 1)
  const slabH = Math.max(2.3, pitchStep * 0.64)
  const baseY = -totalHeight / 2 - 12
  const scale = Math.min(W / 370, H / 360) * zoom.value
  const cx = W * (viz.value?.visionEncoder ? 0.54 : 0.5)
  const cy = H * 0.51

  const proj = (x: number, y: number, z: number) =>
    project(x, y, z, cx, cy, scale, cyaw, syaw, cpitch, spitch)

  // Floor reference grid
  ctx.save()
  ctx.strokeStyle = dark ? 'rgba(148, 163, 184, 0.11)' : 'rgba(15, 23, 42, 0.08)'
  ctx.lineWidth = 1
  const gY = baseY - 16
  for (let g = -120; g <= 120; g += 30) {
    const a = proj(g, gY, -100)
    const b = proj(g, gY, 100)
    ctx.beginPath()
    ctx.moveTo(a[0], a[1])
    ctx.lineTo(b[0], b[1])
    ctx.stroke()
    const c = proj(-120, gY, g * 0.83)
    const d = proj(120, gY, g * 0.83)
    ctx.beginPath()
    ctx.moveTo(c[0], c[1])
    ctx.lineTo(d[0], d[1])
    ctx.stroke()
  }
  ctx.restore()

  const faces: DrawFace[] = []

  // 1. Base Embedding Platform
  pushBox(
    faces,
    -76, baseY - 10, -48,
    76, baseY - 2, 48,
    dark ? '#334155' : '#64748b',
    0.85,
    dark ? 'rgba(255,255,255,0.16)' : 'rgba(15,23,42,0.16)',
    0.8,
    proj
  )

  // 2. Companion 3D Vision Encoder Tower (for multimodal models)
  if (viz.value?.visionEncoder) {
    const vitLayers = Math.min(12, Math.max(6, Math.round(viz.value.visionEncoder.layers / 3)))
    const vitH = 110
    const vitStep = vitH / vitLayers
    for (let i = 0; i < vitLayers; i++) {
      const y0 = baseY + i * vitStep
      pushBox(
        faces,
        -132, y0, -24,
        -96, y0 + vitStep * 0.62, 24,
        '#0ea5e9',
        0.72,
        dark ? 'rgba(186,230,253,0.35)' : 'rgba(14,165,233,0.45)',
        0.7,
        proj
      )
    }
    // Connector bridge from ViT to base embedding
    pushBox(
      faces,
      -96, baseY - 7, -8,
      -76, baseY - 3, 8,
      '#38bdf8',
      0.8,
      'rgba(56,189,248,0.5)',
      0.7,
      proj
    )
  }

  // 3. Stacked 3D Transformer Layers (Attention slab + MoE/MLP slab + Special KV/EG beacons)
  // Build hitPolys strictly from resting (un-exploded) layer slabs so hover/click never oscillates!
  const restingHitFaces: DrawFace[] = []
  for (let i = 0; i < n; i++) {
    const layer = list[i]
    const y0 = baseY + 6 + i * pitchStep
    const y1 = y0 + slabH
    const isSelected = layer.index === selectedLayer.value
    const isHovered = layer.index === hoveredLayer.value
    const isActive = isSelected || isHovered
    const hi = isHighlighted(layer)

    // Resting hit volume (un-exploded, spans Attention + MoE seamlessly with zero mid-gap)
    pushBox(
      restingHitFaces,
      -68, y0, -38,
      68, y1, 38,
      layer.color,
      1,
      '',
      0,
      proj,
      layer.index,
      1
    )

    // Smooth drawer slide ONLY for clicked selectedLayer (hover highlights in place without jitter)
    const targetExplode = isSelected ? 16 : 0
    const prevExplode = explodeOffsets.get(layer.index) ?? targetExplode
    const explodeZ = Math.abs(targetExplode - prevExplode) < 0.08
      ? targetExplode
      : prevExplode + (targetExplode - prevExplode) * 0.24
    explodeOffsets.set(layer.index, explodeZ)

    // Animated pulse boost as token wave climbs the tower
    const dist = Math.abs(i - pulsePos)
    const pulse = animateFlow.value && hi ? Math.max(0, 1 - dist / 3.2) : 0
    const alpha = !hi ? 0.14 : isActive ? 0.98 : 0.78 + pulse * 0.18
    const boost = isHovered ? 1.28 : isSelected ? 1.22 : 1.0 + pulse * 0.22
    const stroke = isHovered && !isSelected
      ? (dark ? '#fde68a' : '#d4481e')
      : isSelected
        ? (dark ? '#ecfdf5' : '#064e3b')
        : !hi
          ? (dark ? 'rgba(148,163,184,0.18)' : 'rgba(100,116,139,0.22)')
          : (dark ? 'rgba(255,255,255,0.22)' : 'rgba(15,23,42,0.16)')
    const lw = isActive ? 1.4 : 0.65

    // Left Half: Attention Core
    pushBox(
      faces,
      -68, y0, -38 + explodeZ,
      -4, y1, 38 + explodeZ,
      layer.color,
      alpha,
      stroke,
      lw,
      proj,
      layer.index,
      boost
    )

    // Right Half: MoE Expert Pillars (3 visual routed banks) or Solid Dense MLP
    if (layer.isMoe) {
      const banks: Array<[number, number]> = [[-34, -14], [-10, 10], [14, 34]]
      for (let b = 0; b < banks.length; b++) {
        const [zb0, zb1] = banks[b]
        const activeExpert = (i + b) % 3 === 0 || isActive
        const expertColor = activeExpert ? layer.color : (dark ? '#475569' : '#94a3b8')
        pushBox(
          faces,
          4, y0, zb0 + explodeZ,
          68, y1, zb1 + explodeZ,
          expertColor,
          activeExpert ? alpha : alpha * 0.7,
          stroke,
          lw * 0.9,
          proj,
          layer.index,
          activeExpert ? boost : 0.95
        )
      }
    } else {
      pushBox(
        faces,
        4, y0, -38 + explodeZ,
        68, y1, 38 + explodeZ,
        layer.color,
        alpha * 0.9,
        stroke,
        lw,
        proj,
        layer.index,
        boost * 0.94
      )
    }

    // Special Side Beacons (KV compression source / Engram memory)
    layer.specials.forEach((sp, sIdx) => {
      const spColor = legendMap.value.get(sp)?.color || '#d97706'
      const zOff = (sIdx - (layer.specials.length - 1) / 2) * 20
      pushBox(
        restingHitFaces,
        74, y0 - 0.5, zOff - 7,
        90, y1 + 0.5, zOff + 7,
        spColor,
        1,
        '',
        0,
        proj,
        layer.index,
        1
      )
      pushBox(
        faces,
        74, y0 - 0.5, zOff - 7 + explodeZ,
        90, y1 + 0.5, zOff + 7 + explodeZ,
        spColor,
        hi ? 0.96 : 0.2,
        dark ? '#ffffff' : '#1e293b',
        0.9,
        proj,
        layer.index,
        1.15
      )
    })
  }

  // 4. Top Output Head (LM Head + Softmax)
  const topY = baseY + 12 + n * pitchStep
  pushBox(
    faces,
    -52, topY, -32,
    52, topY + 7, 32,
    '#10b981',
    0.84,
    dark ? 'rgba(209,250,229,0.45)' : 'rgba(6,95,70,0.35)',
    0.85,
    proj
  )

  // Painter's Algorithm: back-to-front depth sort (smaller z2 is farther, larger z2 is closer)
  faces.sort((a, b) => a.depth - b.depth)
  restingHitFaces.sort((a, b) => a.depth - b.depth)

  for (const f of faces) {
    ctx.beginPath()
    ctx.moveTo(f.pts[0][0], f.pts[0][1])
    for (let k = 1; k < f.pts.length; k++) ctx.lineTo(f.pts[k][0], f.pts[k][1])
    ctx.closePath()
    ctx.fillStyle = f.fill
    ctx.fill()
    ctx.strokeStyle = f.stroke
    ctx.lineWidth = f.lineWidth
    ctx.stroke()
  }

  hitPolys = restingHitFaces
    .filter((f) => f.layerIndex != null)
    .map((f) => ({ layerIndex: f.layerIndex!, pts: f.pts, depth: f.depth }))

  // Crisp subtle 3D Axis Annotations
  ctx.save()
  ctx.font = '600 11px ui-monospace, SFMono-Regular, Menlo, monospace'
  ctx.fillStyle = dark ? 'rgba(226,232,240,0.72)' : 'rgba(15,23,42,0.62)'
  const embPos = proj(0, baseY - 12, 56)
  ctx.textAlign = 'center'
  ctx.fillText('Embedding', embPos[0], embPos[1] + 10)
  const lmPos = proj(0, topY + 18, 0)
  ctx.fillText('LM Head', lmPos[0], lmPos[1] - 8)
  if (viz.value?.visionEncoder) {
    const vitPos = proj(-116, baseY + 124, 0)
    ctx.fillText(`${viz.value.visionEncoder.layers}L ViT`, vitPos[0], vitPos[1] - 8)
  }
  ctx.restore()
}

function tick() {
  if (animateFlow.value && layers.value.length) {
    pulsePos = (pulsePos + 0.14) % (layers.value.length + 6)
  }
  renderScene()
  rafId = requestAnimationFrame(tick)
}

function pickLayerAt(clientX: number, clientY: number): number | null {
  const canvas = canvasRef.value
  if (!canvas) return null
  const rect = canvas.getBoundingClientRect()
  const px = clientX - rect.left
  const py = clientY - rect.top
  // Iterate front-to-back (reverse of painter's order)
  for (let i = hitPolys.length - 1; i >= 0; i--) {
    if (pointInPoly(px, py, hitPolys[i].pts)) {
      return hitPolys[i].layerIndex
    }
  }
  return null
}

function onPointerDown(e: PointerEvent) {
  dragging = true
  dragMoved = false
  lastX = e.clientX
  lastY = e.clientY
  ;(e.currentTarget as HTMLElement)?.setPointerCapture?.(e.pointerId)
}

function onPointerMove(e: PointerEvent) {
  if (dragging) {
    const dx = e.clientX - lastX
    const dy = e.clientY - lastY
    if (Math.abs(dx) > 2 || Math.abs(dy) > 2) dragMoved = true
    yaw.value += dx * 0.009
    pitch.value = Math.max(-0.35, Math.min(1.25, pitch.value + dy * 0.008))
    lastX = e.clientX
    lastY = e.clientY
    return
  }
  hoveredLayer.value = pickLayerAt(e.clientX, e.clientY)
}

function onPointerUp(e: PointerEvent) {
  if (dragging && !dragMoved) {
    const hit = pickLayerAt(e.clientX, e.clientY)
    if (hit != null) selectedLayer.value = hit
  }
  dragging = false
}

function onPointerLeave() {
  hoveredLayer.value = null
  dragging = false
}

function onWheel(e: WheelEvent) {
  e.preventDefault()
  stepZoom(e.deltaY > 0 ? -0.07 : 0.07)
}

onMounted(() => {
  rafId = requestAnimationFrame(tick)
})
onUnmounted(() => {
  if (rafId) cancelAnimationFrame(rafId)
})
watch([isDark, activeLegend], () => renderScene())
</script>

<template>
  <div v-if="viz" class="iw-mv3d">
    <!-- Top Header & Compact KPIs -->
    <div class="iw-mv3d-top">
      <div class="iw-mv3d-title-wrap">
        <strong>{{ viz.headline }}</strong>
        <div class="iw-mv3d-stats">
          <span>总参数 <b>{{ viz.totalParamsB }}B</b></span>
          <span>单步激活 <b>{{ viz.activeParamsB }}B</b> ({{ fmt(activeRatio, 1) }}%)</span>
          <span>深度 <b>{{ viz.totalLayers }}L</b></span>
          <span>权重 <b>{{ fmt(viz.weightGiB, 1) }} GiB</b></span>
        </div>
      </div>

      <div class="iw-mv3d-controls">
        <button type="button" @click="setPreset('iso')">等轴 3D</button>
        <button type="button" @click="setPreset('front')">正视</button>
        <button type="button" @click="setPreset('top')">俯视</button>
        <button type="button" @click="stepZoom(0.15)" aria-label="放大">+</button>
        <button type="button" @click="stepZoom(-0.15)" aria-label="缩小">−</button>
        <button type="button" :class="{ active: animateFlow }" @click="animateFlow = !animateFlow">
          {{ animateFlow ? '流动中' : '已暂停' }}
        </button>
      </div>
    </div>

    <!-- Main 2-Column 3D Viewport + Side Inspector -->
    <div class="iw-mv3d-stage">
      <div class="iw-mv3d-canvas-wrap">
        <canvas
          ref="canvasRef"
          class="iw-mv3d-canvas"
          :class="{ grabbing: dragging, pointing: hoveredLayer != null }"
          @pointerdown="onPointerDown"
          @pointermove="onPointerMove"
          @pointerup="onPointerUp"
          @pointerleave="onPointerLeave"
          @wheel="onWheel"
        />
        <span class="iw-mv3d-hint">拖拽旋转 3D 视角 / 滚轮缩放 / 点击任意层片展开</span>
      </div>

      <aside class="iw-mv3d-side">
        <!-- Legend Filter -->
        <div class="iw-mv3d-sec">
          <div class="iw-mv3d-sec-label">结构图例（点击筛选高亮）</div>
          <div class="iw-mv3d-legend">
            <button
              v-for="leg in viz.layerLegend"
              :key="leg.key"
              type="button"
              class="iw-mv3d-leg"
              :class="{ active: activeLegend === leg.key }"
              @click="toggleLegend(leg.key)"
            >
              <i class="iw-mv-swatch" :style="{ background: leg.color }"></i>
              <span>{{ leg.label }}</span>
            </button>
          </div>
        </div>

        <!-- Live Layer Inspector -->
        <div v-if="currentLayer" class="iw-mv3d-sec iw-mv3d-inspector">
          <div class="iw-mv3d-ins-head">
            <span class="iw-mv-ins-badge" :style="{ background: currentLayer.color }">L{{ currentLayer.index }}</span>
            <strong>{{ currentLayer.groupLabel }}</strong>
          </div>
          <dl class="iw-mv3d-dl">
            <div><dt>左块注意力</dt><dd>{{ currentLayer.attn }}</dd></div>
            <div><dt>右块前馈</dt><dd>{{ currentLayer.ffn }}</dd></div>
            <div v-if="currentLayer.specials.length">
              <dt>侧翼锚点</dt>
              <dd class="iw-mv-ins-special">
                {{ currentLayer.specials.map((s) => legendMap.get(s)?.label || s).join(' + ') }}
              </dd>
            </div>
          </dl>
        </div>

        <!-- Forward Dataflow Links -->
        <div class="iw-mv3d-sec">
          <div class="iw-mv3d-sec-label">单层前向数据流（点击跳转词条）</div>
          <div class="iw-mv3d-flow">
            <template v-for="(step, idx) in dataflowNodes" :key="step.stage">
              <a
                v-if="step.target"
                :href="step.target.slug"
                :data-iw-entry="step.target.id"
                class="iw-mv3d-flow-row"
              >
                <span class="iw-mv3d-step-num">{{ idx + 1 }}</span>
                <div>
                  <strong class="c-concepts">{{ step.stage }}</strong>
                  <small>{{ step.detail }}</small>
                </div>
              </a>
              <div v-else class="iw-mv3d-flow-row">
                <span class="iw-mv3d-step-num">{{ idx + 1 }}</span>
                <div>
                  <strong>{{ step.stage }}</strong>
                  <small>{{ step.detail }}</small>
                </div>
              </div>
            </template>
          </div>
          <div v-if="(viz.visionEncoder && vitNode) || (viz.moe && moeNode)" class="iw-mv3d-foot-tags">
            <a v-if="viz.visionEncoder && vitNode" :href="vitNode.slug" :data-iw-entry="vitNode.id" class="iw-concept">
              {{ viz.visionEncoder.name }}
            </a>
            <a v-if="viz.moe && moeNode" :href="moeNode.slug" :data-iw-entry="moeNode.id" class="iw-concept">
              MoE {{ viz.moe.routed }}+{{ viz.moe.shared }} (Top-{{ viz.moe.topK }})
            </a>
          </div>
        </div>
      </aside>
    </div>
  </div>
</template>
