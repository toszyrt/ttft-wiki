<script setup lang="ts">
import { nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vitepress'

interface TocItem {
  id: string
  num: string
  text: string
  level: number
}

const route = useRoute()
const items = ref<TocItem[]>([])
const activeId = ref('')

let observer: IntersectionObserver | null = null
let mutObserver: MutationObserver | null = null
let scanTimer: ReturnType<typeof setTimeout> | null = null

function slugifyHeading(el: Element, idx: number): string {
  if (el.id) return el.id
  const raw = (el.textContent || '').trim().replace(/\s+/g, '-').slice(0, 40)
  const id = raw || `sec-${idx}`
  el.id = id
  return id
}

function scanHeadings() {
  if (typeof document === 'undefined') return
  observer?.disconnect()
  const root = document.querySelector('.VPDoc .vp-doc')
  if (!root) {
    items.value = []
    return
  }
  const els = Array.from(root.querySelectorAll('h2, h3')).filter((el) => {
    if (el.closest('.iw-navbox') || el.closest('.iw-history-fold') || el.closest('.iw-mv') || el.closest('.iw-plan-bundle-fold')) return false
    const style = window.getComputedStyle(el)
    if (style.display === 'none' || style.visibility === 'hidden') return false
    return (el.textContent || '').trim().length > 0
  })

  let h2 = 0
  let h3 = 0
  const list: TocItem[] = []
  els.forEach((el, idx) => {
    const level = el.tagName === 'H2' ? 2 : 3
    if (level === 2) {
      h2 += 1
      h3 = 0
    } else {
      if (h2 === 0) h2 = 1
      h3 += 1
    }
    const id = slugifyHeading(el, idx)
    const rawText = (el.textContent || '').replace(/#\s*$/, '').trim()
    const text = rawText.replace(/^\d+(?:\.\d+)*[\s.、]+/, '').trim() || rawText
    list.push({
      id,
      num: level === 2 ? `${h2}` : `${h2}.${h3}`,
      text,
      level,
    })
  })
  items.value = list
  if (!list.some((x) => x.id === activeId.value)) {
    activeId.value = list[0]?.id || ''
  }

  if (list.length && typeof IntersectionObserver !== 'undefined') {
    observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((e) => e.isIntersecting)
          .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)
        if (visible.length) {
          activeId.value = visible[0].target.id
        }
      },
      { rootMargin: '-72px 0px -65% 0px', threshold: 0 }
    )
    els.forEach((el) => observer?.observe(el))
  }
}

function scheduleScan(delay = 60) {
  if (scanTimer) clearTimeout(scanTimer)
  scanTimer = setTimeout(scanHeadings, delay)
}

function attachMutationObserver() {
  mutObserver?.disconnect()
  if (typeof document === 'undefined' || typeof MutationObserver === 'undefined') return
  const root = document.querySelector('.VPDoc .vp-doc')
  if (!root) return
  mutObserver = new MutationObserver(() => scheduleScan(50))
  mutObserver.observe(root, { childList: true, subtree: true })
}

function jump(id: string) {
  const target = document.getElementById(id)
  if (!target) return
  activeId.value = id
  const top = target.getBoundingClientRect().top + window.scrollY - 74
  window.scrollTo({ top, behavior: 'smooth' })
  history.replaceState(null, '', `#${encodeURIComponent(id)}`)
}

onMounted(() => {
  nextTick(() => {
    scheduleScan(60)
    attachMutationObserver()
  })
})
watch(() => route.path, () => {
  nextTick(() => {
    scheduleScan(80)
    setTimeout(attachMutationObserver, 90)
  })
})
onUnmounted(() => {
  if (scanTimer) clearTimeout(scanTimer)
  observer?.disconnect()
  mutObserver?.disconnect()
})
</script>

<template>
  <nav v-if="items.length" class="moe-toc" aria-label="本页目录">
    <div class="moe-toc-head">目录</div>
    <ul class="moe-toc-list">
      <li
        v-for="item in items"
        :key="item.id"
        class="moe-toc-item"
        :class="[`lvl-${item.level}`, { active: activeId === item.id }]"
      >
        <a :href="`#${item.id}`" @click.prevent="jump(item.id)">
          <span class="moe-toc-num">{{ item.num }}</span>
          <span class="moe-toc-text">{{ item.text }}</span>
        </a>
      </li>
    </ul>
  </nav>
</template>
