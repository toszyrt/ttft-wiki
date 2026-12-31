<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { fmt, graph } from '../data'

const cases = computed(() => graph.router || [])
const caseIdx = ref(0)
const winIdx = ref(0)
const selectedRow = ref(0)

const activeCase = computed(() => cases.value[caseIdx.value])

watch(caseIdx, () => {
  winIdx.value = 0
  selectedRow.value = activeCase.value?.default ?? 0
}, { immediate: true })

const currentWin = computed(() => activeCase.value?.windows?.[winIdx.value] || ['', ''])

const rows = computed(() => {
  const c = activeCase.value
  if (!c) return []
  return (c.rows || []).map((r: any, i: number) => {
    const vals = r.values?.[winIdx.value] || []
    return { idx: i, label: r.label, name: r.name, c: r.c, rounds: r.rounds, passed: r.passed, tps: vals[0], ttft: vals[1], rps: vals[2] }
  })
})

const maxTps = computed(() => Math.max(1, ...rows.value.map((r: any) => Number(r.tps) || 0)))
const picked = computed(() => rows.value[selectedRow.value] || rows.value[0])
</script>

<template>
  <div v-if="!cases.length" class="iw-muted-note">暂无路由与 PD 实测数据。</div>
  <div v-else>
    <p class="iw-page-lead">
      交互式对比不同路由策略、并发与统计窗口下的输出吞吐、TTFT P95 与稳态表现。数据直接从仓库实测日志生成。
    </p>

    <div class="iw-doc-toolbar" style="margin:14px 0;">
      <div class="iw-seg">
        <button v-for="(c, idx) in cases" :key="c.id" type="button" :class="{ active: caseIdx === idx }" @click="caseIdx = idx">
          {{ c.title }}（{{ c.hardware }}）
        </button>
      </div>
      <div v-if="activeCase?.windows?.length" class="iw-seg">
        <button v-for="(w, wi) in activeCase.windows" :key="w[0]" type="button" :class="{ active: winIdx === wi }" @click="winIdx = wi">
          {{ w[0] }}
        </button>
      </div>
    </div>

    <div v-if="activeCase" class="iw-router-meta">
      <div class="iw-router-meta-row">
        <span><strong>模型：</strong>{{ activeCase.model }}</span>
        <span><strong>配置：</strong>{{ activeCase.hardware }} / {{ activeCase.layout }}</span>
        <span><strong>数据集：</strong>{{ activeCase.dataset }}</span>
        <span><strong>引擎：</strong><code>{{ activeCase.engine }}</code></span>
        <span style="margin-left:auto;"><span class="iw-badge">{{ activeCase.status }}</span></span>
      </div>
      <div class="iw-router-meta-sub">
        <strong>窗口说明（{{ currentWin[0] }}）：</strong>{{ currentWin[1] }}
        <a v-if="activeCase.source" :href="activeCase.source" target="_blank" rel="noopener" style="margin-left:8px;">原始记录 ↗</a>
      </div>
    </div>

    <div v-if="picked" class="iw-kpi-strip">
      <div class="iw-kpi-box">
        <small>选中项</small>
        <strong style="font-size:16px;">{{ picked.label }} {{ picked.name }}</strong>
      </div>
      <div class="iw-kpi-box">
        <small>输出吞吐 (tok/s)</small>
        <strong class="c-plans">{{ fmt(picked.tps, 0) }}</strong>
      </div>
      <div class="iw-kpi-box">
        <small>TTFT P95 (s)</small>
        <strong :class="activeCase.limit && picked.ttft > activeCase.limit ? 'iw-no' : 'iw-yes'">{{ fmt(picked.ttft, 3) }} s</strong>
      </div>
      <div class="iw-kpi-box">
        <small>{{ picked.rps != null ? '请求速率 (req/s)' : '通过轮次' }}</small>
        <strong>{{ picked.rps != null ? fmt(picked.rps, 2) : `${picked.passed}/${picked.rounds}` }}</strong>
      </div>
    </div>

    <table>
      <thead>
        <tr>
          <th style="text-align:left;">组别 / 策略</th>
          <th style="text-align:right;">并发</th>
          <th style="text-align:left;min-width:220px;">输出吞吐 (tok/s)</th>
          <th style="text-align:right;">TTFT P95 (s)</th>
          <th style="text-align:right;">{{ rows[0]?.rps != null ? 'req/s' : '验收' }}</th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="r in rows"
          :key="`${r.label}-${r.name}-${r.c}`"
          class="iw-clickable-row"
          :class="{ selected: selectedRow === r.idx }"
          @click="selectedRow = r.idx"
        >
          <td><span class="iw-badge" style="margin-right:6px;">{{ r.label }}</span><strong>{{ r.name }}</strong></td>
          <td class="iw-num">{{ r.c }}</td>
          <td>
            <div class="iw-bar-cell">
              <div class="iw-bar-track">
                <div class="iw-bar-fill" :style="{ width: `${Math.round((Number(r.tps) / maxTps) * 100)}%` }"></div>
              </div>
              <span class="iw-mono" style="font-size:12.5px;min-width:68px;text-align:right;">{{ fmt(r.tps, 0) }}</span>
            </div>
          </td>
          <td class="iw-num" :class="activeCase.limit && r.ttft > activeCase.limit ? 'iw-no' : ''">{{ fmt(r.ttft, 3) }}</td>
          <td class="iw-num">{{ r.rps != null ? fmt(r.rps, 2) : `${r.passed}/${r.rounds}` }}</td>
        </tr>
      </tbody>
    </table>

    <p v-if="activeCase?.note" class="iw-muted-sub" style="margin-top:10px;">说明：{{ activeCase.note }}</p>
  </div>
</template>
