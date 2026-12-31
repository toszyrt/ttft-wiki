---
status: Verified
category: concept/hardware-interconnect/memory-hierarchy
categories: ["concept/cache-perf/kv-caching"]
title_zh: "显存容量"
aliases: ["显存容量", "单卡显存", "单卡显存容量", "整机显存", "VRAM", "mem_fraction_static", "显存占用", "显存预算", "OOM"]
---
# VRAM Capacity

GPU 显存容量（Video RAM / Device Global Memory）是单卡或整机可驻留张量的物理上限，在大模型推理中同时承载静态模型权重、随并发与上下文线性增长的 KV Cache 池、以及前向激活与 CUDA Graph 临时工作区，直接决定能否装下模型以及可支撑的最大并发批大小。

## 显存三段账本

1. **模型权重**：参数量 × 每参数字节数 ÷ TP（MoE 需注意 EP 分片与非专家权重复制）。
2. **KV Cache 池**：由 `mem_fraction_static`（典型 0.80–0.88）控制静态池上限，剩余空间越高，可同时驻留的长上下文请求越多。
3. **激活与 Graph 缓冲**：长序列 Chunked Prefill 峰值激活 + CUDA Graph 多档位捕获缓冲。

## 参考资料

- [Modal GPU Glossary — GPU RAM (CC BY 4.0)](https://modal.com/gpu-glossary/device-hardware/gpu-ram)
- [NVIDIA Technical Blog — Mastering LLM Techniques: Inference Optimization](https://developer.nvidia.com/blog/mastering-llm-techniques-inference-optimization/)
