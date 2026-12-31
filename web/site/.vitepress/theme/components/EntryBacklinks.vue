<script setup lang="ts">
import { computed, reactive } from 'vue'
import { graph, getNode, type EntryNode } from '../data'
import EntryLink from './EntryLink.vue'

const DEFAULT_CAP = 8
const props = defineProps<{ id: string }>()
const selfNode = computed(() => getNode(props.id))
const expanded = reactive<Record<string, boolean>>({})

const TYPE_META: Array<{ type: EntryNode['type']; label: string }> = [
  { type: 'plan', label: '关联最佳实践' },
  { type: 'doc', label: '关联文档沉淀' },
  { type: 'hardware', label: '关联物理机型' },
  { type: 'model', label: '关联模型' },
  { type: 'concept', label: '相关推理词条' },
  { type: 'provider', label: '关联厂商' },
]

const groups = computed(() => {
  const self = selfNode.value
  if (!self) return []
  const edges: any[] = graph.backlinks?.[props.id] || []
  const seen = new Set<string>()
  const byType = new Map<string, EntryNode[]>()

  const hidePlans = ['model', 'hardware', 'provider', 'dataset', 'protocol', 'harness'].includes(self.type)
  const semanticKinds = new Set(['synergizes_with', 'requires', 'alternative_to'])

  for (const e of edges) {
    if (semanticKinds.has(e.kind)) continue
    if (seen.has(e.from)) continue
    const src = getNode(e.from)
    if (!src || src.status !== 'verified') continue
    if (hidePlans && src.type === 'plan') continue
    if (self.type === 'provider' && src.type === 'model' && e.kind === 'produced_by') continue
    seen.add(e.from)
    if (!byType.has(src.type)) byType.set(src.type, [])
    byType.get(src.type)!.push(src)
  }

  return TYPE_META
    .map((m) => ({ ...m, items: byType.get(m.type) || [] }))
    .filter((g) => g.items.length > 0)
})

function visibleItems(type: string, items: EntryNode[]) {
  if (expanded[type] || items.length <= DEFAULT_CAP) return items
  return items.slice(0, DEFAULT_CAP)
}
</script>

<template>
  <section v-if="groups.length" class="iw-backlinks">
    <h2>引用本词条的页面</h2>
    <div class="iw-backlinks-groups">
      <div v-for="g in groups" :key="g.type" class="iw-backlinks-group">
        <strong class="iw-backlinks-label">{{ g.label }} ({{ g.items.length }})</strong>
        <div class="iw-backlinks-flow">
          <EntryLink v-for="item in visibleItems(g.type, g.items)" :key="item.id" :id="item.id">
            {{ item.shortTitle || item.title }}
          </EntryLink>
          <button
            v-if="g.items.length > DEFAULT_CAP"
            type="button"
            class="iw-expand-inline"
            @click="expanded[g.type] = !expanded[g.type]"
          >
            {{ expanded[g.type] ? '收起 ▴' : `展开其余 ${g.items.length - DEFAULT_CAP} 篇 ▾` }}
          </button>
        </div>
      </div>
    </div>
  </section>
</template>
