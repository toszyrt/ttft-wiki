---
status: Verified
category: concept/hardware-interconnect/compute-arch
aliases: ["Ada Lovelace", "Ada 架构", "SM89", "sm_89"]
---
# Ada Lovelace

Ada Lovelace（Compute Capability 8.9 / SM89）是 NVIDIA 面向工作站、消费级与 PCIe 数据中心推理推出的 GPU 微架构（代表机型 RTX 4090 与 L40S），配备第 4 代 Tensor Core、原生 FP8（带 Transformer Engine 加速）以及大幅扩容的片上 L2 Cache。

## 推理关键硬件特性

- **原生 FP8 矩阵算力**：支持 E4M3 / E5M2 FP8 矩阵乘（与 Hopper 同属第 4 代 Tensor Core 家族，但不具备 Hopper 的 TMA 与 WGMMA 硬件指令）。
- **大容量 L2 Cache**：RTX 4090 配备 72 MB L2 Cache，对小 batch 权重复用与轻量推理有可观加成。
- **GDDR6X + PCIe 4.0 约束**：无 NVLink 互联，单卡显存 24 GB（约 1 TB/s 带宽）；多卡跨卡 TP 通信走 PCIe 总线，更适合单卡独立实例或小模型低延迟服务。

## 参考资料

- [NVIDIA Ada Lovelace Architecture Overview](https://www.nvidia.com/en-us/geforce/ada-lovelace-architecture/)
- [NVIDIA CUDA GPU Compute Capability Table](https://developer.nvidia.com/cuda/gpus)
