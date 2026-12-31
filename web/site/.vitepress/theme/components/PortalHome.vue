<script setup lang="ts">
import { computed } from 'vue'
import {
  economics, entriesByType, fmt, getNode, graph,
  planHardware, planHasRent, planMetrics, planModel, type EntryNode,
} from '../data'
import GraphExplorer from './GraphExplorer.vue'

const plans = [...entriesByType('plan')].sort((a, b) => {
  const da = a.data?.date || ''
  const db = b.data?.date || ''
  return (db < da ? -1 : db > da ? 1 : 0) || (b.title < a.title ? -1 : b.title > a.title ? 1 : 0)
})
const docs = [...entriesByType('doc')].sort((a, b) => {
  const pa = a.data?.pinned ? 1 : 0
  const pb = b.data?.pinned ? 1 : 0
  if (pa !== pb) return pb - pa
  const da = a.meta?.updatedAt || ''
  const db = b.meta?.updatedAt || ''
  return (db < da ? -1 : db > da ? 1 : 0) || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0)
})
const concepts = entriesByType('concept')

const homeCfg = graph.home || {}

interface NavLink {
  title: string
  href: string
  entryId?: string
}

const navRows = computed(() =>
  (homeCfg.navRows || []).map((row: any) => ({
    label: row.label,
    href: row.href,
    links: (row.links || [])
      .map((item: any): NavLink | null => {
        if (typeof item === 'string') {
          const n = getNode(item)
          return n ? { title: n.title, href: n.slug, entryId: n.id } : null
        }
        if (item?.entryId) {
          const n = getNode(item.entryId)
          return n ? { title: item.title || n.title, href: n.slug, entryId: n.id } : null
        }
        return item?.href ? { title: item.title, href: item.href } : null
      })
      .filter((x: NavLink | null): x is NavLink => Boolean(x)),
  }))
)

const baselineRows = computed(() =>
  (homeCfg.baseline || [])
    .map((b: any) => {
      const target = b.entryId ? getNode(b.entryId) : null
      if (!target && !b.href) return null
      return {
        label: b.label,
        value: b.value || target?.title || '',
        href: b.href || target?.slug || '/',
        entryId: target?.id,
      }
    })
    .filter(Boolean)
)

function tpsShort(p: EntryNode) {
  const t = planMetrics(p).output_tps
  return t >= 1000 ? `${fmt(t / 1000, 1)}k` : fmt(t, 0)
}
</script>

<template>
  <div class="iw-moe-home-wrap">
    <div class="iw-moe-home-grid iw-home-wide-grid">
      <!-- 1. Hero Stage: Live Knowledge Graph (Left) + Vertical Plans & Guides Rail (Right) -->
      <div class="iw-home-hero-stage">
        <GraphExplorer embedded />

        <aside class="iw-home-vertical-rail">
          <!-- Vertical Card 1: 最佳实践 -->
          <section class="iw-moe-card iw-home-rail-card">
            <div class="iw-moe-sec-bar">
              <h2>最佳实践</h2>
              <a :href="$u('/plans/')">全部 {{ plans.length }} 套 / 对比 ›</a>
            </div>
            <ul class="iw-moe-feed iw-home-plans-feed">
              <li v-for="p in plans.slice(0, 6)" :key="p.id">
                <a :href="p.slug" :data-iw-entry="p.id" class="iw-home-plan-row">
                  <div class="iw-home-plan-top">
                    <time class="iw-mono">{{ p.data.date }}</time>
                    <span class="iw-home-plan-title c-plans">{{ p.title }}</span>
                    <i
                      class="iw-dot iw-home-plan-dot"
                      :class="planHasRent(p) ? (economics(p).net >= -0.005 ? 'ok' : 'no') : 'perf'"
                      :title="planHasRent(p) ? (economics(p).net >= -0.005 ? '基准假设可回本' : '基准假设未回本') : '公开实测方案（仅性能基准）'"
                    ></i>
                  </div>
                  <small>{{ planModel(p).title }} / {{ planHardware(p).title }}（{{ tpsShort(p) }} tok/s）</small>
                </a>
              </li>
            </ul>
          </section>

          <!-- Vertical Card 2: 专题指南 -->
          <section class="iw-moe-card iw-home-rail-card iw-moe-card--fill">
            <div class="iw-moe-sec-bar">
              <h2>专题指南</h2>
              <a :href="$u('/wiki/')">全部 {{ docs.length }} 篇 ›</a>
            </div>
            <div v-if="!docs.length" class="iw-muted-note" style="margin:8px 0 4px;line-height:1.65;">
              首批专题指南开放社区共建，欢迎通过 Pull Request 投稿 Kernel / Engine / Router / Runtime / Benchmark 源码解析与实测复盘。
            </div>
            <ul v-else class="iw-home-guides iw-home-guides--compact">
              <li v-for="d in docs.slice(0, 5)" :key="d.id">
                <a :href="d.slug" :data-iw-entry="d.id" class="iw-home-guide-compact">
                  <div class="iw-home-guide-top">
                    <span v-if="d.data?.sectionLabel" class="iw-home-guide-tag">{{ d.data.sectionLabel }}</span>
                    <strong class="c-wiki">{{ d.title }}</strong>
                    <span v-if="d.data?.author" class="iw-home-guide-author">{{ d.data.author }}</span>
                  </div>
                  <small>{{ d.summary }}</small>
                </a>
              </li>
            </ul>
          </section>
        </aside>
      </div>

      <!-- 3. Secondary Band: 百科导航 (Left) + 当前评测基线 (Right) -->
      <div class="iw-home-hero-stage iw-home-lower-band">
        <section class="iw-moe-card">
          <div class="iw-moe-sec-bar">
            <h2>百科导航</h2>
            <a :href="$u('/concepts/')">全部 {{ concepts.length }} 条词条 ›</a>
          </div>
          <div class="iw-moe-navbox">
            <div v-for="row in navRows" :key="row.label" class="iw-moe-navbox-row">
              <a :href="row.href" class="iw-moe-navbox-th">{{ row.label }}</a>
              <div class="iw-moe-navbox-td">
                <a
                  v-for="item in row.links"
                  :key="item.href"
                  :href="item.href"
                  :data-iw-entry="item.entryId"
                  class="iw-moe-navbox-link"
                >{{ item.title }}</a>
              </div>
            </div>
          </div>
        </section>

        <section class="iw-moe-card iw-moe-base-card iw-moe-card--fill">
          <div class="iw-moe-sec-bar iw-moe-sec-bar--tight">
            <h2>当前评测基线</h2>
            <a :href="$u('/pricing/scenario/')">计费口径 ›</a>
          </div>
          <dl class="iw-moe-base-dl">
            <div v-for="b in baselineRows" :key="b.href" class="iw-moe-base-row">
              <dt>{{ b.label }}</dt>
              <dd>
                <a :href="b.href" :data-iw-entry="b.entryId" class="iw-mono">{{ b.value }}</a>
              </dd>
            </div>
          </dl>
        </section>
      </div>
    </div>
  </div>
</template>
