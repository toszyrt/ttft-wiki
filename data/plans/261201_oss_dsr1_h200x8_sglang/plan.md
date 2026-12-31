---
{
  "id": "261201_oss_dsr1_h200x8_sglang",
  "short_name": "DeepSeek-R1 8×H200 SXM · SGLang FP8 (InferenceX)",
  "owner": "SemiAnalysis InferenceX",
  "model": "deepseek/deepseek-r1",
  "hardware": "h200",
  "nodes": 1,
  "gpus_per_node": 8,
  "route": "tp8_ep8",
  "name": "单机 8×H200 FP8 公开基准",
  "layout": "TP8 + EP8 (DP Attention)",
  "date": "2026-12-01",
  "source": "https://github.com/SemiAnalysisAI/InferenceX",
  "manifests": [
    {
      "name": "SemiAnalysis InferenceX 开源仓库 (Apache-2.0)",
      "url": "https://github.com/SemiAnalysisAI/InferenceX"
    },
    {
      "name": "SGLang DeepSeek-R1 官方部署指南",
      "url": "https://docs.sglang.ai/references/deepseek.html"
    }
  ],
  "category": "plan/featured",
  "order": 5,
  "route_label": "公开基准 (FP8)",
  "runs": [
    {
      "id": "infx-h200-50tps",
      "label": "InferenceX 基线 (50 tok/s/user)",
      "dataset": "inferencex-8k1k",
      "protocol": "inferencex-50tps",
      "harness": "inferencex",
      "concurrency": 192,
      "input_tps": 76544,
      "cache_hit_rate": 0,
      "output_tps": 9568,
      "ttft_p95_ms": 1800,
      "tpot_p95_ms": 20.0,
      "latency_name": "TPOT (50 tok/s/user)",
      "latency_ms": 20.0,
      "window": "8K/1K @ 50 tok/s/user",
      "demo": false,
      "acceptance": "引自 SemiAnalysis InferenceX 公开实测（1,196 tok/s/GPU × 8，Apache-2.0）",
      "source": "https://github.com/SemiAnalysisAI/InferenceX"
    },
    {
      "id": "infx-h200-opt",
      "label": "InferenceX 优化档 (~51 tok/s/user)",
      "dataset": "inferencex-8k1k",
      "protocol": "inferencex-50tps",
      "harness": "inferencex",
      "concurrency": 235,
      "input_tps": 95936,
      "cache_hit_rate": 0,
      "output_tps": 11992,
      "ttft_p95_ms": 2100,
      "tpot_p95_ms": 19.6,
      "latency_name": "TPOT (~51 tok/s/user)",
      "latency_ms": 19.6,
      "window": "8K/1K @ ~51 tok/s/user",
      "demo": false,
      "acceptance": "引自 SemiAnalysis InferenceX 公开优化档（1,499 tok/s/GPU × 8，Apache-2.0）",
      "source": "https://github.com/SemiAnalysisAI/InferenceX"
    }
  ],
  "config": {
    "engine": "SGLang (upstream FP8 + FlashMLA)",
    "parallelism": {
      "tp": 8,
      "ep": 8,
      "dp_attention": true,
      "attention_backend": "FlashMLA / FA3"
    },
    "kernels": {
      "weight_dtype": "fp8_e4m3 (block-wise 128x128)",
      "moe_a2a_backend": "DeepEP",
      "speculative_algorithm": "MTP (optional)"
    },
    "cache": {
      "kv_cache_dtype": "fp8_e4m3",
      "prefix_caching": "RadixAttention"
    },
    "scheduling": "chunked-prefill + continuous-batching"
  }
}
---

# DeepSeek-R1 8×H200 SXM · SGLang FP8 (InferenceX)

单台 8 卡 H200（1,128 GB HBM3e）在原生 Block-wise FP8 下部署满血 671B DeepSeek-R1 的开源标准参考配方。数据引自 SemiAnalysis InferenceX（Apache-2.0）8K/1K 公开基准。

## 核心工程要点

1. **单机装下满血 671B FP8**：原生权重约 638 GiB，8×H200 141 GB 总显存 1,128 GB，扣除权重与系统开销后仍余约 350+ GiB 用于 MLA 潜变量 KV Cache。
2. **Hopper 时代性价比基线**：在 50 tok/s/user 流畅交互约束下，单卡可持续输出 **1,196–1,499 tok/s/GPU**（整机 9.6k–12.0k tok/s），依托 FlashMLA + DeepEP 充分吃满 4.8 TB/s HBM3e 带宽。
3. **跨代对照价值**：本配方与 B200 FP4 配方使用完全一致的 InferenceX 8K/1K @ 50 tok/s/user 评测三元组，可在「帕累托前沿」与「并排对比」视图中直接量化 Hopper → Blackwell 代际收益。
