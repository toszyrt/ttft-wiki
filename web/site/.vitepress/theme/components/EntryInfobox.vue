<script setup lang="ts">
import { siteHref } from '../data'
import { computed } from 'vue'
import { editSourceUrl, getNode, graph, iconUrl, money, type EntryNode } from '../data'
import RichText from './RichText.vue'

const props = defineProps<{ id: string }>()
const node = computed(() => getNode(props.id))
const editUrl = computed(() => editSourceUrl(node.value))

const graphStats = computed(() => {
  const n = node.value
  if (!n) return null
  const outs: any[] = graph.outlinks?.[n.id] || []
  const ins: any[] = graph.backlinks?.[n.id] || []
  const syn = new Set([
    ...outs.filter((e) => e.kind === 'synergizes_with').map((e) => e.to),
    ...ins.filter((e) => e.kind === 'synergizes_with').map((e) => e.from),
  ]).size
  const req = outs.filter((e) => e.kind === 'requires').length
  const en = ins.filter((e) => e.kind === 'requires').length
  const refs = ins.filter((e) => e.kind === 'mentions').length
  if (!(syn + req + en + refs)) return null
  return { syn, req, en, refs }
})

const deepDocs = computed<EntryNode[]>(() => {
  const n = node.value
  if (!n || n.type === 'doc') return []
  const ins: any[] = graph.backlinks?.[n.id] || []
  const seen = new Set<string>()
  const out: EntryNode[] = []
  for (const e of ins) {
    if (seen.has(e.from)) continue
    const src = getNode(e.from)
    if (src && src.type === 'doc' && src.status === 'verified') {
      seen.add(e.from)
      out.push(src)
    }
  }
  return out.slice(0, 2)
})

const groups = computed(() => {
  const n = node.value
  if (!n) return []
  return (n.infobox || []).filter((g) => g.rows?.length)
})

const foot = computed(() => {
  const n = node.value
  if (!n) return null
  if (n.type === 'hardware') {
    const rent = n.data.rent
    return rent
      ? { href: siteHref('/plans/'), text: `整机月租 ${money(rent.month)} / 月 →`, external: false }
      : { href: '', text: '行业参考机型', external: false }
  }
  if (n.type === 'concept') {
    return { href: siteHref('/concepts/'), text: '浏览全部推理词条 →', external: false }
  }
  if (n.sources?.length) {
    return { href: n.sources[0].url, text: `${n.sources[0].label} ↗`, external: true }
  }
  return null
})
</script>

<template>
  <template v-if="node">
    <!-- Authentic Moegirlpedia / MediaWiki Structured Float-Right Infobox -->
    <aside class="iw-infobox iw-infobox--float" :data-domain="node.type">
      <div class="iw-infobox-title">
        <span>{{ node.title }}</span>
        <small v-if="node.titleZh" class="iw-infobox-title-zh">{{ node.titleZh }}</small>
      </div>
      <div class="iw-infobox-art">
        <img :src="iconUrl(node.icon)" alt="" />
        <span class="iw-infobox-caption">{{ node.kicker }}</span>
      </div>
      <template v-for="grp in groups" :key="grp.title">
        <div class="iw-infobox-sec">{{ grp.title }}</div>
        <table class="iw-infobox-table">
          <tbody>
            <tr v-for="row in grp.rows" :key="row.label">
              <th><RichText :segments="row.labelSegments" :fallback="row.label" /></th>
              <td><RichText :segments="row.segments" :fallback="row.value" /></td>
            </tr>
          </tbody>
        </table>
      </template>

      <template v-if="node.type === 'concept' && graphStats">
        <div class="iw-infobox-sec">图谱属性</div>
        <div class="iw-infobox-stats">
          <span v-if="graphStats.syn"><b>{{ graphStats.syn }}</b> 协同</span>
          <span v-if="graphStats.req"><b>{{ graphStats.req }}</b> 前置</span>
          <span v-if="graphStats.en"><b>{{ graphStats.en }}</b> 赋能</span>
          <span v-if="graphStats.refs"><b>{{ graphStats.refs }}</b> 引用</span>
          <a :href="$u(`/graph/?focus=${encodeURIComponent(node.id)}`)" class="iw-infobox-graph-btn">图谱 ↗</a>
        </div>
      </template>

      <template v-if="deepDocs.length">
        <div class="iw-infobox-sec">深度源码研究</div>
        <div class="iw-infobox-docs">
          <a v-for="d in deepDocs" :key="d.id" :href="d.slug" :data-iw-entry="d.id" class="iw-infobox-doc-link">
            {{ d.title }} ›
          </a>
        </div>
      </template>

      <a
        v-if="foot && foot.href"
        :href="foot.href"
        :target="foot.external ? '_blank' : undefined"
        :rel="foot.external ? 'noopener noreferrer' : undefined"
        class="iw-infobox-foot"
      >
        {{ foot.text }}
      </a>
      <span v-else-if="foot" class="iw-infobox-foot muted">{{ foot.text }}</span>
    </aside>

    <div class="iw-hero-lead">
      <nav v-if="node.breadcrumb?.length" class="iw-breadcrumb" aria-label="分类路径">
        <template v-for="(c, idx) in node.breadcrumb" :key="c.id">
          <span v-if="idx > 0" class="iw-crumb-sep">/</span>
          <a :href="c.route" class="iw-crumb-link">{{ c.label }}</a>
        </template>
      </nav>
      <div class="iw-hero-title-row">
        <div class="iw-hero-title-group">
          <h1 class="iw-hero-title">{{ node.title }}</h1>
          <span v-if="node.titleZh" class="iw-hero-title-zh">{{ node.titleZh }}</span>
        </div>
        <a v-if="editUrl" :href="editUrl" target="_blank" rel="noopener noreferrer" class="iw-edit-gh-btn" title="在 GitHub 上编辑此词条">
          编辑词条 ↗
        </a>
      </div>
      <p class="iw-hero-summary">
        <RichText :segments="node.summarySegments" :fallback="node.summary" />
      </p>
    </div>
  </template>
</template>
