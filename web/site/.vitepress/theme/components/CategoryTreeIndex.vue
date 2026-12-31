<script setup lang="ts">
import { computed } from 'vue'
import { categoryChildren, categoryNode, graph } from '../data'

const rootIds = computed<string[]>(() => graph.taxonomy?.roots || [])

const tree = computed(() =>
  rootIds.value.map((rid) => {
    const r = categoryNode(rid)
    const l2 = categoryChildren(rid).map((c2: any) => ({
      ...c2,
      childrenNodes: categoryChildren(c2.id),
    }))
    return { ...r, childrenNodes: l2 }
  })
)

const totalCategories = computed(() => Object.keys(graph.taxonomy?.nodes || {}).length)
</script>

<template>
  <p class="iw-page-lead">
    全站采用<strong>多级分类树 + 交叉分类（DAG）</strong>组织知识图谱，共 <strong>{{ totalCategories }}</strong> 个分类节点；支持无限级子分类嵌套与跨分支交叉归类，每个分类本身都是独立可检索的百科枢纽页。
  </p>

  <div class="iw-cat-tree-grid">
    <section v-for="root in tree" :key="root.id" class="iw-cat-tree-card">
      <header class="iw-cat-tree-head">
        <a :href="$u(`/categories/${root.id}/`)" class="iw-wiki-box-title c-concepts">{{ root.label }}</a>
        <span class="iw-wiki-box-tag">{{ (root.allEntries?.length || 0) }} 主 / {{ (root.allCrossEntries?.length || 0) }} 交叉</span>
      </header>

      <div v-if="root.childrenNodes.length" class="iw-cat-tree-l2-list">
        <div v-for="c2 in root.childrenNodes" :key="c2.id" class="iw-cat-tree-l2">
          <div class="iw-cat-tree-l2-row">
            <a :href="$u(`/categories/${c2.id}/`)" class="iw-cat-tree-l2-link">{{ c2.label }}</a>
            <small class="iw-mono">{{ (c2.allEntries?.length || 0) + (c2.allCrossEntries?.length || 0) }}</small>
          </div>
          <div v-if="c2.childrenNodes.length" class="iw-cat-tree-l3-list">
            <a
              v-for="c3 in c2.childrenNodes"
              :key="c3.id"
              :href="$u(`/categories/${c3.id}/`)"
              class="iw-cat-tree-l3-link"
            >
              <span>{{ c3.label }}</span>
              <em class="iw-mono">{{ (c3.allEntries?.length || 0) + (c3.allCrossEntries?.length || 0) }}</em>
            </a>
          </div>
        </div>
      </div>
      <p v-else class="iw-cat-tree-empty">
        <a :href="$u(`/categories/${root.id}/`)">直接查看本分类全部 {{ root.allEntries?.length || 0 }} 个词条 →</a>
      </p>
    </section>
  </div>
</template>
