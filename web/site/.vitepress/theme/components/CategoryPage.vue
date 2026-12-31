<script setup lang="ts">
import { stripBase } from '../data'
import { computed } from 'vue'
import {
  allEntriesInCategory, categoryChildren, categoryNode,
  crossEntriesInCategory, entriesInCategory, getNode, graph, type EntryNode,
} from '../data'

const props = defineProps<{ id: string }>()

const cat = computed(() => categoryNode(props.id))

const ancestors = computed(() => {
  const out: any[] = []
  let cur = cat.value?.parent ? categoryNode(cat.value.parent) : null
  while (cur) {
    out.unshift(cur)
    cur = cur.parent ? categoryNode(cur.parent) : null
  }
  return out
})

const subcategories = computed(() =>
  categoryChildren(props.id).map((sub: any) => ({
    ...sub,
    totalCount: (sub.allEntries?.length || 0) + (sub.allCrossEntries?.length || 0),
    subCount: sub.children?.length || 0,
  }))
)

const directEntries = computed(() => entriesInCategory(props.id))
const crossEntries = computed(() => crossEntriesInCategory(props.id, false))
const recursiveEntries = computed(() => {
  if (directEntries.value.length > 0 || !subcategories.value.length) return []
  return allEntriesInCategory(props.id)
})
const recursiveCrossEntries = computed(() => {
  if (crossEntries.value.length > 0 || !subcategories.value.length) return []
  return crossEntriesInCategory(props.id, true)
})

// Auto-surface related research docs referencing entries inside this category
const relatedDocs = computed<EntryNode[]>(() => {
  const pool = [...directEntries.value, ...crossEntries.value, ...recursiveEntries.value]
  const seen = new Set<string>()
  const out: EntryNode[] = []
  for (const item of pool) {
    if (item.type === 'doc') continue
    for (const edge of (graph.backlinks?.[item.id] || []) as any[]) {
      if (seen.has(edge.from)) continue
      const src = getNode(edge.from)
      if (!src || src.type !== 'doc' || src.status !== 'verified') continue
      seen.add(edge.from)
      out.push(src)
    }
  }
  return out
    .sort((a, b) => {
      const da = a.meta?.updatedAt || ''
      const db = b.meta?.updatedAt || ''
      return (db < da ? -1 : db > da ? 1 : 0) || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0)
    })
    .slice(0, 8)
})

const TYPE_COLOR: Record<string, string> = {
  model: 'c-models',
  provider: 'c-providers',
  hardware: 'c-hardware',
  plan: 'c-plans',
  concept: 'c-concepts',
  doc: 'c-wiki',
  dataset: 'c-protocols',
  protocol: 'c-protocols',
  harness: 'c-performance',
}

function linkColor(e: EntryNode): string {
  return TYPE_COLOR[e.type] || 'c-concepts'
}
</script>

<template>
  <div v-if="cat" class="iw-cat-page">
    <nav class="iw-breadcrumb" aria-label="分类层级">
      <a :href="$u('/')" class="iw-crumb-link">首页</a>
      <span class="iw-crumb-sep">/</span>
      <a :href="$u('/categories/')" class="iw-crumb-link">分类树</a>
      <template v-for="anc in ancestors" :key="anc.id">
        <span class="iw-crumb-sep">/</span>
        <a :href="$u(`/categories/${anc.id}/`)" class="iw-crumb-link">{{ anc.label }}</a>
      </template>
      <span class="iw-crumb-sep">/</span>
      <span class="iw-crumb-current">{{ cat.label }}</span>
    </nav>

    <h1 class="iw-hero-title">{{ cat.label }}</h1>
    <p v-if="cat.desc" class="iw-calm-lead">{{ cat.desc }}</p>
    <p class="iw-cat-meta">
      <span>词条 <strong>{{ cat.allEntries?.length || 0 }}</strong></span>
      <span v-if="cat.allCrossEntries?.length">交叉关联 <strong>{{ cat.allCrossEntries.length }}</strong></span>
      <span v-if="subcategories.length">子分类 <strong>{{ subcategories.length }}</strong></span>
      <a v-if="cat.route && !stripBase(cat.route).startsWith('/categories/')" :href="cat.route" class="iw-cat-hub-jump">前往专题目录 →</a>
    </p>

    <div class="iw-calm-sections">
      <!-- Subcategories -->
      <section v-if="subcategories.length" class="iw-calm-sec">
        <div class="iw-calm-sec-head">
          <h2 id="subcategories" class="iw-calm-h2">子分类</h2>
          <span class="iw-calm-count">{{ subcategories.length }}</span>
        </div>
        <div class="iw-calm-list">
          <a
            v-for="sub in subcategories"
            :key="sub.id"
            :href="$u(`/categories/${sub.id}/`)"
            class="iw-calm-row"
          >
            <div class="iw-calm-row-body">
              <span class="iw-calm-row-title c-concepts">
                <span>{{ sub.label }}</span>
                <span class="iw-calm-count">{{ sub.totalCount }}</span>
              </span>
              <small v-if="sub.desc" class="iw-calm-row-meta">{{ sub.desc }}</small>
            </div>
            <span class="iw-calm-arrow" aria-hidden="true">›</span>
          </a>
        </div>
      </section>

      <!-- Direct Primary Entries -->
      <section v-if="directEntries.length" class="iw-calm-sec">
        <div class="iw-calm-sec-head">
          <h2 id="direct-entries" class="iw-calm-h2">收录词条</h2>
          <span class="iw-calm-count">{{ directEntries.length }}</span>
        </div>
        <div class="iw-calm-list">
          <a
            v-for="item in directEntries"
            :key="item.id"
            :href="item.slug"
            :data-iw-entry="item.id"
            class="iw-calm-row"
          >
            <div class="iw-calm-row-body">
              <span class="iw-calm-row-title" :class="linkColor(item)">
                <span>{{ item.title }}</span>
                <span v-if="item.titleZh" class="iw-title-zh-sub">{{ item.titleZh }}</span>
                <i v-if="item.hasPlan && (item.type === 'model' || item.type === 'hardware')" class="iw-dot ok"></i>
              </span>
              <small class="iw-calm-row-meta iw-calm-row-summary">{{ item.summary }}</small>
            </div>
            <span class="iw-calm-arrow" aria-hidden="true">›</span>
          </a>
        </div>
      </section>

      <!-- Cross-Classified Entries -->
      <section v-if="crossEntries.length" class="iw-calm-sec">
        <div class="iw-calm-sec-head">
          <h2 id="cross-entries" class="iw-calm-h2">交叉关联词条</h2>
          <span class="iw-calm-count">{{ crossEntries.length }}</span>
        </div>
        <div class="iw-calm-list">
          <a
            v-for="item in crossEntries"
            :key="item.id"
            :href="item.slug"
            :data-iw-entry="item.id"
            class="iw-calm-row"
          >
            <div class="iw-calm-row-body">
              <span class="iw-calm-row-title" :class="linkColor(item)">
                <span>{{ item.title }}</span>
                <span v-if="item.titleZh" class="iw-title-zh-sub">{{ item.titleZh }}</span>
                <span class="iw-cat-badge-mini">{{ item.badge }}</span>
              </span>
              <small class="iw-calm-row-meta iw-calm-row-summary">{{ item.summary }}</small>
            </div>
            <span class="iw-calm-arrow" aria-hidden="true">›</span>
          </a>
        </div>
      </section>

      <!-- Aggregated Entries for Parent Container Categories -->
      <section v-if="recursiveEntries.length" class="iw-calm-sec">
        <div class="iw-calm-sec-head">
          <h2 id="all-entries" class="iw-calm-h2">下属全部词条</h2>
          <span class="iw-calm-count">{{ recursiveEntries.length }}</span>
        </div>
        <div class="iw-calm-concept-grid">
          <a
            v-for="item in recursiveEntries"
            :key="item.id"
            :href="item.slug"
            :data-iw-entry="item.id"
            class="iw-calm-concept-item"
          >
            <strong :class="linkColor(item)">{{ item.title }}<span v-if="item.titleZh" class="iw-title-zh-sub"> {{ item.titleZh }}</span></strong>
            <small>{{ item.summary }}</small>
          </a>
        </div>
      </section>

      <section v-if="recursiveCrossEntries.length" class="iw-calm-sec">
        <div class="iw-calm-sec-head">
          <h2 id="all-cross-entries" class="iw-calm-h2">下属交叉关联</h2>
          <span class="iw-calm-count">{{ recursiveCrossEntries.length }}</span>
        </div>
        <div class="iw-calm-concept-grid">
          <a
            v-for="item in recursiveCrossEntries"
            :key="item.id"
            :href="item.slug"
            :data-iw-entry="item.id"
            class="iw-calm-concept-item"
          >
            <strong :class="linkColor(item)">{{ item.title }}<span v-if="item.titleZh" class="iw-title-zh-sub"> {{ item.titleZh }}</span></strong>
            <small>{{ item.summary }}</small>
          </a>
        </div>
      </section>

      <!-- Related Guides (automatically surfaced from Knowledge Graph backlinks) -->
      <section v-if="relatedDocs.length" class="iw-calm-sec">
        <div class="iw-calm-sec-head">
          <h2 id="related-docs" class="iw-calm-h2">相关专题指南</h2>
          <span class="iw-calm-count">{{ relatedDocs.length }}</span>
          <a :href="$u('/wiki/')" class="iw-calm-more">全部指南 ›</a>
        </div>
        <div class="iw-calm-doc-list">
          <a
            v-for="doc in relatedDocs"
            :key="doc.id"
            :href="doc.slug"
            :data-iw-entry="doc.id"
            class="iw-calm-doc-row"
          >
            <div class="iw-calm-doc-main">
              <strong class="c-wiki">{{ doc.title }}</strong>
              <small>{{ doc.summary }}</small>
            </div>
            <div v-if="doc.data?.author || doc.meta?.updatedAt" class="iw-calm-doc-meta">
              <span v-if="doc.data?.author" class="iw-calm-doc-author">{{ doc.data.author }}</span>
              <span v-if="doc.meta?.updatedAt" class="iw-calm-doc-date iw-mono">{{ doc.meta.updatedAt }}</span>
            </div>
            <span class="iw-calm-arrow" aria-hidden="true">›</span>
          </a>
        </div>
      </section>
    </div>
  </div>
</template>
