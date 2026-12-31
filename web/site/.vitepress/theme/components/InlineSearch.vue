<script setup lang="ts">
import { siteHref } from '../data'
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vitepress'
import { graph, nodes, type EntryNode } from '../data'

interface SearchHit {
  key: string
  title: string
  titleZh?: string
  slug: string
  badge: string
  snippet: string
  domain: string
  score: number
  isFullText?: boolean
}

const router = useRouter()
const query = ref('')
const open = ref(false)
const activeIdx = ref(0)
const inputRef = ref<HTMLInputElement | null>(null)
const wrapRef = ref<HTMLElement | null>(null)

// Lazily fetched plain-text full-body index (zero initial JS bundle cost)
const bodyIndex = ref<Record<string, string>>({})
let bodyFetched = false

async function ensureBodyIndex() {
  if (bodyFetched || typeof window === 'undefined') return
  bodyFetched = true
  try {
    const res = await fetch(graph.searchIndexUrl || siteHref('/search-index.json'))
    if (res.ok) bodyIndex.value = await res.json()
  } catch {}
}

function extractContextSnippet(body: string, term: string): string {
  const idx = body.toLowerCase().indexOf(term)
  if (idx < 0) return body.slice(0, 110)
  const start = Math.max(0, idx - 34)
  const end = Math.min(body.length, idx + term.length + 74)
  return (start > 0 ? '…' : '') + body.slice(start, end).trim() + (end < body.length ? '…' : '')
}

const TYPE_BADGE: Record<string, string> = {
  model: '开源模型',
  provider: '模型团队',
  hardware: 'GPU 机型',
  plan: '最佳实践',
  concept: '概念词条',
  doc: '专题指南',
  dataset: '数据集',
  protocol: '测试方法',
  harness: '压测框架',
  category: '分类',
}

// Prebuild fast in-memory search records across ALL entries + ALL category hubs
const searchRecords = computed(() => {
  const recs: Array<{
    key: string
    title: string
    titleLow: string
    titleZh: string
    titleZhLow: string
    aliases: string[]
    aliasesLow: string[]
    summary: string
    summaryLow: string
    slug: string
    badge: string
    domain: string
  }> = []

  for (const n of Object.values(nodes) as EntryNode[]) {
    if (n.status === 'draft') continue
    const tzh = n.titleZh || ''
    recs.push({
      key: n.id,
      title: n.title,
      titleLow: n.title.toLowerCase(),
      titleZh: tzh,
      titleZhLow: tzh.toLowerCase(),
      aliases: n.aliases || [],
      aliasesLow: (n.aliases || []).map((a) => a.toLowerCase()),
      summary: n.summary || '',
      summaryLow: (n.summary || '').toLowerCase(),
      slug: n.slug,
      badge: TYPE_BADGE[n.type] || n.badge || '词条',
      domain: n.type,
    })
  }

  for (const [cid, c] of Object.entries(graph.taxonomy?.nodes || {}) as Array<[string, any]>) {
    recs.push({
      key: `cat:${cid}`,
      title: `分类：${c.label}`,
      titleLow: `${c.label} 分类`.toLowerCase(),
      titleZh: '',
      titleZhLow: '',
      aliases: [c.label],
      aliasesLow: [String(c.label || '').toLowerCase()],
      summary: c.desc || `${c.allEntries?.length || 0} 个收录词条`,
      summaryLow: String(c.desc || '').toLowerCase(),
      slug: siteHref(`/categories/${cid}/`),
      badge: '分类',
      domain: 'category',
    })
  }
  return recs
})

const hits = computed<SearchHit[]>(() => {
  const q = query.value.trim().toLowerCase()
  if (!q) return []
  const terms = q.split(/\s+/).filter(Boolean)
  const out: SearchHit[] = []

  const bodies = bodyIndex.value

  for (const r of searchRecords.value) {
    let score = 0
    let matchedAlias = ''
    let fullTextSnippet = ''

    if (r.titleLow === q) score += 120
    else if (r.titleLow.startsWith(q)) score += 90
    else if (r.titleLow.includes(q)) score += 65

    if (r.titleZhLow) {
      if (r.titleZhLow === q) score = Math.max(score, 118)
      else if (r.titleZhLow.startsWith(q)) score = Math.max(score, 88)
      else if (r.titleZhLow.includes(q)) score = Math.max(score, 63)
    }

    for (let i = 0; i < r.aliasesLow.length; i++) {
      const al = r.aliasesLow[i]
      if (al === q) {
        score = Math.max(score, 115)
        matchedAlias = r.aliases[i]
      } else if (al.startsWith(q)) {
        score = Math.max(score, 85)
        matchedAlias = matchedAlias || r.aliases[i]
      } else if (al.includes(q)) {
        score = Math.max(score, 60)
        matchedAlias = matchedAlias || r.aliases[i]
      }
    }

    if (score === 0 && terms.every((t) => r.titleLow.includes(t) || r.titleZhLow.includes(t) || r.aliasesLow.some((a) => a.includes(t)) || r.summaryLow.includes(t))) {
      score = 35
    }

    if (score === 0 && bodies[r.key]) {
      const bodyRaw = bodies[r.key]
      const bodyLow = bodyRaw.toLowerCase()
      if (terms.every((t) => bodyLow.includes(t) || r.titleLow.includes(t))) {
        score = bodyLow.includes(q) ? 24 : 18
        fullTextSnippet = extractContextSnippet(bodyRaw, bodyLow.includes(q) ? q : terms[0])
      }
    }

    if (score > 0) {
      // Slightly prioritize entries over generic category hubs on ties
      if (r.domain !== 'category') score += 4
      out.push({
        key: r.key,
        title: r.title,
        titleZh: r.titleZh || undefined,
        slug: r.slug,
        badge: r.badge,
        snippet: fullTextSnippet
          ? `正文：${fullTextSnippet}`
          : (matchedAlias && matchedAlias.toLowerCase() !== r.titleLow && matchedAlias.toLowerCase() !== r.titleZhLow ? `别名：${matchedAlias} — ${r.summary}` : r.summary),
        domain: r.domain,
        score,
        isFullText: Boolean(fullTextSnippet),
      })
    }
  }

  out.sort((a, b) => b.score - a.score || (a.key < b.key ? -1 : 1))
  return out.slice(0, 10)
})

function selectHit(hit: SearchHit) {
  open.value = false
  query.value = ''
  inputRef.value?.blur()
  router.go(hit.slug)
}

function onInput() {
  ensureBodyIndex()
  open.value = true
  activeIdx.value = 0
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape') {
    open.value = false
    inputRef.value?.blur()
  } else if (e.key === 'ArrowDown') {
    if (!hits.value.length) return
    e.preventDefault()
    activeIdx.value = (activeIdx.value + 1) % hits.value.length
  } else if (e.key === 'ArrowUp') {
    if (!hits.value.length) return
    e.preventDefault()
    activeIdx.value = (activeIdx.value - 1 + hits.value.length) % hits.value.length
  } else if (e.key === 'Enter' && hits.value[activeIdx.value]) {
    e.preventDefault()
    selectHit(hits.value[activeIdx.value])
  }
}

function onGlobalKey(e: KeyboardEvent) {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault()
    inputRef.value?.focus()
    inputRef.value?.select()
    if (query.value.trim()) open.value = true
  }
}

function onDocPointerDown(e: MouseEvent) {
  if (wrapRef.value && !wrapRef.value.contains(e.target as Node)) {
    open.value = false
  }
}

onMounted(() => {
  window.addEventListener('keydown', onGlobalKey)
  document.addEventListener('mousedown', onDocPointerDown)
})
onUnmounted(() => {
  window.removeEventListener('keydown', onGlobalKey)
  document.removeEventListener('mousedown', onDocPointerDown)
})
</script>

<template>
  <div ref="wrapRef" class="iw-inline-search">
    <div class="iw-is-box" :class="{ focused: open }">
      <svg class="iw-is-icon" viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <circle cx="11" cy="11" r="8" />
        <path d="m21 21-4.3-4.3" />
      </svg>
      <input
        ref="inputRef"
        v-model="query"
        type="search"
        class="iw-is-input"
        placeholder="直接搜索词条、模型、机型或指南..."
        aria-label="直接搜索全站词条"
        autocomplete="off"
        @focus="open = true; ensureBodyIndex()"
        @input="onInput"
        @keydown="onKeydown"
      />
      <button v-if="query" type="button" class="iw-is-clear" aria-label="清除" @click="query = ''; inputRef?.focus()">×</button>
      <kbd v-else class="iw-is-kbd">⌘K</kbd>
    </div>

    <div v-if="open && query.trim()" class="iw-is-dropdown" role="listbox">
      <template v-if="hits.length">
        <a
          v-for="(hit, idx) in hits"
          :key="hit.key"
          :href="hit.slug"
          class="iw-is-item"
          :class="{ active: idx === activeIdx }"
          @mouseenter="activeIdx = idx"
          @click.prevent="selectHit(hit)"
        >
          <div class="iw-is-item-top">
            <span class="iw-is-badge" :data-domain="hit.domain">{{ hit.badge }}</span>
            <strong class="iw-is-title">{{ hit.title }}</strong>
            <span v-if="hit.titleZh" class="iw-is-title-zh">{{ hit.titleZh }}</span>
          </div>
          <small class="iw-is-snippet">{{ hit.snippet }}</small>
        </a>
      </template>
      <div v-else class="iw-is-empty">
        未找到匹配「{{ query }}」的词条，试试搜索 <code>数据集</code>、<code>B300</code> 或 <code>PD 分离</code>
      </div>
    </div>
  </div>
</template>
