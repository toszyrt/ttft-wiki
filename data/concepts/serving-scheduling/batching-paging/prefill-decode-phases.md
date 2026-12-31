---
status: Verified
category: concept/serving-scheduling/batching-paging
categories: ["concept/cache-perf/perf-profiling"]
title_zh: "预填充与解码"
short_title: "Prefill/Decode"
aliases: ["Prefill", "Decode", "Prefill 阶段", "Decode 阶段", "预填充", "自回归解码"]
synergies:
  - { id: "roofline-model", note: "Prefill 落在算力受限区，Decode 落在显存带宽受限区" }
  - { id: "ttft-tpot", note: "Prefill 决定 TTFT，Decode 决定 TPOT/ITL" }
  - { id: "pd", note: "两阶段算存比差异巨大是 PD 分离架构的根本动机" }
---
# Prefill / Decode

大语言模型自回归推理天然分为两个性能特征截然相反的阶段：Prefill 阶段并行计算完整提示词（算力受限），Decode 阶段逐 token 串行生成（显存带宽受限）。

## 两阶段特征对照

| 维度 | Prefill（预填充） | Decode（解码生成） |
| --- | --- | --- |
| 计算形式 | 全提示词并行 GEMM（高 Batch Token 数） | 每请求每次仅 1 个 token（GEMV / 小 $M$ GEMM） |
| 算术强度 | 高（**Compute-Bound**） | 低（**Memory-Bandwidth-Bound**） |
| 主导延迟指标 | **TTFT**（首字延迟） | **TPOT / ITL**（逐字延迟） |
| 典型优化手段 | Chunked Prefill、Prefix Caching、FP8/FP4 | Continuous Batching、KV 量化、投机解码、PD 分离 |

## 参考资料

- [BentoML LLM Inference Handbook](https://bentoml.com/llm/getting-started/llm-inference-basics)
- [Efficiently Scaling Transformer Inference (Pope et al., arXiv:2211.05102)](https://arxiv.org/abs/2211.05102)
- [NVIDIA Technical Blog — LLM Inference Benchmarking: Fundamental Concepts](https://developer.nvidia.com/blog/llm-inference-benchmarking-fundamental-concepts/)
