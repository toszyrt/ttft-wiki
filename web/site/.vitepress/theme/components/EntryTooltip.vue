<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { getNode, getNodeByHref, graph, iconUrl, type EntryNode } from '../data'

const visible = ref(false)
const tip = ref<EntryNode | null>(null)
const pos = ref({ left: '0px', top: '0px' })

let timer: any = null
let activeEl: Element | null = null

const tipMeta = computed(() => {
  const n = tip.value
  if (!n) return []
  const pills: string[] = []
  const outs: any[] = graph.outlinks?.[n.id] || []
  const ins: any[] = graph.backlinks?.[n.id] || []
  const synCount = new Set([
    ...outs.filter((e) => e.kind === 'synergizes_with').map((e) => e.to),
    ...ins.filter((e) => e.kind === 'synergizes_with').map((e) => e.from),
  ]).size
  const reqCount = outs.filter((e) => e.kind === 'requires').length
  const enCount = ins.filter((e) => e.kind === 'requires').length
  if (synCount) pills.push(`${synCount} 协同`)
  if (reqCount) pills.push(`${reqCount} 前置`)
  if (enCount) pills.push(`支撑 ${enCount} 项`)
  if (n.planCount > 0) pills.push(`${n.planCount} 套实测方案`)
  return pills.slice(0, 3)
})

function hide() {
  clearTimeout(timer)
  activeEl = null
  visible.value = false
}

function showFor(link: HTMLAnchorElement) {
  const entryId = link.getAttribute('data-iw-entry')
  const node = entryId ? getNode(entryId) : getNodeByHref(link.getAttribute('href') || '')
  if (!node) return
  tip.value = node
  const r = link.getBoundingClientRect()
  const w = Math.min(340, window.innerWidth - 24)
  const h = 132
  const left = Math.max(12, Math.min(window.innerWidth - w - 12, r.left + r.width / 2 - w / 2))
  const top = r.top > h + 18 ? r.top - h - 10 : Math.min(window.innerHeight - h - 12, r.bottom + 10)
  pos.value = { left: `${left}px`, top: `${top}px` }
  visible.value = true
}

function onOver(e: PointerEvent) {
  if (e.pointerType === 'touch') return
  const target = (e.target as Element | null)?.closest(
    'a[data-iw-tip], a[data-iw-entry], a.iw-navbox-link, a.iw-wiki-flat-item, a.iw-codex-link'
  ) as HTMLAnchorElement | null
  if (!target || target === activeEl) return
  clearTimeout(timer)
  activeEl = target
  timer = setTimeout(() => showFor(target), 170)
}

function onOut(e: PointerEvent) {
  if (activeEl && !activeEl.contains(e.relatedTarget as Node | null)) hide()
}

onMounted(() => {
  document.addEventListener('pointerover', onOver)
  document.addEventListener('pointerout', onOut)
  window.addEventListener('scroll', hide, { passive: true })
})
onUnmounted(() => {
  document.removeEventListener('pointerover', onOver)
  document.removeEventListener('pointerout', onOut)
  window.removeEventListener('scroll', hide)
})
</script>

<template>
  <Teleport to="body">
    <div v-if="visible && tip" class="iw-tooltip" :style="pos" role="tooltip">
      <div class="iw-tooltip-art">
        <img :src="iconUrl(tip.icon)" alt="" aria-hidden="true" />
      </div>
      <div>
        <div class="iw-tooltip-head">
          <span class="iw-tooltip-title" :class="tip.colorToken">{{ tip.title }}</span>
          <span v-if="tip.titleZh" class="iw-tooltip-zh">{{ tip.titleZh }}</span>
          <span v-if="tip.badge" class="iw-tooltip-badge">{{ tip.badge }}</span>
        </div>
        <p class="iw-tooltip-desc">{{ tip.summary }}</p>
        <div v-if="tipMeta.length" class="iw-tooltip-meta">
          <span v-for="m in tipMeta" :key="m">{{ m }}</span>
        </div>
      </div>
    </div>
  </Teleport>
</template>
