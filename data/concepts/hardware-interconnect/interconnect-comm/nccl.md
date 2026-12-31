---
status: Verified
category: concept/hardware-interconnect/interconnect-comm
categories: ["concept/serving-scheduling/parallel-topology"]
aliases: ["NCCL", "集合通信库", "NVSHMEM", "DeepEP 通信"]
requires:
  - { id: "collective-ops", note: "实现 Ring / Tree / NVLS 等拓扑感知的集合通信算法" }
synergies:
  - { id: "nvlink", note: "机内走 NVLink / NVSwitch 跑出接近线速的 AllReduce" }
  - { id: "rdma", note: "跨机通过 GPUDirect RDMA 绕过主机 CPU 内存拷贝" }
---
# NCCL

NVIDIA Collective Communications Library（NCCL）是面向多卡与多机 GPU 集群的高性能集合通信库，自动感知 PCIe、NVLink、NVSwitch 与 InfiniBand / RoCE 拓扑，为张量并行与专家并行提供通信原语。

## 核心能力

NCCL 封装了 AllReduce、AllGather、ReduceScatter、Broadcast 与点对点 Send/Recv，并自动在 Ring、Tree、NVLS（NVLink SHARP）等算法间选择最低延迟路径。

## 推理优化关注点

- **小包延迟敏感**：推理 Tensor Parallelism 的每层 AllReduce 载荷常在几十 KB 至数 MB 级，自定义 NVLink One-Shot / Two-Shot AllReduce（如 SGLang / vLLM Custom AllReduce）往往比通用 NCCL 延迟更低。
- **MoE 通信演进**：大规模 Expert Parallelism 场景中，DeepEP / NVSHMEM 等低延迟内核级通信正在替代传统 NCCL AllToAll。

## 参考资料

- [NVIDIA NCCL 官方文档](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/index.html)
