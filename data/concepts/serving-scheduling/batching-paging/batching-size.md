---
status: Verified
category: concept/serving-scheduling/batching-paging
categories: ["concept/cache-perf/perf-profiling"]
title_zh: "批大小与组批"
short_title: "Batch Size"
aliases: ["Batch Size", "批大小", "组批", "Dynamic Batching", "max_running_requests"]
---
# Batching & Batch Size

批大小（Batch Size）指单次前向迭代中并行处理的序列或 token 数量；在大模型 Decode 阶段，增大有效 Batch Size 可提高算术强度、摊薄全局权重访存并将算子从 Memory-Bound 推向 Compute-Bound，是平衡吞吐与 TPOT 延迟最直接的调度杠杆。

## 上限约束

有效 Batch Size 同时受限于：显存剩余 KV Cache 槽位、单步解码耗时（TPOT SLO 上限）以及引擎的 `max_running_requests` / `cuda_graph_max_bs_decode` 配置。

## 参考资料

- [NVIDIA Technical Blog — Mastering LLM Techniques: Inference Optimization](https://developer.nvidia.com/blog/mastering-llm-techniques-inference-optimization/)
- [Orca: A Distributed Serving System for Transformer-Based Generative Models (OSDI 2022)](https://www.usenix.org/conference/osdi22/presentation/yu)
