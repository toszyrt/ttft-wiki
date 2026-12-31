<script setup lang="ts">
import { computed, ref } from 'vue'
import { economics, entriesByType, getNode, graph, iconUrl, money, planHasRent, rateMoney, resourceLabel, simState, threshold, usdRate, type EntryNode } from '../data'
import RoiSimBar from './RoiSimBar.vue'

const region = ref<'all' | '国内' | '海外'>('all')
const allProviders = entriesByType('provider')
const providers = computed(() =>
  region.value === 'all' ? allProviders : allProviders.filter((p) => p.data.region === region.value)
)
const rentList = entriesByType('hardware').filter((h) => h.data.rent)
const allPlans = entriesByType('plan').filter(planHasRent)

function modelsOf(prov: EntryNode): EntryNode[] {
  return (prov.data.modelIds || []).map((id: string) => getNode(id)).filter((x: any): x is EntryNode => Boolean(x))
}

function jumpTo(pid: string) {
  document.getElementById(`prov-${pid}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

function fmtPrice(v: number | null | undefined) {
  return v == null ? '—' : rateMoney(v)
}
</script>

<template>
  <p class="iw-page-lead">
    所有模型官方 API 价目统一折算为<strong>人民币（元 / 百万 token）</strong>，统计基准日期 <code>{{ graph.scenario.as_of }}</code>。
    <a :href="$u('/pricing/scenario/')">查看计费与销售假设 ›</a>
  </p>

  <div class="iw-doc-toolbar" style="margin:16px 0 12px;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;">
    <h2 style="margin:0;border:0;padding:0;">开源模型官方 API 参考价目表（{{ providers.length }} 家团队）</h2>
    <div class="iw-cur-switch" :title="`参考汇率 1 USD = ${usdRate()} CNY`">
      <button type="button" :class="{ active: simState.currency === 'CNY' }" @click="simState.currency = 'CNY'">¥ CNY</button>
      <button type="button" :class="{ active: simState.currency === 'USD' }" @click="simState.currency = 'USD'">$ USD</button>
    </div>
  </div>

  <div class="iw-jump-strip">
    <button v-for="prov in providers" :key="prov.id" type="button" class="iw-jump-btn" @click="jumpTo(prov.data.pid)">
      <img :src="iconUrl(prov.icon)" class="iw-icon" width="18" height="18" alt="" />
      <span>{{ prov.title }}</span>
    </button>
  </div>

  <div v-for="prov in providers" :id="`prov-${prov.data.pid}`" :key="prov.id" class="iw-pricing-card">
    <div class="iw-pricing-card-head">
      <img :src="iconUrl(prov.icon)" class="iw-icon" width="24" height="24" alt="" />
      <a :href="prov.slug" class="c-providers" style="font-weight:750;font-size:15px;text-decoration:none;">{{ prov.title }}</a>
      <span class="iw-badge" :class="{ global: prov.data.region === '海外' }">{{ prov.data.region }}</span>
      <span v-if="prov.data.billing?.length" class="iw-pricing-billing">
        {{ prov.data.billing.map(([k, v]: [string, string]) => `${k}：${v}`).join(' / ') }}
      </span>
      <a v-if="prov.sources?.[0]" :href="prov.sources[0].url" target="_blank" rel="noopener" class="iw-wiki-box-more">官网 ↗</a>
    </div>
    <table style="margin:0;border:0;">
      <thead>
        <tr>
          <th style="text-align:left;">模型</th>
          <th style="text-align:right;">输入 (元/百万)</th>
          <th style="text-align:right;">缓存命中</th>
          <th style="text-align:right;">输出 (元/百万)</th>
          <th style="text-align:left;">备注</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="m in modelsOf(prov)" :key="m.id">
          <td>
            <a :href="m.slug" :data-iw-entry="m.id" class="c-models" style="font-weight:650;text-decoration:none;">{{ m.title }}</a>
            <span v-if="m.data.isDefault" class="iw-badge ok" style="margin-left:6px;">测算基准</span>
          </td>
          <td class="iw-num">{{ fmtPrice(m.data.pricing.input) }}</td>
          <td class="iw-num iw-muted">{{ fmtPrice(m.data.pricing.cached) }}</td>
          <td class="iw-num"><strong>{{ fmtPrice(m.data.pricing.output) }}</strong></td>
          <td style="font-size:12px;color:var(--vp-c-text-3);">{{ m.data.pricing.note || '—' }}</td>
        </tr>
      </tbody>
    </table>
  </div>

  <h2>GPU 整机参考月租</h2>
  <table>
    <thead>
      <tr>
        <th style="text-align:left;">机型</th>
        <th style="text-align:left;">规格</th>
        <th style="text-align:right;">整机月租</th>
        <th style="text-align:right;">单卡折算月租</th>
      </tr>
    </thead>
    <tbody>
      <tr v-for="h in rentList" :key="h.id">
        <td>
          <a :href="h.slug" :data-iw-entry="h.id" class="iw-concept c-hardware">{{ h.title }}</a>
        </td>
        <td>{{ h.data.count }} × {{ h.data.memory }}</td>
        <td class="iw-num"><strong>{{ money(h.data.rent.month) }}</strong></td>
        <td class="iw-num iw-muted">{{ money(h.data.rent.month / h.data.count) }}</td>
      </tr>
    </tbody>
  </table>

  <h2>全方案月度回本测算总表</h2>
  <RoiSimBar />
  <table>
    <thead>
      <tr>
        <th style="text-align:left;">方案</th>
        <th style="text-align:left;">规模</th>
        <th style="text-align:right;">月租成本</th>
        <th style="text-align:right;">预计月售</th>
        <th style="text-align:right;">扣租余额</th>
        <th style="text-align:right;">保本折扣 / 利用率</th>
      </tr>
    </thead>
    <tbody>
      <tr v-for="p in allPlans" :key="p.id">
        <td>
          <a :href="p.slug" :data-iw-entry="p.id" class="iw-concept c-plans">{{ p.title }}</a>
        </td>
        <td>{{ resourceLabel(p) }}</td>
        <td class="iw-num">{{ money(economics(p).rent) }}</td>
        <td class="iw-num">{{ money(economics(p).sales) }}</td>
        <td class="iw-num" :class="economics(p).net >= -0.005 ? 'iw-yes' : 'iw-no'">{{ money(economics(p).net) }}</td>
        <td class="iw-num" style="font-size:12.5px;">{{ threshold(economics(p).minDiscount, 10, '折') }} / {{ threshold(economics(p).minLoad, 100, '%') }}</td>
      </tr>
    </tbody>
  </table>
</template>
