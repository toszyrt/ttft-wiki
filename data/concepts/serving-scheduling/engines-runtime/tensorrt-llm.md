---
status: Verified
category: concept/serving-scheduling/engines-runtime
categories: ["concept/serving-scheduling/compilers-kernels"]
aliases: ["TensorRT-LLM", "TRT-LLM"]
synergies:
  - { id: "fp4", note: "NVIDIA 官方对 Blackwell NVFP4 算子首发适配最快" }
  - { id: "cutlass", note: "深度集成定制化 CUTLASS / cuBLASLt 融合内核" }
---
# TensorRT-LLM

TensorRT-LLM 是 NVIDIA 开源的高性能大模型推理框架，深度集成定制 CUDA/CUTLASS 核函数、FP8/FP4 量化、In-flight Batching、投机解码与多机并行，专精于在 NVIDIA GPU 上榨取极限硬件吞吐。

## 核心特点

- 提供高度优化的底层 Attention、MoE GEMM 与集合通信融合内核，往往在新架构（如 Blackwell NVFP4）发布初期率先提供官方参考实现。
- 支持 PyTorch 原生前端与编译期 Engine 构建两种路径，并可接入 Triton Inference Server 与 NVIDIA Dynamo。

## 参考资料

- [NVIDIA TensorRT-LLM Documentation](https://nvidia.github.io/TensorRT-LLM/)
