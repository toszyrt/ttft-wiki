---
status: Verified
category: concept/serving-scheduling/compilers-kernels
categories: ["concept/hardware-interconnect/compute-arch"]
aliases: ["CUTLASS", "CuTe", "cuBLAS", "cuBLASLt"]
requires:
  - { id: "tensor-core", note: "围绕 Tensor Core MMA / WGMMA / tcgen05 指令设计分块流水" }
synergies:
  - { id: "gemm", note: "推理中线性层与低比特 FP8/FP4 矩阵乘的底层主力库" }
  - { id: "tma", note: "CuTe 抽象直接封装 Hopper/Blackwell TMA 异步张量拷贝" }
---
# CUTLASS / CuTe

CUTLASS 是 NVIDIA 开源的 C++ 模板库，用于构建极致性能的矩阵乘（GEMM）与融合内核；其底层布局代数库 CuTe 将张量分块与硬件指令映射抽象为可组合的数学布局，支撑了 FlashAttention-3 与多数 FP8/FP4 高性能核函数。

## 与 cuBLAS 的互补关系

- **cuBLAS / cuBLASLt**：闭源高度调优的标准线性代数库，开箱即用，但在自定义融合（如 Epilogue 融合量化/激活、MoE Grouped GEMM）上灵活性有限。
- **CUTLASS / CuTe**：开源可定制模板，允许开发者在 GEMM 主循环与尾声（Epilogue）精确编排 TMA、WGMMA 与寄存器融合逻辑。

::: tip 选型建议
- 常规稠密 BF16 / FP8 矩阵乘优先用现成 cuBLASLt / DeepGEMM；只有当遇到**非标量化块缩放（如 NVFP4 / MXFP4 Grouped GEMM）或需要把量化/激活/残差直接融进 Epilogue 省掉一次 HBM 写回**时，才值得下场写 CUTLASS / CuTe 内核。
:::

## 参考资料

- [NVIDIA CUTLASS GitHub](https://github.com/NVIDIA/cutlass)
- [Modal GPU Glossary — CUTLASS](https://modal.com/gpu-glossary/host-software/cutlass)
