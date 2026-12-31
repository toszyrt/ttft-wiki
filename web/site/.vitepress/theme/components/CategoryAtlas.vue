<script setup lang="ts">
import { computed, ref } from 'vue'
import {
  allEntriesInCategory, categoryChildren, crossEntriesInCategory,
  entriesByType, entriesInCategory, fmt, getNode, iconUrl, money, rateMoney, type EntryNode,
} from '../data'
import CodexTable from './CodexTable.vue'

const props = defineProps<{ root: 'model' | 'hardware' | 'concept' }>()
const branchFilter = ref<string>('all')
const viewMode = ref<'atlas' | 'table'>('atlas')

const allBranches = computed(() =>
  categoryChildren(props.root).map((c: any) => {
    const subcats = categoryChildren(c.id).map((sc: any) => ({
      ...sc,
      entries: entriesInCategory(sc.id),
      crossCount: crossEntriesInCategory(sc.id, false).length,
    }))
    const direct = entriesInCategory(c.id)
    const all = allEntriesInCategory(c.id)
    return {
      ...c,
      entries: direct.length ? direct : all,
      totalCount: all.length,
      subcats,
      providerNode: props.root === 'model' ? getNode(`provider:${c.key}`) : null,
    }
  })
)

const totalEntries = computed(() =>
  allBranches.value.reduce((acc: number, b: any) => acc + b.totalCount, 0)
)

const totalSubcats = computed(() =>
  allBranches.value.reduce((acc: number, b: any) => acc + b.subcats.length, 0)
)

const visibleBranches = computed(() => {
  if (props.root === 'concept' && branchFilter.value !== 'all') {
    return allBranches.value.filter((b: any) => b.key === branchFilter.value)
  }
  return allBranches.value
})

// Normalization ceilings for Silicon Spec Plate mini-bars
const hwPeaks = computed(() => {
  const all = entriesByType('hardware')
  return {
    vram: Math.max(1, ...all.map((h) => Number(h.data.tableMetrics?.vramGiB || 0))),
    bw: Math.max(1, ...all.map((h) => Number(h.data.tableMetrics?.bandwidthTBs || 0))),
    compute: Math.max(1, ...all.map((h) => {
      const m = h.data.tableMetrics || {}
      return Number(m.fp4Tflops || m.fp8Tflops || m.bf16Tflops || 0)
    })),
  }
})

function hwComputeMetric(item: EntryNode): { val: number; label: string; unit: string; isFp4: boolean } {
  const m = item.data.tableMetrics || {}
  if (m.fp4Tflops) return { val: Number(m.fp4Tflops), label: fmt(m.fp4Tflops, 0), unit: 'FP4', isFp4: true }
  if (m.fp8Tflops) return { val: Number(m.fp8Tflops), label: fmt(m.fp8Tflops, 0), unit: 'FP8', isFp4: false }
  if (m.bf16Tflops) return { val: Number(m.bf16Tflops), label: fmt(m.bf16Tflops, 0), unit: 'BF16', isFp4: false }
  return { val: 0, label: '—', unit: '', isFp4: false }
}

function pctBar(val: number | null | undefined, peak: number): string {
  if (!val || val <= 0 || peak <= 0) return '0%'
  return `${Math.max(6, Math.min(100, (val / peak) * 100)).toFixed(1)}%`
}
</script>

<template>
  <!-- Crisp Monograph Intro Line -->
  <p v-if="root === 'model'" class="iw-calm-lead">
    收录 <strong>{{ allBranches.length }}</strong> 家开源团队、<strong>{{ totalEntries }}</strong> 款开源权重模型；带铜标为支持交互式 3D 架构透视，绿标表示已收录实测部署方案。
  </p>

  <p v-else-if="root === 'hardware'" class="iw-calm-lead">
    收录 <strong>{{ totalEntries }}</strong> 款 NVIDIA 主力与行业基准 GPU（覆盖 Ampere / Ada / Hopper / Blackwell 四代微架构），展示单卡显存、实测带宽与峰值算力铭牌。
  </p>

  <template v-else-if="root === 'concept'">
    <p class="iw-calm-lead">
      收录 <strong>{{ totalEntries }}</strong> 条推理优化词条（{{ allBranches.length }} 大领域，{{ totalSubcats }} 个子分类），正文提及术语自动关联悬停释义卡。
      <a :href="$u('/categories/')" class="iw-cat-hub-jump">全站分类树 →</a>
    </p>
  </template>

  <!-- Atlas vs Sortable Master Codex Table Mode Bar -->
  <div class="iw-atlas-mode-bar">
    <div class="iw-seg">
      <button type="button" :class="{ active: viewMode === 'atlas' }" @click="viewMode = 'atlas'">
        {{ root === 'concept' ? '分组图鉴' : '规格铭牌' }}
      </button>
      <button type="button" :class="{ active: viewMode === 'table' }" @click="viewMode = 'table'">
        {{ root === 'concept' ? '词条总表' : '参数总表' }} ({{ totalEntries }})
      </button>
    </div>

    <div v-if="root === 'concept' && viewMode === 'atlas'" class="iw-calm-filter" style="margin:0;">
      <button type="button" :class="{ active: branchFilter === 'all' }" @click="branchFilter = 'all'">
        全部 <span>{{ totalEntries }}</span>
      </button>
      <button
        v-for="b in allBranches"
        :key="b.id"
        type="button"
        :class="{ active: branchFilter === b.key }"
        @click="branchFilter = b.key"
      >
        {{ b.label }} <span>{{ b.totalCount }}</span>
      </button>
    </div>
  </div>

  <CodexTable v-if="viewMode === 'table'" :root="root" />

  <!-- Open Monograph Sections with Semantic H2 / H3 for Right Floating TOC -->
  <div v-else class="iw-calm-sections">
    <section v-for="(branch, bIdx) in visibleBranches" :key="branch.id" class="iw-calm-sec">
      <div class="iw-calm-sec-head">
        <span class="iw-sec-serial iw-mono">{{ String(bIdx + 1).padStart(2, '0') }}</span>
        <h2 :id="branch.key" class="iw-calm-h2">{{ branch.label }}</h2>
        <span class="iw-calm-count">{{ branch.totalCount }}</span>
        <a v-if="branch.providerNode" :href="branch.providerNode.slug" :data-iw-entry="branch.providerNode.id" class="iw-calm-more">
          厂商档案 ›
        </a>
        <a v-else-if="root === 'concept'" :href="$u(`/categories/${branch.id}/`)" class="iw-calm-more">
          分类页 ›
        </a>
      </div>

      <!-- 1. CONCEPTS: Level-3 Subcategories + 3-Col Clean Codex Grid -->
      <template v-if="root === 'concept' && branch.subcats.length">
        <div v-for="sub in branch.subcats" :key="sub.id" class="iw-calm-subsec">
          <div class="iw-calm-sub-head">
            <h3 :id="sub.key" class="iw-calm-h3">{{ sub.label }}</h3>
            <a :href="$u(`/categories/${sub.id}/`)" class="iw-calm-sub-meta">
              {{ sub.entries.length }} 条<template v-if="sub.crossCount"> + {{ sub.crossCount }} 交叉</template> ›
            </a>
          </div>
          <div class="iw-calm-concept-grid">
            <a
              v-for="item in sub.entries"
              :key="item.id"
              :href="item.slug"
              :data-iw-entry="item.id"
              class="iw-calm-concept-item"
            >
              <span class="iw-calm-concept-head">
                <img :src="iconUrl(item.icon)" class="iw-calm-concept-ic" width="16" height="16" alt="" />
                <strong class="c-concepts">{{ item.title }}</strong>
                <span v-if="item.titleZh" class="iw-title-zh-sub">{{ item.titleZh }}</span>
              </span>
              <small>{{ item.summary }}</small>
            </a>
          </div>
        </div>
      </template>

      <!-- 2. HARDWARE: Signature Silicon Die Spec Plates -->
      <div v-else-if="root === 'hardware'" class="iw-plate-grid">
        <a
          v-for="item in branch.entries"
          :key="item.id"
          :href="item.slug"
          :data-iw-entry="item.id"
          class="iw-spec-plate"
          :class="{ 'is-featured-fp4': Boolean(item.data.tableMetrics?.fp4Tflops) }"
        >
          <div class="iw-plate-top">
            <span class="iw-plate-serial iw-mono">
              {{ item.data.tableMetrics?.arch || item.badge }} · {{ item.data.tableMetrics?.hasNvlink ? 'NVLink' : 'PCIe' }}
            </span>
            <div class="iw-plate-tags">
              <span v-if="item.data.tableMetrics?.fp4Tflops" class="iw-plate-tag is-copper iw-mono">FP4</span>
              <span v-if="item.hasPlan" class="iw-plate-tag is-teal">实测 {{ item.planCount }}</span>
            </div>
          </div>

          <div class="iw-plate-hero">
            <img :src="iconUrl(item.icon)" class="iw-plate-die" width="44" height="44" alt="" />
            <div class="iw-plate-id">
              <strong class="iw-plate-title">{{ item.title }}</strong>
              <small class="iw-mono">
                {{ item.data.count }} × {{ item.data.memory }}
                <template v-if="item.data.rent"> · {{ money(item.data.rent.month) }}/月</template>
              </small>
            </div>
            <span class="iw-plate-arrow" aria-hidden="true">↗</span>
          </div>

          <div class="iw-plate-metrics">
            <div class="iw-plate-m">
              <span class="iw-plate-mk">单卡显存</span>
              <strong class="iw-plate-mv iw-mono">{{ item.data.tableMetrics?.vramLabel || item.data.memory }}</strong>
              <span class="iw-plate-bar"><i class="is-indigo" :style="{ width: pctBar(item.data.tableMetrics?.vramGiB, hwPeaks.vram) }"></i></span>
            </div>
            <div class="iw-plate-m">
              <span class="iw-plate-mk">显存带宽</span>
              <strong class="iw-plate-mv iw-mono">{{ item.data.tableMetrics?.bandwidthLabel || '—' }}</strong>
              <span class="iw-plate-bar"><i class="is-copper" :style="{ width: pctBar(item.data.tableMetrics?.bandwidthTBs, hwPeaks.bw) }"></i></span>
            </div>
            <div class="iw-plate-m">
              <span class="iw-plate-mk">算力 ({{ hwComputeMetric(item).unit || 'TFLOPS' }})</span>
              <strong class="iw-plate-mv iw-mono">{{ hwComputeMetric(item).label }}</strong>
              <span class="iw-plate-bar"><i :class="hwComputeMetric(item).isFp4 ? 'is-copper' : 'is-teal'" :style="{ width: pctBar(hwComputeMetric(item).val, hwPeaks.compute) }"></i></span>
            </div>
          </div>
        </a>
      </div>

      <!-- 3. MODELS: Signature Open-Weight Architecture Spec Plates -->
      <div v-else class="iw-plate-grid">
        <a
          v-for="item in branch.entries"
          :key="item.id"
          :href="item.slug"
          :data-iw-entry="item.id"
          class="iw-spec-plate"
          :class="{ 'is-featured-fp4': Boolean(item.data.tableMetrics?.has3dViz) }"
        >
          <div class="iw-plate-top">
            <span class="iw-plate-serial iw-mono">
              {{ item.data.tableMetrics?.arch && item.data.tableMetrics.arch !== '—' ? item.data.tableMetrics.arch : 'OPEN WEIGHTS' }}
              <template v-if="item.data.tableMetrics?.precision && item.data.tableMetrics.precision !== '—'"> · {{ item.data.tableMetrics.precision }}</template>
            </span>
            <div class="iw-plate-tags">
              <span v-if="item.data.tableMetrics?.has3dViz" class="iw-plate-tag is-copper iw-mono">3D TOWER</span>
              <span v-if="item.hasPlan" class="iw-plate-tag is-teal">实测 {{ item.planCount }}</span>
            </div>
          </div>

          <div class="iw-plate-hero">
            <img :src="iconUrl(item.icon)" class="iw-plate-logo" width="34" height="34" alt="" />
            <div class="iw-plate-id">
              <strong class="iw-plate-title">{{ item.title }}</strong>
              <small>{{ item.data.tableMetrics?.provider || branch.label }}</small>
            </div>
            <span class="iw-plate-arrow" aria-hidden="true">↗</span>
          </div>

          <div class="iw-plate-metrics">
            <div class="iw-plate-m">
              <span class="iw-plate-mk">参数规模</span>
              <strong class="iw-plate-mv iw-mono">
                <template v-if="item.data.tableMetrics?.totalParamsB">
                  {{ item.data.tableMetrics.totalParamsB }}B<em v-if="item.data.tableMetrics?.activeParamsB"> / A{{ item.data.tableMetrics.activeParamsB }}B</em>
                </template>
                <template v-else>—</template>
              </strong>
            </div>
            <div class="iw-plate-m">
              <span class="iw-plate-mk">上下文窗</span>
              <strong class="iw-plate-mv iw-mono">{{ item.data.tableMetrics?.contextLabel || '—' }}</strong>
            </div>
            <div class="iw-plate-m">
              <span class="iw-plate-mk">输出单价 /M</span>
              <strong class="iw-plate-mv iw-mono">
                {{ rateMoney(item.data.pricing.output) }}<em v-if="item.data.pricing.offpeak != null"> ({{ item.data.pricing.offpeak }}×)</em>
              </strong>
            </div>
          </div>
        </a>
      </div>
    </section>
  </div>
</template>
