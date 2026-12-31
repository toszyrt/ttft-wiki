---
status: Verified
category: concept/cache-perf/perf-profiling
aliases: ["CUPTI", "NVTX", "GPU Timeline", "Trace 剖析"]
---
# CUPTI / NVTX

CUPTI（CUDA Profiling Tools Interface）是 NVIDIA 驱动侧的底层性能采集接口，NVTX 则用于在推理框架代码中打业务语义区间标记，二者共同支撑了 Nsight Systems、Nsight Compute 与 PyTorch Profiler 的全链路时间线可视化。

## 实战价值

在排查大模型推理的 CPU 调度气泡（Python Overhead）、CUDA Graph 重捕图抖动、NCCL 通信长尾或 HiCache 同步阻塞时，在关键路径打上 `nvtx.range` 标记并用 Nsight Systems 采集短窗口 Trace，可以毫秒级精准定位真正的瓶颈所在。

## 参考资料

- [Modal GPU Glossary — CUPTI](https://modal.com/gpu-glossary/host-software/cupti)
