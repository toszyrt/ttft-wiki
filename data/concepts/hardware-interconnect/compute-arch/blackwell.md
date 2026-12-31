---
status: Verified
category: concept/hardware-interconnect/compute-arch
categories: ["concept/model-architecture/quantization"]
aliases: ["Blackwell", "Blackwell Ultra", "Blackwell 架构", "SM100", "SM103", "SM120", "sm_100", "sm_103", "sm_120"]
synergies:
  - { id: "nvlink", note: "配对第 5 代 NVLink 5.0（单卡 1.8 TB/s 双向）" }
  - { id: "hbm", note: "支持 HBM3e 8 TB/s 显存带宽，直接抬高 Decode 吞吐上界" }
alternatives:
  - { id: "hopper", note: "上一代 SM90 架构，FP8 算子生态最成熟" }
---
# Blackwell

Blackwell 是 NVIDIA 新一代旗舰 GPU 架构系列，涵盖数据中心的 B200（SM100）、Blackwell Ultra B300（SM103）以及消费级旗舰 GeForce RTX 5090（SM120）。其核心代际跃迁在于第 5 代 Tensor Core 原生 FP4 算力（NVFP4 / MXFP4）、片上 Tensor Memory（TMEM）与第 5 代 NVLink。

## 核心硬件突破

- **原生 FP4（NVFP4 / MXFP4）**：第 5 代 Tensor Core 硬件支持微缩放块级 4-bit 浮点矩阵乘，在保持接近 FP8 精度的同时将 MoE 专家权重显存与 Decode 带宽需求直接减半。
- **UMMA（`tcgen05`）与 Tensor Memory（TMEM）**：数据中心 Blackwell（SM100 / SM103）引入专用片上累加器存储 TMEM 与单线程发射的 2-CTA 协同矩阵指令，极大缓解高维度 GEMM 的寄存器压力。
- **HBM3e 高容量与 NVLink 5.0**：单卡 B300 SXM6 配备 288 GB（实测可用约 268 GiB）HBM3e 与 1.8 TB/s 双向 NVLink 5.0，支撑单机 8 卡直接承载 552B MoE 的 PD 分离或 4×2 高密混部。

## 收录的 Blackwell 机型对照

| 机型 | 架构与计算能力 | 单卡显存 | 卡间互连 | 典型部署定位 |
| :--- | :--- | :--- | :--- | :--- |
| **B300 SXM6** | Blackwell Ultra / SM103（10.3） | 288 GB HBM3e（可用 268 GiB） | NVLink 5.0（1.8 TB/s） | 大规模 MoE（DeepSeek-V4.1-Flash）PD 分离 / 高并发生产主力 |
| **RTX 5090** | Blackwell / SM120（12.0） | 32 GB GDDR7 | PCIe 5.0 ×16 | 轻量/中等模型单卡高性价比推理与算子研发验证 |

> 注意：以本站八卡 BF16 AllReduce 的 1 GB 测点为例，RTX 5090（PCIe 5.0）总线带宽为 34.02 GB/s，而 B300（NVLink 5.0）达 713.17 GB/s；且 SM103 与 SM120 的 CUTLASS / FlashInfer 算子编译目标并不互通。

## 参考资料

- [NVIDIA DGX B300 架构与互连](https://www.nvidia.com/en-us/data-center/dgx-b300/)
- [NVIDIA RTX 5090 规格](https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5090/)
- [CUDA 计算能力表](https://developer.nvidia.com/cuda/gpus)
- [NVIDIA Blackwell Architecture Technical Brief](https://resources.nvidia.com/en-us-blackwell-architecture)
