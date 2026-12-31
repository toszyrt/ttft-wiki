---
status: Verified
category: concept/model-architecture/quantization
categories: ["concept/hardware-interconnect/compute-arch"]
aliases: ["FP4", "NVFP4", "MXFP4", "UE8M0", "W4A4"]
requires:
  - { id: "blackwell", note: "原生 NVFP4/MXFP4 Tensor Core 始于 Blackwell" }
  - { id: "tensor-core", note: "依赖第 5 代 Tensor Core 硬件块缩放指令" }
synergies:
  - { id: "moe", note: "专家权重占显存大头，MXFP4 Decode 收益最显著" }
  - { id: "hardware:b300", note: "单卡 NVFP4 实测 >7,300 TFLOPS" }
  - { id: "hardware:rtx5090", note: "消费级单卡亦具备原生 FP4 算力" }
alternatives:
  - { id: "fp8", note: "Hopper/Blackwell 通用，精度回归风险更低" }
  - { id: "int8-int4", note: "旧架构（Ampere 等）的主力低比特替代方案" }
---
# FP4 / NVFP4

FP4（4-bit 浮点，含 OCP 微缩放标准 MXFP4 与 NVIDIA Blackwell 原生 NVFP4）用 4 位浮点配合细粒度块级缩放因子表示权重与激活，在 Blackwell（B200 / B300）上可释放 2 倍于 FP8 的 Tensor Core 峰值算力，并将权重显存占用再砍半。

## 与 FP8 的工程权衡

| 维度 | FP8 (E4M3) | FP4 (NVFP4 / MXFP4) |
| --- | --- | --- |
| 权重显存占用 | 约 BF16 的 50% | 约 BF16 的 25% |
| 硬件原生支持 | Hopper (H100/H200/H20) + Blackwell | Blackwell (B200/B300/RTX 5090) |
| 精度敏感度 | 极低，普遍可直接上线 | 需关注 MoE Decode 算子与长推理精度回归 |

## 实践说明

在 B300 上部署 DeepSeek MoE 时，常见折中方案是对 Attention 保持更高精度（BF16/FP8），而对大体积 MoE FFN Decode 路径启用 `cuda_mxfp4_decode_moe` 等 FP4 算子，兼顾吞吐翻倍与业务精度。

::: tip 选型与避坑笔记
- **NVFP4 vs MXFP4 区别**：NVFP4 采用更细粒度的 16 元素块 + E4M3 缩放因子（精度更稳，NVIDIA Blackwell 专属）；MXFP4 采用 OCP 标准的 32 元素块 + E8M0 二次幂缩放因子（跨厂商标准更通用）。
- **切勿在 Hopper / Ampere 上盲开 FP4**：缺乏原生 FP4 Tensor Core 的卡上只能走反量化（W4A16/W4A8），仅省带宽不翻倍峰值算力，大 Batch Prefill 反而可能因反量化开销变慢。
:::

## 参考资料

- [NVIDIA Blackwell FP4 与 Microscaling 技术博客](https://developer.nvidia.com/blog/introducing-nvfp4-for-efficient-and-accurate-low-precision-inference/)
- [Open Compute Project (OCP) — Microscaling Formats (MX) Specification](https://www.opencompute.org/specifications)
