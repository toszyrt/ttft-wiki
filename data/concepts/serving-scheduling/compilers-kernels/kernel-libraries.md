---
status: Verified
category: concept/serving-scheduling/compilers-kernels
categories: ["concept/serving-scheduling/engines-runtime"]
title_zh: "推理算子库"
aliases: ["FlashInfer", "DeepGEMM", "TileLang", "sgl-kernel", "推理算子库", "算子库"]
requires:
  - { id: "cuda-programming", note: "底层直接面向 SM 架构与异步内存指令实现高性能核函数" }
  - { id: "tensor-core", note: "深度调用 Hopper WGMMA 与 Blackwell UMMA/FP4 矩阵指令" }
synergies:
  - { id: "sglang", note: "SGLang 通过模块化算子后端按架构与模型自动派发" }
  - { id: "fp8", note: "DeepGEMM / FlashInfer 支撑细粒度块缩放 FP8 GEMM 与注意力" }
  - { id: "fp4", note: "Blackwell 上支撑原生 MXFP4 / NVFP4 Decode MoE 算子" }
  - { id: "moe", note: "DeepEP / Grouped GEMM 决定稀疏专家层吞吐上限" }
alternatives:
  - { id: "triton", note: "Python DSL 灵活快速迭代，但在极致 Blackwell/Hopper 硬件榨取上弱于专用库" }
  - { id: "cutlass", note: "C++ 底层模板基石，上述算子库多基于 CUTLASS / CuTe 进一步封装" }
---
# Kernel Libraries

推理算子库是专为大模型注意力、分组矩阵乘（Grouped GEMM）、低比特量化与 MoE 专家融合打造的高性能 GPU Kernel 集合，是现代推理引擎（SGLang / vLLM）榨干 Hopper 与 Blackwell 算力的核心底座。

## 主流推理算子库分工

| 算子库 | 核心定位 | 典型场景 |
| --- | --- | --- |
| **FlashInfer** | 面向大模型推理的通用注意力与低比特算子库 | PagedAttention、GQA/MLA、FP8 KV Cache、MXFP4 MoE Runner |
| **DeepGEMM** | 面向 Hopper/Blackwell 的极简轻量 FP8/FP4 块缩放 GEMM 库（JIT 编译） | DeepSeek-V3/V4 稠密与 MoE 分组矩阵乘、SM90/SM103 Prefill Scoring |
| **DeepEP / sgl-kernel** | 面向大规模 MoE 的高性能 All-to-All 通信库与 SGLang 定制融合内核集合 | Hopper / Blackwell 高并发 EP 通信计算融合、投机验证与采样核函数 |
| **TileLang** | 面向 Tile 级算子编程的高层 DSL 与编译器 | 快速编写与调优 DSA 稀疏注意力、非标形状融合算子 |

::: tip 工程排查要点
- **JIT 缓存隔离与清理**：升级引擎版本或切换 CUDA/驱动大版本时，务必清理挂载的 DeepGEMM / FlashInfer / Triton JIT 缓存目录，避免旧 cubin 引发符号不匹配或冷启动首请求长尾断流。
- **冷启动编译抖动**：JIT 型算子库（如 DeepGEMM）在首次遇到新 batch/shape 时会触发运行时编译，生产上线前应通过 Warmup 或离线编译缓存预置消除首轮请求抖动。
:::

## 参考资料

- [FlashInfer GitHub](https://github.com/flashinfer-ai/flashinfer)
- [DeepGEMM GitHub](https://github.com/deepseek-ai/DeepGEMM)
- [DeepEP GitHub](https://github.com/deepseek-ai/DeepEP)
- [TileLang GitHub](https://github.com/tile-ai/tilelang)
- [FlashInfer: Efficient and Customizable Attention Engine for LLM Inference Serving (arXiv:2501.01005)](https://arxiv.org/abs/2501.01005)
