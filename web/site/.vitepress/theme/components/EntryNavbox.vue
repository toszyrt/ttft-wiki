<script setup lang="ts">
import { siteHref } from '../data'
import { computed } from 'vue'
import { categoryNode, entriesInCategory, entriesByType, getNode, type EntryNode } from '../data'

const props = defineProps<{ id: string }>()
const node = computed(() => getNode(props.id))

interface PeerStrip {
  label: string
  allHref: string
  allLabel: string
  items: EntryNode[]
}

const strip = computed<PeerStrip | null>(() => {
  const n = node.value
  if (!n) return null

  // For concepts (90 entries), show only calm sibling concepts in the SAME subcategory
  if (n.type === 'concept') {
    const catId = n.category?.join('/')
    const cat = catId ? categoryNode(catId) : null
    const siblings = catId ? entriesInCategory(catId).filter((x) => x.status === 'verified') : []
    if (siblings.length <= 1) return null
    return {
      label: `同分类词条 · ${cat?.label || n.badge || '推理概念'}`,
      allHref: cat?.route || siteHref('/concepts/'),
      allLabel: '全部词条 →',
      items: siblings,
    }
  }

  // For hardware / model / plan / doc, show a quiet, compact horizontal peer switcher
  if (n.type === 'hardware') {
    const all = entriesByType('hardware')
    if (all.length <= 1) return null
    return {
      label: '同系列物理机型',
      allHref: siteHref('/hardware/'),
      allLabel: `全部 ${all.length} 款 →`,
      items: all,
    }
  }

  if (n.type === 'model' || n.type === 'provider') {
    const all = entriesByType('model')
    if (all.length <= 1) return null
    return {
      label: '开源模型速览',
      allHref: siteHref('/models/'),
      allLabel: `全部 ${all.length} 款 →`,
      items: all,
    }
  }

  if (n.type === 'plan') {
    const all = entriesByType('plan')
    if (all.length <= 1) return null
    return {
      label: '其他最佳实践',
      allHref: siteHref('/plans/'),
      allLabel: `全部 ${all.length} 套 →`,
      items: all,
    }
  }

  if (n.type === 'doc') {
    const sec = n.data?.section
    const sameSec = entriesByType('doc').filter((d) => !sec || d.data?.section === sec)
    const items = sameSec.length > 1 ? sameSec : entriesByType('doc')
    if (items.length <= 1) return null
    return {
      label: sameSec.length > 1 && n.data?.sectionLabel ? `同类专题 · ${n.data.sectionLabel}` : '专题指南',
      allHref: siteHref('/wiki/'),
      allLabel: '全部指南 →',
      items: items.slice(0, 8),
    }
  }

  return null
})
</script>

<template>
  <nav v-if="node && strip" class="iw-peer-strip" aria-label="同系列词条浏览">
    <div class="iw-peer-head">
      <span class="iw-peer-label">{{ strip.label }}</span>
      <a :href="strip.allHref" class="iw-peer-all">{{ strip.allLabel }}</a>
    </div>
    <div class="iw-peer-pills">
      <template v-for="item in strip.items" :key="item.id">
        <span v-if="item.id === node.id" class="iw-peer-pill is-current" aria-current="page">
          {{ item.shortTitle || item.title }}
        </span>
        <a
          v-else
          :href="item.slug"
          :data-iw-entry="item.id"
          class="iw-peer-pill"
        >
          {{ item.shortTitle || item.title }}
        </a>
      </template>
    </div>
  </nav>
</template>
