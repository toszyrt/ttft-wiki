---
status: Verified
category: concept/hardware-interconnect/compute-arch
title_zh: "CPU 架构与 NUMA"
short_title: "CPU & NUMA"
aliases: ["CPU 架构", "NUMA", "NUMA 绑定", "NUMA 亲和", "numactl"]
synergies:
  - { id: "h2d", note: "NUMA 亲和性绑定直接影响 Host RAM 到 GPU 的 H2D/D2H 实测带宽" }
  - { id: "hicache", note: "L2 主机内存池吞吐强依赖多路 CPU 内存通道与 NUMA 局部性" }
  - { id: "cuda-graph", note: "CPU 单核主线程调度成为小 Batch Decode 瓶颈时靠 CUDA Graph 解放" }
---
# CPU Architecture & NUMA

CPU 架构定义了主机侧指令集（x86_64 / ARM64）与多路内存拓扑；在多路服务器中，NUMA（Non-Uniform Memory Access，非统一内存访问）使处理器访问本地内存节点显著快于跨路访问，部署多卡推理服务时须将进程、线程与锁页内存绑定到对应 GPU 所属 NUMA 节点以避免跨 Socket 带宽惩罚。

## CPU 和 GPU 各做什么

CPU 擅长处理分支、调度和顺序执行的工作。推理服务通常由 CPU 接收请求、准备输入、组织批次并提交计算任务。GPU 可以让大量线程并行执行，适合矩阵乘法等密集计算。两者可同时工作。

## 如何读机型页

整机规格中的 vCPU 数反映分配给主机的逻辑处理资源。它无法单独说明 CPU 架构，也无法直接推算 GPU 吞吐。

排查推理延迟时，可以把主机准备输入、H2D 传输和 GPU 执行分别计时。若主机准备或传输耗时较长，再检查线程负载以及 CPU、内存和 GPU 的 NUMA 拓扑。

## 参考资料

- [CUDA 指南中的 CPU 与 GPU 设计取舍](https://docs.nvidia.com/cuda/cuda-programming-guide/01-introduction/introduction.html)
- [CUDA 异构编程模型](https://docs.nvidia.com/cuda/cuda-programming-guide/01-introduction/programming-model.html)
- [NVIDIA NUMA 最佳实践](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/index.html#numa-best-practices)
- [Wikipedia — Non-uniform memory access (NUMA)](https://en.wikipedia.org/wiki/Non-uniform_memory_access)
