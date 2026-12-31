---
status: Verified
category: concept/hardware-interconnect/compute-arch
aliases: ["Ampere", "Ampere 架构", "SM80", "sm_80"]
---
# Ampere

Ampere（Compute Capability 8.0 / 8.6，SM80 / SM86）是 NVIDIA 奠定现代大模型训练与推理基础的 GPU 微架构（代表机型 A100 与 A800），首次引入第 3 代 Tensor Core（原生 BF16 与 TF32）、cp.async 硬件异步拷贝、2:4 结构化稀疏及 HBM2e / 第 3 代 NVLink。

## 推理关键硬件特性

- **原生 BF16 与 TF32**：首次在数据中心 GPU 上原生支持 BF16 Tensor Core 矩阵乘，成为开源权重与 FlashAttention-2 的基准硬件平台。
- **异步拷贝（`cp.async`）**：支持从 Global Memory 直接异步拷贝至 Shared Memory 而不经寄存器中转，开启多级流水线（Software Pipelining）隐藏访存延迟。
- **缺乏原生 FP8**：Ampere 硬件不含 FP8 Tensor Core 指令，低比特部署通常采用 W4A16（Marlin / AWQ / GPTQ）或 W8A8 INT8，在运行原生 FP8 权重（如 DeepSeek / GLM）时需软件反量化回 BF16。

## 收录的对应机型

- **A800 80GB SXM4**：SM80、80 GB HBM2e（约 2.0 TB/s 带宽）、NVLink 400 GB/s，适合中等规模稠密模型及存量算力池复用。

## 参考资料

- [NVIDIA Ampere Architecture In-Depth](https://developer.nvidia.com/blog/nvidia-ampere-architecture-in-depth/)
- [NVIDIA A100 Tensor Core GPU Architecture Whitepaper (PDF)](https://images.nvidia.com/aem-dam/en-zz/Solutions/data-center/nvidia-ampere-architecture-whitepaper.pdf)
