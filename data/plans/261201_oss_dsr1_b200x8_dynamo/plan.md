---
{
  "id": "261201_oss_dsr1_b200x8_dynamo",
  "short_name": "DeepSeek-R1 8×B200 SXM · Dynamo SGLang FP4 (InferenceX)",
  "owner": "SemiAnalysis InferenceX",
  "model": "deepseek/deepseek-r1",
  "hardware": "b200",
  "nodes": 1,
  "gpus_per_node": 8,
  "route": "pd",
  "name": "单机 8×B200 FP4 公开基准",
  "layout": "1×P4 + 1×D4 (FP4)",
  "date": "2026-12-01",
  "source": "https://github.com/SemiAnalysisAI/InferenceX",
  "manifests": [
    {
      "name": "SemiAnalysis InferenceX 开源仓库 (Apache-2.0)",
      "url": "https://github.com/SemiAnalysisAI/InferenceX"
    },
    {
      "name": "NVIDIA Dynamo 开源仓库 (Apache-2.0)",
      "url": "https://github.com/ai-dynamo/dynamo"
    }
  ],
  "category": "plan/featured",
  "order": 6,
  "route_label": "公开基准 (FP4)",
  "runs": [
    {
      "id": "infx-b200-50tps",
      "label": "InferenceX Blackwell FP4 (50 tok/s/user)",
      "dataset": "inferencex-8k1k",
      "protocol": "inferencex-50tps",
      "harness": "inferencex",
      "concurrency": 1175,
      "input_tps": 469952,
      "cache_hit_rate": 0,
      "output_tps": 58744,
      "ttft_p95_ms": 1400,
      "tpot_p95_ms": 20.0,
      "latency_name": "TPOT (50 tok/s/user)",
      "latency_ms": 20.0,
      "window": "8K/1K @ 50 tok/s/user",
      "demo": false,
      "acceptance": "引自 SemiAnalysis InferenceX 公开实测（7,343 tok/s/GPU × 8，Apache-2.0）",
      "source": "https://github.com/SemiAnalysisAI/InferenceX"
    }
  ],
  "config": {
    "engine": "NVIDIA Dynamo + SGLang (Blackwell NVFP4)",
    "parallelism": {
      "prefill": {
        "instances": 1,
        "tp": 4,
        "attn_dp": 4,
        "ep": 4
      },
      "decode": {
        "tp": 4,
        "attn_dp": 4,
        "ep": 4
      }
    },
    "kernels": {
      "weight_dtype": "nvfp4 (Blackwell native FP4)",
      "attention_backend": "trtllm_mla / FlashMLA",
      "moe_a2a_backend": "DeepEP + NVLink 5.0",
      "speculative_algorithm": "MTP"
    },
    "cache": {
      "kv_cache_dtype": "fp8_e4m3",
      "prefix_caching": "Dynamo KV-Event Radix"
    },
    "transport": "NVLink 5.0 (1.8 TB/s 双向)",
    "router": {
      "policy": "kv_event_aware",
      "dp_aware": true
    }
  }
}
---

# DeepSeek-R1 8×B200 SXM · Dynamo SGLang FP4 (InferenceX)

单台 8 卡 B200（1,440 GB HBM3e + NVLink 5.0）借助原生 NVFP4 算力与 Dynamo + SGLang 协同栈部署 671B DeepSeek-R1 的开源旗舰参考配方。数据引自 SemiAnalysis InferenceX（Apache-2.0）公开基准。

## 核心工程要点

1. **NVFP4 释放 5× 单卡吞吐跃迁**：在同等 50 tok/s/user 交互速度与 8K/1K 负载下，B200 FP4 达到 **7,343 tok/s/GPU**（整机约 58.7k tok/s），相比 H200 FP8（1,196–1,499 tok/s/GPU）实现代际飞跃。
2. **8 TB/s 带宽 + 1.8 TB/s NVLink 5.0**：FP4 将 671B 权重压缩至约 360 GiB，腾出超 1 TB 显存池承载千级并发，同时 NVLink 5.0 显著压缩 256 专家 EP All-to-All 通信尾延迟。
3. **开源可直接复现**：纯开源上游镜像与公开基准口径，可直接作为 TTFT.WIKI 的默认实测配方模板，并与 8×H200 方案同口径并排对比。
