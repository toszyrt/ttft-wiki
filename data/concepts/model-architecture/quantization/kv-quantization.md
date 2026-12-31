---
status: Verified
category: concept/model-architecture/quantization
categories: ["concept/cache-perf/kv-caching"]
title_zh: "KV Cache 量化"
short_title: "KV Quant"
aliases: ["KV Quantization", "KV Cache 量化", "FP8 KV Cache", "FP8 KV", "INT8 KV Cache"]
requires:
  - { id: "kv-cache", note: "针对缓存的 Key / Value 张量做低比特压缩存储" }
synergies:
  - { id: "context-window", note: "显著放宽 128K–1M 超长上下文下的并发显存天花板" }
  - { id: "vram-capacity", note: "把原本属于 KV 的显存省出来换取更大批处理规模" }
---
# KV Cache Quantization

KV Cache 量化将存储在显存中的历史 Key/Value 状态从 BF16/FP16 压缩至 FP8（如 E4M3）或 INT8/INT4，直接将同等显存下的最大并发批大小或上下文长度翻倍，同时减半 Decode 注意力访存量。

## 收益与精度边界

- **显存容量翻倍**：FP8 E4M3 KV Cache 相比 BF16 节省 50% 显存，对 128K–1M 长上下文与多轮 Agent 会话收益极高。
- **反量化开销**：在 Hopper / Blackwell 上结合 FlashInfer / FlashMLA 原生 FP8 Attention 核函数几乎零额外耗时；对部分敏感模型（如某些混合线性注意力架构）需结合实测决定保留 BF16 或启用逐头/逐块缩放因子。

## 参考资料

- [vLLM Documentation — Quantized KV Cache](https://docs.vllm.ai/en/latest/features/quantization/quantized_kvcache.html)
