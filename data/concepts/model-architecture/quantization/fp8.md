---
status: Verified
category: concept/model-architecture/quantization
categories: ["concept/hardware-interconnect/compute-arch"]
aliases: ["FP8", "MXFP8", "FP8 E4M3", "FP8 E5M2", "E4M3", "E4M3FN"]
requires:
  - { id: "tensor-core", note: "硬件原生 FP8 始于 Hopper / Ada / Blackwell" }
synergies:
  - { id: "hopper", note: "H20 / H100 / H200 主力高性价比精度档" }
  - { id: "kv-quantization", note: "权重与 KV 双 FP8 显著提升长上下文并发" }
alternatives:
  - { id: "bf16-fp16", note: "零量化损耗基线，但显存占用与带宽压力翻倍" }
  - { id: "smoothquant", note: "无原生 FP8 硬件时的 INT8 平滑量化方案" }
---
# FP8

FP8 是一类用 8 位表示一个数的浮点格式。模型的权重、激活值与 KV Cache 可以分别选择精度，方案中的 FP8 标记需要结合具体配置阅读。

## 格式

E4M3 使用 4 位指数与 3 位尾数，E5M2 使用 5 位指数与 2 位尾数。两种格式均有 1 位符号位。

## 如何看实测值

硬件条目里的 FP8 算力来自矩阵乘法测试，单位是 TFLOPS。部署方案里的输出吞吐以每秒生成的 token 数计量。比较方案时要同时检查模型精度、测试负载和延迟约束。

::: tip 工程实践要点
- **动态 Per-Token vs Block-wise 缩放**：早期 Tensor-wise FP8 容易因异常值（Outliers）掉点；DeepSeek-V3/V4 与新一代推理引擎普遍采用 **1×128 激活 + 128×128 权重细粒度块缩放（Block-wise FP8）**，几乎与 BF16 无损。
- **别忘了 KV Cache 也开 FP8**：权重 FP8 只省一半静态显存，长上下文高并发时同步启用 `kv_cache_dtype=fp8_e4m3` 才能把并发上限再翻一倍。
:::

## 参考资料

- [NVIDIA Transformer Engine 的 FP8 格式与缩放说明](https://docs.nvidia.com/deeplearning/transformer-engine/features/low_precision_training/fp8_current_scaling/fp8_current_scaling.html)
- [Open Compute Project (OCP) — Microscaling Formats (MX) Specification](https://www.opencompute.org/specifications)
