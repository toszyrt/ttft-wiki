<script setup lang="ts">
import { computed } from 'vue'
import { getNode, graph, rateMoney, simState, usdRate, type EntryNode } from '../data'

const props = defineProps<{ id: string }>()
const prov = computed(() => getNode(props.id))
const models = computed<EntryNode[]>(() =>
  (prov.value?.data?.modelIds || []).map((mid: string) => getNode(mid)).filter((x: any): x is EntryNode => Boolean(x))
)

function fmtPrice(v: number | null | undefined) {
  return v == null ? '—' : rateMoney(v)
}
</script>

<template>
  <div v-if="prov">
    <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:10px;">
      <p class="iw-muted-sub" style="margin:0;">
        价格口径：{{ simState.currency === 'USD' ? `美元折算（1 USD = ${usdRate()} CNY）` : '人民币（元 / 百万 token）' }}，更新日期 <code>{{ graph.scenario.as_of }}</code>
        <a v-if="prov.sources?.[0]" :href="prov.sources[0].url" target="_blank" rel="noopener" style="margin-left:10px;">官方价目页 ↗</a>
      </p>
      <div class="iw-cur-switch">
        <button type="button" :class="{ active: simState.currency === 'CNY' }" @click="simState.currency = 'CNY'">¥ CNY</button>
        <button type="button" :class="{ active: simState.currency === 'USD' }" @click="simState.currency = 'USD'">$ USD</button>
      </div>
    </div>
    <div v-if="prov.data.billing?.length" class="iw-billing-chips">
      <span v-for="([k, v], i) in prov.data.billing" :key="i" class="iw-billing-chip">
        <strong>{{ k }}：</strong>{{ v }}
      </span>
    </div>
    <table>
      <thead>
        <tr>
          <th style="text-align:left;">模型</th>
          <th style="text-align:right;">输入 (元/百万)</th>
          <th style="text-align:right;">缓存命中</th>
          <th style="text-align:right;">输出 (元/百万)</th>
          <th style="text-align:right;">非高峰系数</th>
          <th style="text-align:left;">说明</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="m in models" :key="m.id">
          <td style="white-space:nowrap;">
            <a :href="m.slug" :data-iw-entry="m.id" class="c-models" style="font-weight:650;text-decoration:none;white-space:nowrap;">{{ m.title }}</a>
            <div style="margin-top:3px;display:flex;gap:5px;flex-wrap:wrap;">
              <span v-if="m.data.isDefault" class="iw-badge ok">自建测算基准</span>
              <span v-if="m.hasPlan" class="iw-badge">{{ m.planCount }} 套最佳实践</span>
            </div>
          </td>
          <td class="iw-num">{{ fmtPrice(m.data.pricing.input) }}</td>
          <td class="iw-num iw-muted">{{ fmtPrice(m.data.pricing.cached) }}</td>
          <td class="iw-num"><strong>{{ fmtPrice(m.data.pricing.output) }}</strong></td>
          <td class="iw-num iw-muted">{{ m.data.pricing.offpeak == null ? '不区分' : `${m.data.pricing.offpeak}×` }}</td>
          <td style="font-size:12.5px;color:var(--vp-c-text-2);">{{ m.data.pricing.note || '—' }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
