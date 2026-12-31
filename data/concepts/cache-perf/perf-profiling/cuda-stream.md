---
status: Verified
category: concept/cache-perf/perf-profiling
categories: ["concept/hardware-interconnect/interconnect-comm"]
aliases: ["CUDA Stream", "Compute-Communication Overlap", "计算通信重叠", "Two-Batch Overlap", "TBO"]
---
# CUDA Stream

CUDA Stream 是 GPU 上按顺序执行的异步操作队列；通过多个并发 Stream（如计算流与 NCCL 通信流、H2D 拷贝流）配合 Event 同步，可将通信与缓存搬运延迟隐藏在计算时间背后。

## 推理中的典型重叠模式

- **Two-Batch Overlap（TBO / Microbatch 流水）**：把一个 MoE 大 batch 拆为两个微批次，当微批次 A 执行 AllToAll 专家通信时，微批次 B 在同一张卡上执行 Attention 或共享专家计算。
- **HiCache 异步回写**：KV Cache 从 GPU 落盘到主机内存 / Mooncake L3 走独立拷贝流，不阻塞主解码流。

## 参考资料

- [NVIDIA CUDA Programming Guide — Streams](https://docs.nvidia.com/cuda/cuda-c-programming-guide/index.html#streams)
