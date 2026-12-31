/** Pure GPU x Model VRAM & Roofline Capacity Planner (framework-agnostic for unit testing). */

export type WeightPrecision = 'bf16' | 'fp8' | 'fp4'
export type KvPrecision = 'bf16' | 'fp8'

export interface PlannerGpu {
  id: string
  name: string
  vramGiB: number
  bandwidthTBs: number
  bf16Tflops: number | null
  fp8Tflops: number | null
  fp4Tflops: number | null
  hasNvlink: boolean
}

export interface PlannerModel {
  id: string
  name: string
  totalParamsB: number
  activeParamsB: number
  /** Baseline KV bytes per token in BF16 (2 bytes/elem) in KiB */
  kvPerTokenBf16KiB: number
  isMoe: boolean
  /** Optional measured weight GiB when running native precision */
  nativeWeightGiB?: number
  nativePrecision?: WeightPrecision
}

export interface PlannerInput {
  gpu: PlannerGpu
  gpuCount: number
  model: PlannerModel
  weightPrecision: WeightPrecision
  kvPrecision: KvPrecision
  seqLen: number
  concurrency: number
  overheadRatio?: number
}

export interface PlannerResult {
  totalVramGiB: number
  weightsGiB: number
  kvPerTokenKiB: number
  kvTotalGiB: number
  overheadGiB: number
  usedGiB: number
  freeGiB: number
  utilizationPct: number
  fits: boolean
  maxConcurrency: number
  maxSeqLenK: number
  peakTflopsPerGpu: number
  nativePrecisionSupported: boolean
  ridgePoint: number
  decodeAi: number
  regime: 'memory-bound' | 'compute-bound'
  estClusterTpsCeiling: number
  estUserTpsCeiling: number
  diagnostics: Array<{ tone: 'ok' | 'warn' | 'danger'; text: string; conceptId?: string }>
}

const WEIGHT_BYTES: Record<WeightPrecision, number> = {
  bf16: 2.0,
  fp8: 1.04, // 1 byte + block-scale metadata
  fp4: 0.56, // 0.5 byte + MXFP4/NVFP4 scale overhead
}

export function computeVramPlan(input: PlannerInput): PlannerResult {
  const { gpu, gpuCount, model, weightPrecision, kvPrecision, seqLen, concurrency } = input
  const overheadRatio = input.overheadRatio ?? 0.12
  const gpus = Math.max(1, Math.round(gpuCount))
  const totalVramGiB = gpus * gpu.vramGiB

  // Weight footprint in GiB (1e9 * bytes / 1024^3)
  let weightsGiB: number
  if (model.nativeWeightGiB && model.nativePrecision === weightPrecision) {
    weightsGiB = model.nativeWeightGiB
  } else {
    weightsGiB = (model.totalParamsB * 1e9 * WEIGHT_BYTES[weightPrecision]) / (1024 ** 3)
  }

  const kvScale = kvPrecision === 'fp8' ? 0.5 : 1.0
  const kvPerTokenKiB = model.kvPerTokenBf16KiB * kvScale
  const kvTotalGiB = (concurrency * seqLen * kvPerTokenKiB) / (1024 * 1024)
  const overheadGiB = totalVramGiB * overheadRatio
  const usedGiB = weightsGiB + kvTotalGiB + overheadGiB
  const freeGiB = totalVramGiB - usedGiB
  const fits = freeGiB >= 0
  const utilizationPct = totalVramGiB > 0 ? (usedGiB / totalVramGiB) * 100 : 100

  const availForKvGiB = Math.max(0, totalVramGiB - weightsGiB - overheadGiB)
  const oneSeqKvGiB = (seqLen * kvPerTokenKiB) / (1024 * 1024)
  const maxConcurrency = oneSeqKvGiB > 0 ? Math.floor(availForKvGiB / oneSeqKvGiB) : 0
  const maxSeqLenTokens = concurrency > 0 && kvPerTokenKiB > 0
    ? Math.floor((availForKvGiB * 1024 * 1024) / (concurrency * kvPerTokenKiB))
    : 0
  const maxSeqLenK = Math.floor(maxSeqLenTokens / 1024)

  // Roofline analysis for Decode step
  let nativePrecisionSupported = true
  let peakTflopsPerGpu = gpu.bf16Tflops || 300
  if (weightPrecision === 'fp4') {
    if (gpu.fp4Tflops) {
      peakTflopsPerGpu = gpu.fp4Tflops
    } else {
      nativePrecisionSupported = false
      peakTflopsPerGpu = gpu.fp8Tflops || gpu.bf16Tflops || 300
    }
  } else if (weightPrecision === 'fp8') {
    if (gpu.fp8Tflops) {
      peakTflopsPerGpu = gpu.fp8Tflops
    } else {
      nativePrecisionSupported = false
      peakTflopsPerGpu = gpu.bf16Tflops || 300
    }
  }

  const bwTBs = Math.max(0.2, gpu.bandwidthTBs || 1.0)
  const ridgePoint = peakTflopsPerGpu / bwTBs

  // Decode 1-step FLOPs across batch: ~2 * activeParams * batch
  // Decode 1-step bytes read: active weights (for MoE, scales up toward total weights as batch grows) + full active KV cache
  const moeWeightFraction = model.isMoe
    ? Math.min(1, (model.activeParamsB / Math.max(1, model.totalParamsB)) * Math.min(concurrency, 16) + 0.12)
    : 1
  const stepWeightReadGB = weightsGiB * 1.07374 * moeWeightFraction
  const stepKvReadGB = kvTotalGiB * 1.07374
  const stepBytesGB = Math.max(0.01, stepWeightReadGB + stepKvReadGB)
  const stepFlopsG = 2 * model.activeParamsB * concurrency
  const decodeAi = stepFlopsG / stepBytesGB
  const regime: 'memory-bound' | 'compute-bound' = decodeAi >= ridgePoint ? 'compute-bound' : 'memory-bound'

  // Conservative 72% hardware utilization ceiling (memory vs compute min)
  const effBwGBs = bwTBs * gpus * 1000 * 0.72
  const effComputeGflops = peakTflopsPerGpu * gpus * 1000 * 0.65
  const stepTimeMemSec = stepBytesGB / effBwGBs
  const stepTimeCompSec = stepFlopsG / effComputeGflops
  const stepTimeSec = Math.max(stepTimeMemSec, stepTimeCompSec, 1e-4)
  const estClusterTpsCeiling = concurrency / stepTimeSec
  const estUserTpsCeiling = 1 / stepTimeSec

  const diagnostics: PlannerResult['diagnostics'] = []
  if (!fits) {
    diagnostics.push({
      tone: 'danger',
      text: `显存溢出 ${Math.abs(freeGiB).toFixed(1)} GiB：建议增加卡数、降权重至 FP8/FP4、开启 FP8 KV Cache，或通过 HiCache 将冷前缀下沉至主机内存。`,
      conceptId: 'concept:hicache',
    })
  } else if (freeGiB < totalVramGiB * 0.08) {
    diagnostics.push({
      tone: 'warn',
      text: `剩余显存裕量偏紧（仅 ${freeGiB.toFixed(1)} GiB），突发长请求易触发抢占抖动；建议控制 max_running_requests 并关注 PagedAttention 水位。`,
      conceptId: 'concept:paged-attention',
    })
  } else {
    diagnostics.push({
      tone: 'ok',
      text: `显存充裕（余 ${freeGiB.toFixed(1)} GiB），当前上下文长度下理论最多可承载 ${maxConcurrency} 并发。`,
      conceptId: 'concept:kv-cache',
    })
  }

  if (!nativePrecisionSupported) {
    diagnostics.push({
      tone: 'warn',
      text: `${gpu.name} 不具备原生 ${weightPrecision.toUpperCase()} Tensor Core，仅可走反量化减带宽（W4A16/AWQ），峰值算力按更高精度档估算。`,
      conceptId: weightPrecision === 'fp4' ? 'concept:fp4' : 'concept:fp8',
    })
  }

  if (regime === 'memory-bound') {
    diagnostics.push({
      tone: 'ok',
      text: `Decode 算术强度（${decodeAi.toFixed(1)} FLOP/B）低于 Roofline 拐点（${ridgePoint.toFixed(0)} FLOP/B），处于显存带宽受限区：提高并发 Batch 或开启投机解码（MTP/EAGLE）收益最大。`,
      conceptId: 'concept:roofline-model',
    })
  } else {
    diagnostics.push({
      tone: 'warn',
      text: `Decode 算术强度（${decodeAi.toFixed(1)} FLOP/B）已触达 Roofline 算力顶棚（${ridgePoint.toFixed(0)} FLOP/B）：继续盲目加并发或开投机解码会拉高 TPOT，建议考虑 PD 分离或扩容节点。`,
      conceptId: 'concept:pd',
    })
  }

  if (gpus >= 4 && !gpu.hasNvlink) {
    diagnostics.push({
      tone: 'warn',
      text: `${gpu.name} 无卡间 NVLink，${gpus} 卡部署强烈建议优先走 DP 独立副本或小 TP，避免 8 卡 TP AllReduce 拖垮延迟。`,
      conceptId: 'concept:nvlink',
    })
  }

  return {
    totalVramGiB,
    weightsGiB,
    kvPerTokenKiB,
    kvTotalGiB,
    overheadGiB,
    usedGiB,
    freeGiB,
    utilizationPct,
    fits,
    maxConcurrency,
    maxSeqLenK,
    peakTflopsPerGpu,
    nativePrecisionSupported,
    ridgePoint,
    decodeAi,
    regime,
    estClusterTpsCeiling,
    estUserTpsCeiling,
    diagnostics,
  }
}

/**
 * Compute the upper-right Pareto frontier where both X (tok/s/user) and Y (tok/s/GPU)
 * are higher-is-better. Returned points are sorted left-to-right (ascending X, descending Y).
 */
export function computeParetoFrontier<T extends { x: number; y: number }>(points: T[]): T[] {
  const valid = points.filter((p) => Number.isFinite(p.x) && Number.isFinite(p.y) && p.x > 0 && p.y > 0)
  if (!valid.length) return []
  const sorted = [...valid].sort((a, b) => (b.x - a.x) || (b.y - a.y))
  const frontier: T[] = []
  let bestY = -Infinity
  let prevX = NaN
  for (const pt of sorted) {
    if (pt.y > bestY + 1e-9) {
      frontier.push(pt)
      bestY = pt.y
      prevX = pt.x
    } else if (Math.abs(pt.x - prevX) <= 1e-9 && Math.abs(pt.y - bestY) <= 1e-9) {
      frontier.push(pt)
    }
  }
  return frontier.reverse()
}

export interface ParsedHfModel extends PlannerModel {
  tag: string
  attentionKind: 'MLA' | 'GQA' | 'MHA'
  layers: number
  maxContextK: number | null
}

/**
 * Parse a HuggingFace Transformers `config.json` into VRAM/Roofline planner parameters.
 * Supports Dense MHA/GQA (Llama, Qwen, Mistral), MoE (Mixtral, Qwen-MoE), and MLA+MoE (DeepSeek-V2/V3/R1).
 */
export function parseHfConfigJson(jsonText: string): { ok: true; model: ParsedHfModel } | { ok: false; error: string } {
  let cfg: Record<string, any>
  try {
    cfg = JSON.parse(jsonText)
  } catch (err: any) {
    return { ok: false, error: `JSON 语法无效：${err?.message || '请检查括号与逗号'}` }
  }
  if (!cfg || typeof cfg !== 'object' || Array.isArray(cfg)) {
    return { ok: false, error: '顶层结构必须是 JSON 对象（标准的 HuggingFace config.json）' }
  }

  // Unwrap multimodal text_config if present (e.g. Gemma3 / Qwen2.5-VL / Llama-4)
  const textCfg = cfg.text_config && typeof cfg.text_config === 'object' ? { ...cfg, ...cfg.text_config } : cfg

  const H = Number(textCfg.hidden_size)
  const L = Number(textCfg.num_hidden_layers)
  const numHeads = Number(textCfg.num_attention_heads)
  if (!Number.isFinite(H) || H <= 0 || !Number.isFinite(L) || L <= 0 || !Number.isFinite(numHeads) || numHeads <= 0) {
    return { ok: false, error: '缺少必要字段：hidden_size、num_hidden_layers 或 num_attention_heads' }
  }

  const numKvHeads = Number(textCfg.num_key_value_heads) > 0 ? Number(textCfg.num_key_value_heads) : numHeads
  const headDim = Number(textCfg.head_dim) > 0 ? Number(textCfg.head_dim) : H / numHeads
  const inter = Number(textCfg.intermediate_size) > 0 ? Number(textCfg.intermediate_size) : H * 4
  const vocab = Number(textCfg.vocab_size) > 0 ? Number(textCfg.vocab_size) : 128256
  const tieEmbed = Boolean(textCfg.tie_word_embeddings)

  const kvLoraRank = Number(textCfg.kv_lora_rank) || 0
  const isMla = kvLoraRank > 0
  const attentionKind: 'MLA' | 'GQA' | 'MHA' = isMla ? 'MLA' : (numKvHeads < numHeads ? 'GQA' : 'MHA')

  let attnParamsPerLayer = 0
  let kvPerTokenBf16KiB = 0
  if (isMla) {
    const qLoraRank = Number(textCfg.q_lora_rank) || 0
    const qkNope = Number(textCfg.qk_nope_head_dim) || 128
    const qkRope = Number(textCfg.qk_rope_head_dim) || 64
    const vHead = Number(textCfg.v_head_dim) || qkNope
    const qParams = qLoraRank > 0
      ? H * qLoraRank + qLoraRank * numHeads * (qkNope + qkRope)
      : H * numHeads * (qkNope + qkRope)
    const kvParams = H * (kvLoraRank + qkRope) + kvLoraRank * numHeads * (qkNope + vHead)
    const oParams = numHeads * vHead * H
    attnParamsPerLayer = qParams + kvParams + oParams
    // Compressed latent c_KV + decoupled RoPE key k_R stored in BF16 (2 bytes/elem)
    kvPerTokenBf16KiB = (L * (kvLoraRank + qkRope) * 2) / 1024
  } else {
    const qOut = numHeads * headDim
    const kvOut = numKvHeads * headDim
    attnParamsPerLayer = H * qOut + 2 * H * kvOut + qOut * H
    kvPerTokenBf16KiB = (L * 2 * numKvHeads * headDim * 2) / 1024
  }

  const routedExperts = Number(textCfg.n_routed_experts ?? textCfg.num_local_experts ?? textCfg.num_experts) || 0
  const isMoe = routedExperts > 1
  const denseLayers = isMoe ? Math.min(L, Math.max(0, Number(textCfg.first_k_dense_replace) || 0)) : L
  const moeLayers = L - denseLayers

  const denseMlpPerLayer = 3 * H * inter
  let moeMlpTotalPerLayer = 0
  let moeMlpActivePerLayer = 0
  if (isMoe) {
    const activeRouted = Math.max(1, Number(textCfg.num_experts_per_tok) || 2)
    const moeInter = Number(textCfg.moe_intermediate_size) > 0 ? Number(textCfg.moe_intermediate_size) : inter
    const sharedExperts = Number(textCfg.n_shared_experts) || 0
    const sharedInter = Number(textCfg.shared_expert_intermediate_size) || (sharedExperts * moeInter)
    const oneExpert = 3 * H * moeInter
    const sharedParams = sharedInter > 0 ? 3 * H * sharedInter : 0
    const routerParams = H * routedExperts
    moeMlpTotalPerLayer = routedExperts * oneExpert + sharedParams + routerParams
    moeMlpActivePerLayer = activeRouted * oneExpert + sharedParams + routerParams
  }

  const embedAndHead = vocab * H * (tieEmbed ? 1 : 2)
  const totalParams = embedAndHead + L * attnParamsPerLayer + denseLayers * denseMlpPerLayer + moeLayers * moeMlpTotalPerLayer
  const activeParams = embedAndHead + L * attnParamsPerLayer + denseLayers * denseMlpPerLayer + moeLayers * moeMlpActivePerLayer

  const totalParamsB = Math.max(0.1, Number((totalParams / 1e9).toFixed(1)))
  const activeParamsB = Math.max(0.1, Number((activeParams / 1e9).toFixed(1)))
  const kvKiB = Math.max(0.5, Number(kvPerTokenBf16KiB.toFixed(1)))

  const archName = Array.isArray(cfg.architectures) && cfg.architectures[0]
    ? String(cfg.architectures[0]).replace(/ForCausalLM$/i, '')
    : (textCfg.model_type ? String(textCfg.model_type) : 'Custom')
  const name = `${archName} (${totalParamsB}B${isMoe ? ` / A${activeParamsB}B` : ''})`
  const maxPos = Number(textCfg.max_position_embeddings) || 0
  const maxContextK = maxPos >= 1024 ? Math.round(maxPos / 1024) : null
  const tag = isMoe
    ? `${L}L · ${attentionKind} · ${routedExperts}E MoE · KV ${kvKiB} KiB/tok (BF16)`
    : `${L}L · ${attentionKind} (${numHeads}Q/${numKvHeads}KV) · KV ${kvKiB} KiB/tok (BF16)`

  return {
    ok: true,
    model: {
      id: 'custom:hf-config',
      name,
      totalParamsB,
      activeParamsB,
      kvPerTokenBf16KiB: kvKiB,
      isMoe,
      tag,
      attentionKind,
      layers: L,
      maxContextK,
    },
  }
}
