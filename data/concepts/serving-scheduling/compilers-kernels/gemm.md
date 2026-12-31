---
status: Verified
category: concept/serving-scheduling/compilers-kernels
categories: ["concept/hardware-interconnect/compute-arch"]
title_zh: "通用矩阵乘"
aliases: ["GEMM", "GEMV", "矩阵乘法", "Grouped GEMM"]
requires:
  - { id: "tensor-core", note: "大矩阵乘（Prefill/大 Batch）吃满 Tensor Core 峰值算力" }
synergies:
  - { id: "moe", note: "MoE 多专家并行执行依赖 Grouped GEMM 一次性调度" }
  - { id: "arithmetic-intensity", note: "GEMM 算术强度随 Batch 增大线性抬升，从 GEMV 跨过拐点" }
---
# GEMM

GEMM（General Matrix Multiply，C = αAB + βC）是 BLAS Level-3 的核心原语，占大语言模型前向计算量的 80%–95% 以上（覆盖 QKV 投影、输出投影与 MLP/MoE 线性层）；Grouped GEMM 则专为 MoE 多专家不等长批次的高效并行矩阵乘设计。

## 推理特征

- **Prefill → 大 $M$ GEMM**：高算术强度，易吃满 Tensor Core。
- **Decode → 小 $M$ GEMM / GEMV**：受限于 HBM 权重读取带宽，常需 Split-K、Warp Specialization 或低精度量化（FP8 / FP4 / W4A16）优化。

## 参考资料

- [Wikipedia — Basic Linear Algebra Subprograms (BLAS / GEMM)](https://en.wikipedia.org/wiki/Basic_Linear_Algebra_Subprograms)
- [NVIDIA CUTLASS Documentation — Efficient GEMM in CUDA](https://github.com/NVIDIA/cutlass)
