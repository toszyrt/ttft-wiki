<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { categoryChildren, entriesByType, getNode, graph, type EntryNode } from '../data'

const SECTION_CAP = 10
const activeSection = ref<string>('all')
const viewMode = ref<'section' | 'recent'>('section')
const query = ref('')
const showArchived = ref(false)
const expandedSec = reactive<Record<string, boolean>>({})

const allDocsIncludingArchived = entriesByType('doc', true)
const activeDocsCount = computed(() => allDocsIncludingArchived.filter((d) => d.status === 'verified').length)
const archivedCount = computed(() => allDocsIncludingArchived.filter((d) => d.status === 'archived').length)
const concepts = entriesByType('concept')

// Precompute searchable text per doc including outlinked concept/model/hardware titles & aliases
const docSearchIndex = new Map<string, string>()
for (const doc of allDocsIncludingArchived) {
  const tokens: string[] = [doc.title, doc.summary, doc.data?.sectionLabel || '', doc.data?.author || '']
  for (const e of (graph.outlinks?.[doc.id] || []) as any[]) {
    const tgt = getNode(e.to)
    if (tgt) {
      tokens.push(tgt.title)
      if (tgt.aliases?.length) tokens.push(tgt.aliases.join(' '))
    }
  }
  docSearchIndex.set(doc.id, tokens.join(' ').toLowerCase())
}

function docSort(a: EntryNode, b: EntryNode) {
  const pa = a.data?.pinned ? 1 : 0
  const pb = b.data?.pinned ? 1 : 0
  if (pa !== pb) return pb - pa
  const da = a.meta?.updatedAt || ''
  const db = b.meta?.updatedAt || ''
  return (db < da ? -1 : db > da ? 1 : 0) || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0)
}

const filteredDocs = computed(() => {
  const q = query.value.trim().toLowerCase()
  return allDocsIncludingArchived
    .filter((d) => (showArchived.value ? true : d.status === 'verified'))
    .filter((d) => (activeSection.value === 'all' ? true : d.data?.section === activeSection.value))
    .filter((d) => (!q ? true : (docSearchIndex.get(d.id) || '').includes(q)))
    .sort(docSort)
})

const sectionsMeta = computed(() =>
  categoryChildren('doc').map((sec: any) => {
    const docs = filteredDocs.value.filter((d) => d.data?.section === sec.key)
    const total = allDocsIncludingArchived.filter(
      (d) => d.data?.section === sec.key && (showArchived.value ? true : d.status === 'verified')
    ).length
    return { ...sec, docs, total }
  })
)

const visibleSections = computed(() => sectionsMeta.value.filter((s: any) => s.docs.length > 0))

function shownDocs(secKey: string, docs: EntryNode[]) {
  if (query.value.trim() || expandedSec[secKey] || docs.length <= SECTION_CAP) return docs
  return docs.slice(0, SECTION_CAP)
}
</script>

<template>
  <p class="iw-calm-lead">
    共 <strong>{{ activeDocsCount }}</strong> 篇研究笔记与评测复盘，正文术语自动关联全站 <a :href="$u('/concepts/')" class="iw-concept">{{ concepts.length }} 条概念词条</a>。
  </p>

  <!-- Scalable Toolbar: Search (including linked concepts) + View Mode + Archived Toggle -->
  <div class="iw-plans-toolbar">
    <div class="iw-seg">
      <button type="button" :class="{ active: viewMode === 'section' }" @click="viewMode = 'section'">按分类</button>
      <button type="button" :class="{ active: viewMode === 'recent' }" @click="viewMode = 'recent'">按时间</button>
    </div>

    <input
      v-model="query"
      type="search"
      class="iw-plans-search iw-doc-search"
      placeholder="搜索标题 / 摘要 / 作者 / 术语（如 SGLang、B300）..."
      aria-label="筛选文档"
    />

    <label v-if="archivedCount > 0" class="iw-check-inline iw-doc-archive-toggle">
      <input v-model="showArchived" type="checkbox" />
      <span>显示已归档 ({{ archivedCount }})</span>
    </label>

    <a :href="$u('/concepts/')" class="iw-calm-filter-link">概念词条 ({{ concepts.length }}) →</a>
  </div>

  <!-- Category Filter Strip -->
  <div class="iw-calm-filter">
    <button type="button" :class="{ active: activeSection === 'all' }" @click="activeSection = 'all'">
      全部 <span>{{ activeDocsCount + (showArchived ? archivedCount : 0) }}</span>
    </button>
    <button
      v-for="sec in sectionsMeta"
      :key="sec.id"
      type="button"
      :class="{ active: activeSection === sec.key }"
      @click="activeSection = sec.key"
    >
      {{ sec.label }} <span>{{ sec.total }}</span>
    </button>
  </div>

  <div v-if="!activeDocsCount && !archivedCount" class="iw-muted-note" style="line-height:1.75;">
    <strong>专题指南开放社区投稿中</strong>：目前暂未收录专题长文。欢迎在 <code>data/docs/{kernel,engine,router,runtime,benchmark}/</code> 下提交源码解析、算子调优笔记或公开评测复盘（详见仓库 <code>CONTRIBUTING.md</code> 与 <code>data/docs/README.md</code>），也可先逛逛已收录的 <a :href="$u('/concepts/')" class="iw-concept">{{ concepts.length }} 条推理核心词条</a>。
  </div>
  <p v-else-if="!filteredDocs.length" class="iw-muted-note">没有匹配当前筛选条件的文档。</p>

  <!-- VIEW 1: Grouped by Section (with per-section cap for 100+ docs + Right TOC H2s) -->
  <div v-else-if="viewMode === 'section'" class="iw-calm-sections">
    <section v-for="sec in visibleSections" :key="sec.id" class="iw-calm-sec">
      <div class="iw-calm-sec-head">
        <h2 :id="sec.key" class="iw-calm-h2">{{ sec.label }}</h2>
        <span class="iw-calm-count">{{ sec.docs.length }}</span>
      </div>

      <div class="iw-calm-doc-list">
        <a
          v-for="doc in shownDocs(sec.key, sec.docs)"
          :key="doc.id"
          :href="doc.slug"
          :data-iw-entry="doc.id"
          class="iw-calm-doc-row"
          :class="{ 'is-archived': doc.status === 'archived' }"
        >
          <div class="iw-calm-doc-main">
            <div class="iw-calm-doc-title-line">
              <strong class="c-wiki">{{ doc.title }}</strong>
              <span v-if="doc.data?.pinned" class="iw-doc-pin">置顶</span>
              <span v-if="doc.status === 'archived'" class="iw-doc-arch">已归档</span>
            </div>
            <small>{{ doc.summary }}</small>
          </div>
          <div v-if="doc.data?.author || doc.meta?.updatedAt" class="iw-calm-doc-meta">
            <span v-if="doc.data?.author" class="iw-calm-doc-author">{{ doc.data.author }}</span>
            <span v-if="doc.meta?.updatedAt" class="iw-calm-doc-date iw-mono">{{ doc.meta.updatedAt }}</span>
          </div>
          <span class="iw-calm-arrow" aria-hidden="true">›</span>
        </a>
      </div>

      <button
        v-if="!query.trim() && sec.docs.length > SECTION_CAP"
        type="button"
        class="iw-expand-block"
        @click="expandedSec[sec.key] = !expandedSec[sec.key]"
      >
        {{ expandedSec[sec.key] ? '收起列表 ▴' : `展开其余 ${sec.docs.length - SECTION_CAP} 篇文档 ▾` }}
      </button>
    </section>
  </div>

  <!-- VIEW 2: Chronological Flat Feed (Pinned + Newest First) -->
  <div v-else class="iw-calm-doc-list">
    <a
      v-for="doc in filteredDocs"
      :key="doc.id"
      :href="doc.slug"
      :data-iw-entry="doc.id"
      class="iw-calm-doc-row"
      :class="{ 'is-archived': doc.status === 'archived' }"
    >
      <div class="iw-calm-doc-main">
        <div class="iw-calm-doc-title-line">
          <strong class="c-wiki">{{ doc.title }}</strong>
          <span class="iw-doc-sec-tag">{{ doc.data?.sectionLabel }}</span>
          <span v-if="doc.data?.pinned" class="iw-doc-pin">置顶</span>
          <span v-if="doc.status === 'archived'" class="iw-doc-arch">已归档</span>
        </div>
        <small>{{ doc.summary }}</small>
      </div>
      <div v-if="doc.data?.author || doc.meta?.updatedAt" class="iw-calm-doc-meta">
        <span v-if="doc.data?.author" class="iw-calm-doc-author">{{ doc.data.author }}</span>
        <span v-if="doc.meta?.updatedAt" class="iw-calm-doc-date iw-mono">{{ doc.meta.updatedAt }}</span>
      </div>
      <span class="iw-calm-arrow" aria-hidden="true">›</span>
    </a>
  </div>
</template>
