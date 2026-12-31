<script setup lang="ts">
import { computed } from 'vue'
import { getNode, iconUrl, planHardware } from '../data'

const props = defineProps<{ id: string }>()
const plan = computed(() => getNode(props.id))
const hw = computed(() => (plan.value ? planHardware(plan.value) : null))
const cfg = computed(() => plan.value?.data?.config || {})

const routerSummary = computed(() => {
  const r = cfg.value.router
  if (!r) return cfg.value.scheduling ? `内置调度：${typeof cfg.value.scheduling === 'string' ? cfg.value.scheduling : (cfg.value.scheduling.schedule_policy || '默认')}` : '直连引擎入口'
  if (typeof r === 'string') return r
  const parts: string[] = []
  if (r.policy) parts.push(`policy: ${r.policy}`)
  if (r.dp_aware) parts.push('dp_aware')
  if (r.decode_policy) parts.push(`decode: ${r.decode_policy}`)
  if (r.balanced_by) parts.push(`balance: ${r.balanced_by}`)
  if (r.affinity_balanced_by) parts.push(`balance: ${r.affinity_balanced_by}`)
  return parts.join(' · ') || 'Router'
})

interface PodGroup {
  label: string
  role: 'prefill' | 'decode' | 'mixed'
  gpus: number
  meta: string
}

const pods = computed<PodGroup[]>(() => {
  const p = plan.value
  if (!p) return []
  const par = cfg.value.parallelism || {}
  const totalGpus = p.data.nodes * p.data.gpus_per_node

  // 1. PD Disaggregated topology
  if (p.data.route === 'pd' && par.prefill && par.decode) {
    const pInst = Number(par.prefill.instances || 1)
    const pTp = Number(par.prefill.tp || 4)
    const dTp = Number(par.decode.tp || (totalGpus - pInst * pTp))
    const pMeta = [
      `TP${pTp}`,
      par.prefill.attn_dp ? `DP${par.prefill.attn_dp}` : '',
      par.prefill.ep ? `EP${par.prefill.ep}` : '',
    ].filter(Boolean).join(' · ')
    const dMeta = [
      `TP${dTp}`,
      par.decode.attn_dp ? `DP${par.decode.attn_dp}` : '',
      par.decode.ep ? `EP${par.decode.ep}` : '',
    ].filter(Boolean).join(' · ')

    const out: PodGroup[] = []
    for (let i = 0; i < pInst; i++) {
      out.push({ label: pInst > 1 ? `Prefill #${i + 1}` : 'Prefill 实例', role: 'prefill', gpus: pTp, meta: pMeta })
    }
    out.push({ label: 'Decode 实例', role: 'decode', gpus: dTp, meta: dMeta })
    return out
  }

  // 2. Multi-worker mixed pods (e.g. 4 x (TP2 + DP2))
  if (Number(par.workers) > 1) {
    const w = Number(par.workers)
    const per = Math.max(1, Math.floor(totalGpus / w))
    const meta = [
      par.tp ? `TP${par.tp}` : '',
      par.dp ? `DP${par.dp}` : '',
      par.ep ? `EP${par.ep}` : '',
    ].filter(Boolean).join(' + ')
    return Array.from({ length: w }, (_, i) => ({
      label: `Worker #${i + 1}`,
      role: 'mixed' as const,
      gpus: per,
      meta: meta || p.data.layout,
    }))
  }

  // 3. Unified rack topology (e.g. TP8 + CP8)
  const meta = [
    par.tp ? `TP${par.tp}` : '',
    par.attn_cp_size ? `CP${par.attn_cp_size}` : '',
    par.ep ? `EP${par.ep}` : '',
  ].filter(Boolean).join(' + ') || p.data.layout
  return [{ label: `${p.data.nodes === 1 ? '单机' : `${p.data.nodes} 机`}统一集群`, role: 'mixed', gpus: totalGpus, meta }]
})

const isPd = computed(() => plan.value?.data?.route === 'pd')
const prefillPods = computed(() => pods.value.filter((x) => x.role === 'prefill'))
const decodePods = computed(() => pods.value.filter((x) => x.role === 'decode'))

const storageChips = computed<string[]>(() => {
  const c = cfg.value.cache || {}
  const chips: string[] = []
  if (hw.value) {
    const totalGpus = (plan.value?.data.nodes || 1) * (plan.value?.data.gpus_per_node || 8)
    chips.push(`L1 显存：${totalGpus} × ${hw.value.data.memory}`)
  }
  const ratio = c.hicache_ratio ?? c.prefill_hicache_ratio
  if (ratio) chips.push(`L2 HiCache：${ratio}×`)
  if (c.ram_segment_gib) chips.push(`L2 RAM：${c.ram_segment_gib} GiB/卡`)
  if (c.owner_0_ram_gib) {
    const totalRam = Number(c.owner_0_ram_gib) + Number(c.owner_1_ram_gib || 0)
    chips.push(`L3 DRAM：${totalRam} GiB`)
  }
  if (c.total_ssd_tib) chips.push(`L3 SSD：${c.total_ssd_tib} TiB`)
  else if (c.ssd_per_rank_gib) chips.push(`L3 SSD：${c.ssd_per_rank_gib} GiB/卡`)
  const backend = c.hicache_storage_backend || c.storage_backend
  if (backend) chips.push(`后端：${backend}`)
  return chips
})

const kernelChips = computed<string[]>(() => {
  const k = cfg.value.kernels || {}
  const par = cfg.value.parallelism || {}
  const chips: string[] = []
  if (cfg.value.engine) chips.push(String(cfg.value.engine).split(' ')[0])
  if (par.attention_backend) chips.push(String(par.attention_backend))
  if (k.moe_a2a_backend) chips.push(`MoE: ${k.moe_a2a_backend}`)
  if (k.moe_runner_backend) chips.push(`MoE: ${k.moe_runner_backend}`)
  if (k.dsa_decode_backend) chips.push(`DSA: ${k.dsa_decode_backend}`)
  if (k.cuda_mxfp4_decode_moe) chips.push('MXFP4 Decode MoE')
  if (k.speculative_algorithm) {
    const step = k.speculative_dspark_block_size || k.speculative_num_steps
    chips.push(`投机：${k.speculative_algorithm}${step ? ` (×${step})` : ''}`)
  }
  if (k.patch) chips.push(`补丁：${k.patch}`)
  return chips
})
</script>

<template>
  <section v-if="plan" class="iw-topo-card" aria-label="集群配装拓扑">
    <div class="iw-topo-head">
      <div class="iw-topo-title">
        <img v-if="hw" :src="iconUrl(hw.icon)" width="18" height="18" alt="" />
        <strong>部署配装拓扑</strong>
        <span class="iw-topo-layout iw-mono">{{ plan.data.layout }}</span>
      </div>
      <div class="iw-topo-router iw-mono">
        <span class="iw-topo-router-lbl">Router</span>
        <span>{{ routerSummary }}</span>
      </div>
    </div>

    <!-- PD Disaggregated Visual -->
    <div v-if="isPd && prefillPods.length && decodePods.length" class="iw-topo-pd-stage">
      <div class="iw-topo-side">
        <div v-for="pod in prefillPods" :key="pod.label" class="iw-topo-pod is-prefill">
          <div class="iw-topo-pod-head">
            <strong>{{ pod.label }}</strong>
            <span class="iw-mono">{{ pod.meta }}</span>
          </div>
          <div class="iw-topo-gpus">
            <span v-for="g in pod.gpus" :key="g" class="iw-gpu-slot is-prefill">P{{ g - 1 }}</span>
          </div>
        </div>
      </div>

      <div class="iw-topo-link-arrow">
        <span class="iw-topo-arrow-badge">{{ cfg.transport || 'KV Cache 传输' }}</span>
        <div class="iw-topo-arrow-line">
          <i></i>
          <span>KV ▶</span>
        </div>
      </div>

      <div class="iw-topo-side">
        <div v-for="pod in decodePods" :key="pod.label" class="iw-topo-pod is-decode">
          <div class="iw-topo-pod-head">
            <strong>{{ pod.label }}</strong>
            <span class="iw-mono">{{ pod.meta }}</span>
          </div>
          <div class="iw-topo-gpus">
            <span v-for="g in pod.gpus" :key="g" class="iw-gpu-slot is-decode">D{{ g - 1 }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Mixed / Unified Rack Visual -->
    <div v-else class="iw-topo-grid" :style="{ '--cols': Math.min(4, pods.length) }">
      <div v-for="pod in pods" :key="pod.label" class="iw-topo-pod is-mixed">
        <div class="iw-topo-pod-head">
          <strong>{{ pod.label }}</strong>
          <span class="iw-mono">{{ pod.meta }}</span>
        </div>
        <div class="iw-topo-gpus">
          <span v-for="g in pod.gpus" :key="g" class="iw-gpu-slot is-mixed">G{{ g - 1 }}</span>
        </div>
      </div>
    </div>

    <!-- Bottom Storage & Kernels Strip -->
    <div class="iw-topo-foot">
      <div v-if="storageChips.length" class="iw-topo-strip">
        <span class="iw-topo-strip-lbl">存储层级</span>
        <span v-for="s in storageChips" :key="s" class="iw-topo-chip">{{ s }}</span>
      </div>
      <div v-if="kernelChips.length" class="iw-topo-strip">
        <span class="iw-topo-strip-lbl">引擎算子</span>
        <span v-for="k in kernelChips" :key="k" class="iw-topo-chip is-accent">{{ k }}</span>
      </div>
    </div>
  </section>
</template>
