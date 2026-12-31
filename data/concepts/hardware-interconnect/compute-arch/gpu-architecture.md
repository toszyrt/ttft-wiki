---
status: Verified
category: concept/hardware-interconnect/compute-arch
categories: ["concept/serving-scheduling/compilers-kernels"]
title_zh: "GPU 架构"
short_title: "GPU Arch"
aliases: ["GPU 架构", "NVIDIA GPU 架构", "NVIDIA 架构", "Compute Capability", "计算能力", "SM 版本", "NVIDIA GPU 架构演进"]
synergies:
  - { id: "blackwell", note: "SM100/SM103/SM120，引入原生 NVFP4 与 NVLink 5.0" }
  - { id: "hopper", note: "SM90，引入原生 FP8、TMA 与 WGMMA 异步流水线" }
  - { id: "ampere", note: "SM80，经典 BF16/TF32 数据中心参考架构" }
---
# GPU Architecture

NVIDIA GPU 架构决定了单卡的 SM 组织方式、Tensor Core 矩阵指令集、原生低精度格式（BF16 / FP8 / FP4）、异步搬运硬件（TMA）以及多卡 NVLink 互连拓扑，是选型推理硬件与匹配算子后端（FlashAttention / FlashMLA / DeepGEMM / TensorRT-LLM）的根本依据。

## NVIDIA 历代主流推理架构总览

| 架构 | 计算能力（SM） | Tensor Core | 原生推理精度 | 显存与互联特征 | 代表机型 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Volta** | SM70 | 第 1 代 | FP16 | HBM2 / NVLink 2.0 | V100（已退出主流 LLM） |
| **Turing** | SM75 | 第 2 代 | FP16 / INT8 | GDDR6 / PCIe 3.0 | T4（轻量小模型） |
| **Ampere** | SM80 / SM86 | 第 3 代 | BF16 / TF32 / INT8 | HBM2e / NVLink 3.0 | A100 / A800 |
| **Ada Lovelace** | SM89 | 第 4 代 | BF16 / FP8 | GDDR6X / PCIe 4.0 / 大容量 L2 | RTX 4090 / L40S |
| **Hopper** | SM90 / SM90a | 第 4 代（TE） | BF16 / FP8（WGMMA） | HBM3 / HBM3e / NVLink 4.0 / TMA | H100 / H20 |
| **Blackwell** | SM100 / SM103 / SM120 | 第 5 代 | BF16 / FP8 / NVFP4 / MXFP4 | HBM3e（1.8 TB/s NVLink 5.0）或 GDDR7 | B200 / B300 / RTX 5090 |

## 影响推理优化的四条硬件演进主线

1. **低精度矩阵算力跃迁**：Ampere 引入原生 BF16 与异步拷贝（`cp.async`）；Hopper 引入 FP8 与 Transformer Engine；Blackwell 将硬件原生精度推进至 FP4（NVFP4 / MXFP4），直接将大参数 MoE 模型的权重显存与 Decode 带宽压力减半。
2. **异步数据流与指令演进**：从 Ampere 的 Warp 级 `MMA`，演进到 Hopper 的 Warp-Group 级 `WGMMA` + TMA 硬件张量搬运，再到 Blackwell 的 5 代 Tensor Core（`tcgen05` / UMMA）与片上 Tensor Memory（TMEM），算子编写全面走向 Warp Specialization（Producer 搬运 / Consumer 计算解耦）。
3. **显存带宽与高密互联**：Decode 阶段高度受限于显存带宽（Memory-bound），数据中心 SXM 系列（A800 / H20 / B300）凭借 HBM 高带宽与 NVLink 全互联支撑高并发 TP / EP 切分；消费卡（RTX 4090 / RTX 5090）使用 GDDR + PCIe，适合单卡或低通信开销的局部切分。
4. **SM 编译目标隔离**：同一代架构下的数据中心与消费卡计算能力并不互通（例如 B300 为 `sm_103`，而同属 Blackwell 的 RTX 5090 为 `sm_120`；Hopper 专用 WGMMA 需 `sm_90a`）。换卡部署前必须确认引擎镜像、CUTLASS 与 Triton 编译目标完全匹配。

## 参考资料

- [NVIDIA CUDA GPU 计算能力表](https://developer.nvidia.com/cuda/gpus)
- [CUDA 编程指南](https://docs.nvidia.com/cuda/cuda-programming-guide/01-introduction/programming-model.html)
