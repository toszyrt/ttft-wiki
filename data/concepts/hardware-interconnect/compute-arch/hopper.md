---
status: Verified
category: concept/hardware-interconnect/compute-arch
categories: ["concept/model-architecture/quantization"]
aliases: ["Hopper", "Hopper 架构", "SM90", "SM90a", "sm_90", "sm_90a"]
synergies:
  - { id: "tma", note: "首次引入硬件 TMA 与 WGMMA 异步矩阵指令" }
  - { id: "nvlink", note: "配对第 4 代 NVLink 4.0（单卡 900 GB/s 双向）" }
alternatives:
  - { id: "ampere", note: "上一代 SM80 架构，无原生 FP8 与 TMA" }
---
# Hopper

Hopper（Compute Capability 9.0 / SM90 / SM90a）是当前生产级大模型推理的主力 NVIDIA 数据中心微架构（代表机型 H100、H200 及 H20），核心引入第 4 代 Tensor Core、FP8 Transformer Engine、异步张量搬运引擎 TMA、Warp Group 矩阵指令 WGMMA 及 Thread Block Cluster。

## 推理关键硬件特性

- **FP8 与 WGMMA**：第 4 代 Tensor Core 引入 128 线程协同的异步矩阵乘指令 `WGMMA`（需 `sm_90a` 编译目标），是 FlashAttention-3、FlashMLA 与 DeepGEMM 榨干算力的核心基础。
- **TMA（Tensor Memory Accelerator）**：专用硬件单元负责高维张量在 HBM 与 Shared Memory 之间的异步搬运，释放 Warp 寄存器与指令发射槽，使 Warp Specialization 成为高性能算子的标准范式。
- **HBM3 / HBM3e + NVLink 4.0**：单卡提供 4.0–4.8 TB/s 显存带宽与 900 GB/s NVLink 双向带宽。H20 虽然算力低于 H100，但保留完整的高显存容量（96GB / 141GB）、4+ TB/s HBM 带宽与 900 GB/s NVLink，在长上下文 Decode（Memory-bound）与大规模 MoE 推理中具备极高性价比。

## 参考资料

- [NVIDIA Hopper Architecture In-Depth](https://developer.nvidia.com/blog/nvidia-hopper-architecture-in-depth/)
- [NVIDIA H100 Tensor Core GPU Architecture Whitepaper](https://resources.nvidia.com/en-us-hopper-architecture/hopper-whitepaper)
