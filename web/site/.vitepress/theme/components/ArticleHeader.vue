<script setup lang="ts">
import { computed } from 'vue'
import { editSourceUrl, getNode } from '../data'
import RichText from './RichText.vue'

const props = defineProps<{ id: string }>()
const doc = computed(() => getNode(props.id))
const editUrl = computed(() => editSourceUrl(doc.value))
const replacement = computed(() => {
  const refId = doc.value?.data?.supersededBy
  if (!refId) return null
  return getNode(refId) || (refId.startsWith('/') ? { slug: refId, title: refId } : null)
})
</script>

<template>
  <header v-if="doc" class="iw-article-head">
    <div class="iw-article-meta">
      <a v-if="doc.data.sectionLabel" :href="$u(`/wiki/#${doc.data.section}`)" class="iw-article-sec">
        {{ doc.data.sectionLabel }}
      </a>
      <span v-if="doc.data?.author" class="iw-article-author">作者 {{ doc.data.author }}</span>
      <span v-if="doc.meta?.updatedAt">更新于 {{ doc.meta.updatedAt }}</span>
      <span v-if="doc.meta?.readingMinutes">约 {{ doc.meta.readingMinutes }} 分钟阅读</span>
      <a :href="$u('/wiki/')" class="iw-article-back">← 专题指南</a>
      <a v-if="editUrl" :href="editUrl" target="_blank" rel="noopener noreferrer" class="iw-edit-gh-btn">编辑源码 ↗</a>
    </div>
    <div v-if="doc.status === 'archived'" class="iw-archived-banner">
      <strong>已归档文档</strong>：本文档为历史研究或旧版本排查记录，默认不出现在专题指南主列表。
      <template v-if="replacement">
        已由新文档替代：<a :href="replacement.slug" class="iw-concept">{{ replacement.title }} →</a>
      </template>
    </div>
    <h1>{{ doc.title }}</h1>
    <p class="iw-article-lead">
      <RichText :segments="doc.summarySegments" :fallback="doc.summary" />
    </p>
  </header>
</template>
