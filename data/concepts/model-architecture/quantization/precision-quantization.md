---
status: Verified
category: concept/model-architecture/quantization
categories: ["concept/hardware-interconnect/compute-arch"]
title_zh: "数值精度与量化"
short_title: "Quantization"
aliases: ["数值精度", "权重精度", "低精度", "低比特量化", "权重量化", "激活量化", "量化方法", "反量化", "Quantization"]
synergies:
  - { id: "fp8", note: "Hopper / Blackwell 最均衡的默认生产精度" }
  - { id: "fp4", note: "Blackwell 原生 4-bit 浮点，吞吐与显存压缩倍增" }
  - { id: "kv-quantization", note: "除权重外对 KV 缓存量化，进一步扩大并发上限" }
---
# Precision & Quantization

数值精度与量化研究如何在可控精度损失前提下，将神经网络权重、激活与 KV Cache 从高比特浮点（FP32 / BF16）映射到低比特表示（FP8 / MXFP8 / INT8 / FP4 / INT4），从而同步削减显存占用、缓解 Decode HBM 带宽瓶颈并解锁新一代 Tensor Core 算力。

## 常见精度谱系

| 精度 | 位宽 | 硬件原生支持 | 典型定位 |
| --- | --- | --- | --- |
| **BF16 / FP16** | 16&nbsp;bit | A800 / H20 / 4090 / 5090 / B300 | 基准高精度，动态范围稳健 |
| **FP8 / MXFP8** | 8&nbsp;bit | H20 / 4090 / 5090 / B300 | 当前数据中心推理主力精度 |
| **INT8 (W8A8)** | 8&nbsp;bit | 全系（含 A800） | SmoothQuant 方案，兼顾算力与带宽 |
| **FP4 / NVFP4 / MXFP4** | 4&nbsp;bit | B300 / 5090 | Blackwell 原生超低精度，极致吞吐 |
| **INT4 (W4A16)** | 4&nbsp;bit | 全系（反量化核函数） | AWQ / GPTQ 权重量化，适合小显存与低并发 |

## 子词条索引

详见 BF16 / FP16、FP8、FP4 / NVFP4、INT8 / INT4、AWQ、GPTQ、SmoothQuant 与 KV Cache 量化。

## 参考资料

- [A Survey of Quantization Methods for Efficient Neural Network Inference (Gholami et al., arXiv:2103.13630)](https://arxiv.org/abs/2103.13630)
- [NVIDIA Technical Blog — Mastering LLM Techniques: Inference Optimization](https://developer.nvidia.com/blog/mastering-llm-techniques-inference-optimization/)
