---
status: Verified
category: concept/cache-perf/perf-profiling
categories: ["concept/hardware-interconnect/memory-hierarchy"]
title_zh: "算术强度"
short_title: "Arith. Intensity"
aliases: ["Arithmetic Intensity", "算术强度", "Compute-Bound", "Memory-Bound", "算力受限", "访存受限", "计算瓶颈", "访存瓶颈"]
---
# Arithmetic Intensity

算术强度（Arithmetic Intensity）定义为算子执行的总浮点运算量与从显存搬运字节数之比（FLOP/Byte），是区分推理工作负载属于计算受限（Compute-Bound）还是访存受限（Memory-Bound）的根本判据。

## 推理场景的直观含义

- **Prefill（高算术强度 → Compute-Bound）**：一次读取权重可同时服务成千上万个输入 token，计算密度远高于硬件拐点。
- **Decode（低算术强度 → Memory-Bound）**：若 batch 很小，每次搬运完整权重只算出几个 token，算术强度远低于拐点，Tensor Core 大量空等数据。

## 参考资料

- [Modal GPU Glossary — Arithmetic Intensity](https://modal.com/gpu-glossary/performance/arithmetic-intensity)
