<script setup lang="ts">
import { computed, ref } from 'vue'
import { entriesByType, fmt, getNode, iconUrl, type EntryNode } from '../data'

const region = ref<'all' | '国内' | '海外'>('all')
const allProviders = entriesByType('provider')
const filtered = computed(() =>
  region.value === 'all' ? allProviders : allProviders.filter((p) => p.data.region === region.value)
)

function priceRange(prov: EntryNode) {
  const models = (prov.data.modelIds || []).map((id: string) => getNode(id)).filter(Boolean) as EntryNode[]
  const inputs = models.map((m) => m.data.pricing.input).filter((x) => typeof x === 'number')
  const outputs = models.map((m) => m.data.pricing.output).filter((x) => typeof x === 'number')
  if (!inputs.length || !outputs.length) return '—'
  return `入 ¥${fmt(Math.min(...inputs), 2)} 起 / 出 ¥${fmt(Math.min(...outputs), 2)} 起`
}
</script>

<template>
  <div class="iw-doc-toolbar" style="margin-bottom:14px;">
    <p>收录 <strong>{{ allProviders.length }}</strong> 家开源权重模型团队的官方 API 人民币参考报价、计费方式与本站部署方案关联。</p>
  </div>

  <div class="iw-prov-grid">
    <a v-for="prov in filtered" :key="prov.id" :href="prov.slug" :data-iw-entry="prov.id" class="iw-prov-tile">
      <div style="display:flex;align-items:center;gap:10px;">
        <img :src="iconUrl(prov.icon)" class="iw-icon" width="34" height="34" alt="" />
        <div style="min-width:0;">
          <strong class="c-providers" style="display:block;font-size:15.5px;">{{ prov.title }}</strong>
          <div style="display:flex;gap:5px;margin-top:2px;flex-wrap:wrap;">
            <span class="iw-badge" :class="{ global: prov.data.region === '海外' }">{{ prov.data.region }}</span>
            <span v-if="prov.hasPlan" class="iw-badge ok">{{ prov.planCount }} 套自建方案</span>
          </div>
        </div>
      </div>
      <p>{{ prov.summary }}</p>
      <div class="iw-prov-foot">
        <span>{{ prov.data.modelIds.length }} 款模型</span>
        <span>{{ priceRange(prov) }}</span>
      </div>
    </a>
  </div>
</template>
