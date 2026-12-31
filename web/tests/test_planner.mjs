import assert from 'node:assert/strict'
import { describe, it } from 'node:test'
import { computeParetoFrontier, computeVramPlan, parseHfConfigJson } from '../site/.vitepress/theme/planner.ts'

describe('VRAM & Roofline Capacity Planner', () => {
  const b300 = {
    id: 'hardware:b300',
    name: 'B300 SXM6',
    vramGiB: 268,
    bandwidthTBs: 6.96,
    bf16Tflops: 1766,
    fp8Tflops: 3459,
    fp4Tflops: 7317,
    hasNvlink: true,
  }

  const rtx5090 = {
    id: 'hardware:rtx5090',
    name: 'RTX 5090',
    vramGiB: 32,
    bandwidthTBs: 1.57,
    bf16Tflops: 225,
    fp8Tflops: 659,
    fp4Tflops: null,
    hasNvlink: false,
  }

  const llama70b = {
    id: 'preset:llama-70b',
    name: 'Llama-3.3 70B',
    totalParamsB: 70,
    activeParamsB: 70,
    kvPerTokenBf16KiB: 320,
    isMoe: false,
  }

  it('fits 70B FP8 on 8x B300 cleanly and identifies memory-bound low-batch Decode', () => {
    const res = computeVramPlan({
      gpu: b300,
      gpuCount: 8,
      model: llama70b,
      weightPrecision: 'fp8',
      kvPrecision: 'fp8',
      seqLen: 32 * 1024,
      concurrency: 16,
    })

    assert.equal(res.totalVramGiB, 2144)
    assert.equal(res.fits, true)
    assert.equal(res.nativePrecisionSupported, true)
    assert.equal(res.kvPerTokenKiB, 160) // FP8 halves BF16 320 KiB
    assert.equal(res.regime, 'memory-bound')
    assert.ok(res.ridgePoint > 450 && res.ridgePoint < 550)
    assert.ok(res.maxConcurrency > 100)
    assert.ok(res.estClusterTpsCeiling > 0)
  })

  it('flags OOM, non-native precision fallback, and missing NVLink warnings cleanly', () => {
    const res = computeVramPlan({
      gpu: rtx5090,
      gpuCount: 4,
      model: llama70b,
      weightPrecision: 'bf16',
      kvPrecision: 'bf16',
      seqLen: 32 * 1024,
      concurrency: 32,
    })

    // 70B BF16 (~130 GiB weights) + 320 GiB KV > 128 GiB total VRAM on 4x RTX 5090
    assert.equal(res.fits, false)
    assert.ok(res.freeGiB < 0)
    assert.ok(res.diagnostics.some((d) => d.tone === 'danger' && d.text.includes('显存溢出')))
    assert.ok(res.diagnostics.some((d) => d.conceptId === 'concept:nvlink'))
  })

  it('detects non-native FP4 support on Hopper/non-FP4 GPU', () => {
    const h200 = {
      id: 'hardware:h200',
      name: 'H200 SXM',
      vramGiB: 141,
      bandwidthTBs: 4.8,
      bf16Tflops: 989,
      fp8Tflops: 1979,
      fp4Tflops: null,
      hasNvlink: true,
    }
    const res = computeVramPlan({
      gpu: h200,
      gpuCount: 8,
      model: llama70b,
      weightPrecision: 'fp4',
      kvPrecision: 'fp8',
      seqLen: 16 * 1024,
      concurrency: 64,
    })
    assert.equal(res.nativePrecisionSupported, false)
    assert.equal(res.peakTflopsPerGpu, 1979)
    assert.ok(res.diagnostics.some((d) => d.conceptId === 'concept:fp4'))
  })
})

describe('Pareto Frontier & HuggingFace config.json Parser', () => {
  it('computes the exact upper-right Pareto frontier and filters dominated runs', () => {
    const pts = [
      { id: 'h200-base', x: 50, y: 1196 },
      { id: 'h200-tuned', x: 51, y: 1499 },
      { id: 'b200-fp4', x: 50, y: 7343 },
      { id: 'dominated-slow', x: 40, y: 1000 },
      { id: 'ultra-fast', x: 95, y: 800 },
    ]
    const frontier = computeParetoFrontier(pts)
    assert.deepEqual(
      frontier.map((p) => p.id),
      ['b200-fp4', 'h200-tuned', 'ultra-fast']
    )
  })

  it('accurately parses DeepSeek-R1 MLA + MoE config.json', () => {
    const cfg = JSON.stringify({
      architectures: ['DeepseekV3ForCausalLM'],
      hidden_size: 7168,
      num_hidden_layers: 61,
      first_k_dense_replace: 3,
      num_attention_heads: 128,
      q_lora_rank: 1536,
      kv_lora_rank: 512,
      qk_nope_head_dim: 128,
      qk_rope_head_dim: 64,
      v_head_dim: 128,
      intermediate_size: 18432,
      moe_intermediate_size: 2048,
      n_routed_experts: 256,
      n_shared_experts: 1,
      num_experts_per_tok: 8,
      vocab_size: 129280,
      max_position_embeddings: 163840,
    })
    const res = parseHfConfigJson(cfg)
    assert.equal(res.ok, true)
    assert.equal(res.model.attentionKind, 'MLA')
    assert.equal(res.model.isMoe, true)
    assert.ok(res.model.totalParamsB > 665 && res.model.totalParamsB < 678)
    assert.ok(res.model.activeParamsB > 35 && res.model.activeParamsB < 40)
    assert.equal(res.model.kvPerTokenBf16KiB, 68.6)
  })

  it('accurately parses Llama-3.3 70B Dense GQA config.json and rejects invalid JSON', () => {
    const cfg = JSON.stringify({
      architectures: ['LlamaForCausalLM'],
      hidden_size: 8192,
      num_hidden_layers: 80,
      num_attention_heads: 64,
      num_key_value_heads: 8,
      intermediate_size: 28672,
      vocab_size: 128256,
      max_position_embeddings: 131072,
    })
    const res = parseHfConfigJson(cfg)
    assert.equal(res.ok, true)
    assert.equal(res.model.attentionKind, 'GQA')
    assert.equal(res.model.isMoe, false)
    assert.ok(res.model.totalParamsB > 69 && res.model.totalParamsB < 72)
    assert.equal(res.model.kvPerTokenBf16KiB, 320)

    const bad = parseHfConfigJson('{not-json')
    assert.equal(bad.ok, false)
    const missing = parseHfConfigJson('{"model_type":"llama"}')
    assert.equal(missing.ok, false)
  })
})
