---
status: Verified
category: concept/hardware-interconnect/compute-arch
categories: ["concept/cache-perf/perf-profiling"]
title_zh: "峰值算力"
short_title: "TFLOPS"
aliases: ["TFLOPS", "TOPS", "FLOPS", "峰值算力", "算力参考", "理论峰值算力", "单卡算力"]
synergies:
  - { id: "roofline-model", note: "决定 Roofline 水平顶棚高度，主宰大 Batch Prefill 上界" }
  - { id: "tensor-core", note: "现代 GPU 绝大多数 FP8/FP4 峰值算力由 Tensor Core 提供" }
---
# Compute Throughput (TFLOPS)

FLOPS（Floating-Point Operations Per Second，每秒浮点运算次数；常用 TFLOPS 即 10¹² 次/秒）与整数口径 TOPS 衡量处理器在特定数值精度（FP32 / TF32 / BF16 / FP8 / FP4 / INT8）下的理论或实测峰值计算吞吐，直接决定 Prefill 阶段速度与 Roofline 模型的水平算力顶盖。

## 读数避坑指南

- **区分稠密（Dense）与稀疏（2:4 Sparsity）**：厂商宣传页常给出 2:4 结构化稀疏翻倍算力，推理实测应以**稠密实测 GEMM 中位数**为准。
- **算力不等于实际输出 TPS**：Decode 阶段往往是 Memory-Bound，算力高 2 倍但显存带宽不变时，小并发生成速度几乎不会翻倍。

## 参考资料

- [Wikipedia — Floating point operations per second (FLOPS)](https://en.wikipedia.org/wiki/Floating_point_operations_per_second)
- [NVIDIA Blackwell Architecture Technical Brief](https://resources.nvidia.com/en-us-blackwell-architecture)
