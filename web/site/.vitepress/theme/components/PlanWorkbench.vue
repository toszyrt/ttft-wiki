<script setup lang="ts">
import { computed, ref } from 'vue'
import {
  economics, editSourceUrl, fmt, getNode, isSimModified, money, planHardware,
  planHasRent, planMetrics, planModel, planRuns, resourceLabel,
} from '../data'
import PlanEconomics from './PlanEconomics.vue'
import PlanBundle from './PlanBundle.vue'
import GitHistory from './GitHistory.vue'
import EntryNavbox from './EntryNavbox.vue'

const props = defineProps<{ id: string }>()
const tab = ref<'metrics' | 'recipe'>('metrics')
const activeRunIdx = ref(0)

const plan = computed(() => getNode(props.id)!)
const hw = computed(() => planHardware(plan.value))
const model = computed(() => planModel(plan.value))
const runs = computed(() => planRuns(plan.value))
const run = computed(() => planMetrics(plan.value, activeRunIdx.value))
const hasRent = computed(() => planHasRent(plan.value))
const eco = computed(() => economics(plan.value, false, activeRunIdx.value))
const simChanged = computed(() => isSimModified())
const editUrl = computed(() => editSourceUrl(plan.value))
const totalGpus = computed(() => Math.max(1, plan.value.data.nodes * plan.value.data.gpus_per_node))
const tpsPerGpu = computed(() => run.value.tpsPerGpu ?? (run.value.output_tps / totalGpus.value))
const cfgJson = computed(() => JSON.stringify(plan.value.data.config, null, 2))
const copied = ref(false)

interface RecipeSection {
  title: string
  rows: Array<{ k: string; v: string }>
}

function flattenEntries(obj: any, prefix = ''): Array<{ k: string; v: string }> {
  if (obj == null) return []
  if (typeof obj !== 'object') return [{ k: prefix || '值', v: String(obj) }]
  const out: Array<{ k: string; v: string }> = []
  for (const [k, v] of Object.entries(obj)) {
    const label = prefix ? `${prefix}.${k}` : k
    if (v != null && typeof v === 'object' && !Array.isArray(v)) {
      out.push(...flattenEntries(v, label))
    } else {
      out.push({ k: label, v: Array.isArray(v) ? v.join(', ') : String(v) })
    }
  }
  return out
}

const recipeSections = computed<RecipeSection[]>(() => {
  const c = plan.value?.data?.config || {}
  const secs: RecipeSection[] = []
  const baseRows: Array<{ k: string; v: string }> = []
  if (c.engine) baseRows.push({ k: 'engine', v: String(c.engine) })
  if (c.context_length) baseRows.push({ k: 'context_length', v: fmt(c.context_length, 0) })
  if (c.transport) baseRows.push({ k: 'transport', v: String(c.transport) })
  if (c.reasoning_parser) baseRows.push({ k: 'reasoning_parser', v: String(c.reasoning_parser) })
  if (c.tool_call_parser) baseRows.push({ k: 'tool_call_parser', v: String(c.tool_call_parser) })
  if (baseRows.length) secs.push({ title: '运行引擎与传输', rows: baseRows })
  if (c.parallelism) secs.push({ title: '并行与拓扑参数', rows: flattenEntries(c.parallelism) })
  if (c.kernels) secs.push({ title: '算子与投机解码', rows: flattenEntries(c.kernels) })
  if (c.cache) secs.push({ title: 'KV 分级缓存配置', rows: flattenEntries(c.cache) })
  if (c.scheduling) secs.push({ title: '批处理与调度策略', rows: flattenEntries(c.scheduling, typeof c.scheduling === 'string' ? 'policy' : '') })
  if (c.router) secs.push({ title: '网关与路由策略', rows: flattenEntries(c.router) })
  return secs
})

async function copyCfg() {
  try {
    await navigator.clipboard.writeText(cfgJson.value)
    copied.value = true
    setTimeout(() => { copied.value = false }, 1600)
  } catch {}
}
</script>

<template>
  <div v-if="plan" class="iw-workbench">
    <!-- Focused Compact Spec Header -->
    <header class="iw-wb-head">
      <div class="iw-wb-title-row">
        <div style="min-width:0;flex:1;">
          <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
            <h1 class="iw-wb-h1">{{ plan.title }}</h1>
            <span class="iw-pill-subtle">{{ plan.data.code }}</span>
            <span v-if="run.demo" class="iw-pill-demo" title="演示口径数据，待正式跑测后替换">Demo 口径</span>
            <a v-if="editUrl" :href="editUrl" target="_blank" rel="noopener noreferrer" class="iw-edit-gh-btn">编辑 ↗</a>
          </div>
          <p class="iw-wb-sub">
            <a :href="model.slug" :data-iw-entry="model.id" class="iw-concept c-models">{{ model.title }}</a>
            <span v-if="plan.data.modelRevision" class="iw-pill-subtle">rev {{ plan.data.modelRevision }}</span>
            <span class="iw-x">×</span>
            <a :href="hw.slug" :data-iw-entry="hw.id" class="iw-concept c-hardware">{{ hw.title }}</a>
            <span class="iw-gap"></span>
            <span>{{ resourceLabel(plan) }}</span>
            <span class="iw-gap"></span>
            <span>{{ plan.data.layout }}</span>
            <span class="iw-gap"></span>
            <span>{{ plan.data.owner ? `${plan.data.owner} · ` : '' }}更新 {{ plan.data.date }}</span>
          </p>
          <p v-if="plan.summary" class="iw-wb-summary">{{ plan.summary }}</p>
        </div>

        <div v-if="hasRent" class="iw-wb-net">
          <small>{{ simChanged ? '试算口径扣租月余额' : '默认口径扣租月余额' }}</small>
          <strong :class="eco.net >= -0.005 ? 'iw-yes' : 'iw-no'">
            {{ eco.net > 0.005 ? '+' : '' }}{{ money(eco.net) }}
          </strong>
        </div>
        <div v-else class="iw-wb-net">
          <small>单卡输出效率</small>
          <strong class="c-plans">
            {{ fmt(tpsPerGpu, tpsPerGpu >= 1000 ? 0 : 1) }} <span style="font-size:12px;font-weight:600;">tok/s</span>
          </strong>
        </div>
      </div>

      <!-- Clean 2-Tab Switcher: 性能与成本 | 部署配方 -->
      <nav class="iw-wb-tabs" role="tablist">
        <button type="button" :class="{ active: tab === 'metrics' }" @click="tab = 'metrics'">
          性能与成本<span v-if="runs.length > 1" class="iw-tab-count">{{ runs.length }}</span>
        </button>
        <button type="button" :class="{ active: tab === 'recipe' }" @click="tab = 'recipe'">
          部署配方<span v-if="plan.data.bundle?.files?.length" class="iw-tab-count">{{ plan.data.bundle.files.length }}</span>
        </button>
      </nav>
    </header>

    <!-- Tab 1: 性能与成本（多口径切换） -->
    <div v-show="tab === 'metrics'" class="iw-wb-panel">
      <PlanEconomics :id="id" v-model:run-idx="activeRunIdx" />
    </div>

    <!-- Tab 2: 部署配方（结构化参数 + 部署步骤与说明 + 部署包 + 清单与历史） -->
    <div v-show="tab === 'recipe'" class="iw-wb-panel">
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:14px;gap:10px;flex-wrap:wrap;">
        <strong style="font-size:15px;">结构化配置参数</strong>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <a v-if="plan.data.bundle?.zipUrl" :href="plan.data.bundle.zipUrl" download class="iw-btn-primary">下载部署包 ZIP</a>
          <button type="button" class="iw-btn-ghost" @click="copyCfg">{{ copied ? '已复制 JSON ✓' : '复制完整 JSON' }}</button>
        </div>
      </div>

      <div class="iw-recipe-grid">
        <section v-for="sec in recipeSections" :key="sec.title" class="iw-recipe-card">
          <div class="iw-recipe-title">{{ sec.title }}</div>
          <dl>
            <div v-for="r in sec.rows" :key="r.k" class="iw-recipe-row">
              <dt class="iw-mono">{{ r.k }}</dt>
              <dd class="iw-mono">{{ r.v }}</dd>
            </div>
          </dl>
        </section>
      </div>

      <details class="iw-raw-json-fold">
        <summary>展开完整原始配置 JSON</summary>
        <pre class="iw-code-box"><code>{{ cfgJson }}</code></pre>
      </details>

      <div class="iw-wb-prose" style="margin-top:22px;">
        <slot />
      </div>

      <div v-if="plan.data.bundle" style="margin-top:24px;padding-top:18px;border-top:1px solid var(--vp-c-divider);">
        <PlanBundle :id="id" />
      </div>

      <div v-if="plan.data.manifests?.length || plan.sources?.length" class="iw-manifests-box">
        <strong style="display:block;font-size:14px;margin-bottom:8px;">参考清单与上游来源</strong>
        <ul>
          <li v-for="m in (plan.data.manifests || [])" :key="m.url">
            <a :href="m.url" target="_blank" rel="noopener noreferrer">{{ m.name }} ↗</a>
          </li>
          <li v-for="s in (plan.sources || [])" :key="s.url">
            <a :href="s.url" target="_blank" rel="noopener noreferrer">{{ s.label }} ↗</a>
          </li>
        </ul>
      </div>

      <GitHistory :id="id" collapsed />
    </div>

    <EntryNavbox :id="id" />
  </div>
</template>
