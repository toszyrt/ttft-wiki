<script setup lang="ts">
import { computed } from 'vue'
import { getNode, graph, iconUrl, type EntryNode } from '../data'

interface RelItem {
  target: EntryNode
  note: string
}

interface RelGroup {
  key: 'synergy' | 'requires' | 'enables' | 'alternative'
  label: string
  hint: string
  items: RelItem[]
}

const props = defineProps<{ id: string }>()

const groups = computed<RelGroup[]>(() => {
  const outEdges: any[] = graph.outlinks?.[props.id] || []
  const inEdges: any[] = graph.backlinks?.[props.id] || []

  function collect(
    edges: Array<{ peer: string; note: string }>
  ): RelItem[] {
    const map = new Map<string, RelItem>()
    for (const e of edges) {
      if (e.peer === props.id) continue
      const target = getNode(e.peer)
      if (!target || target.status !== 'verified') continue
      const prev = map.get(e.peer)
      if (!prev || (!prev.note && e.note)) {
        map.set(e.peer, { target, note: e.note })
      }
    }
    return [...map.values()]
  }

  // Symmetric relations merge outlinks + backlinks so authoring on one side links both pages
  const synergies = collect([
    ...outEdges.filter((e) => e.kind === 'synergizes_with').map((e) => ({ peer: e.to, note: e.role || '' })),
    ...inEdges.filter((e) => e.kind === 'synergizes_with').map((e) => ({ peer: e.from, note: e.role || '' })),
  ])

  const requires = collect(
    outEdges.filter((e) => e.kind === 'requires').map((e) => ({ peer: e.to, note: e.role || '' }))
  )

  const enables = collect(
    inEdges.filter((e) => e.kind === 'requires').map((e) => ({ peer: e.from, note: e.role || '' }))
  )

  const alternatives = collect([
    ...outEdges.filter((e) => e.kind === 'alternative_to').map((e) => ({ peer: e.to, note: e.role || '' })),
    ...inEdges.filter((e) => e.kind === 'alternative_to').map((e) => ({ peer: e.from, note: e.role || '' })),
  ])

  const raw: RelGroup[] = [
    { key: 'synergy', label: '协同组合', hint: '搭配可放大收益', items: synergies },
    { key: 'requires', label: '前置依赖', hint: '硬件或机制支撑', items: requires },
    { key: 'enables', label: '赋能支撑', hint: '依赖本词条的特性', items: enables },
    { key: 'alternative', label: '路线对照', hint: '同类权衡与替代', items: alternatives },
  ]
  return raw.filter((g) => g.items.length > 0)
})
</script>

<template>
  <section v-if="groups.length" class="iw-relations">
    <div class="iw-rel-sec-top">
      <h2>协同与技术图谱</h2>
      <a :href="$u(`/graph/?focus=${encodeURIComponent(id)}`)" class="iw-rel-graph-jump">在交互图谱中探索 ↗</a>
    </div>
    <div class="iw-rel-groups">
      <div v-for="g in groups" :key="g.key" class="iw-rel-group" :data-rel="g.key">
        <div class="iw-rel-head">
          <i class="iw-rel-dot" aria-hidden="true"></i>
          <strong class="iw-rel-title">{{ g.label }}</strong>
          <small class="iw-rel-hint">{{ g.hint }}</small>
          <span class="iw-rel-count">{{ g.items.length }}</span>
        </div>
        <div class="iw-rel-grid">
          <a
            v-for="item in g.items"
            :key="item.target.id"
            :href="item.target.slug"
            :data-iw-entry="item.target.id"
            class="iw-rel-card"
          >
            <span class="iw-rel-art">
              <img :src="iconUrl(item.target.icon)" width="22" height="22" alt="" aria-hidden="true" />
            </span>
            <span class="iw-rel-body">
              <span class="iw-rel-name-row">
                <strong class="iw-rel-name" :class="item.target.colorToken">{{ item.target.shortTitle || item.target.title }}</strong>
                <span v-if="item.target.badge" class="iw-rel-badge">{{ item.target.badge }}</span>
              </span>
              <small class="iw-rel-note">{{ item.note || item.target.summary }}</small>
            </span>
          </a>
        </div>
      </div>
    </div>
  </section>
</template>
