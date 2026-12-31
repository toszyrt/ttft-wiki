---
status: Verified
category: concept/cache-perf/perf-profiling
title_zh: "GPU 性能剖析"
aliases: ["nsys", "ncu", "torch.profiler", "Torch Profiler", "PyTorch Profiler", "Nsight", "Nsight Systems", "Nsight Compute", "DCGM"]
requires:
  - { id: "nsight-cupti", note: "底层依赖 CUPTI 硬件计数器与 NVTX 区间打标采集时间线" }
synergies:
  - { id: "roofline-model", note: "用 Nsight Compute 实测算术强度与带宽定位 Kernel 瓶颈" }
  - { id: "cuda-stream", note: "在 Nsight Systems 时间线上排查流同步气泡与 CPU 调度卡顿" }
---
# GPU Profiling

GPU Profiling 是定位推理性能瓶颈（CPU Launch Bound、通信阻塞、显存带宽瓶颈或算子利用率不足）的基础手段，在推理优化中通常分层使用 torch.profiler、Nsight Systems（nsys）与 Nsight Compute（ncu）。

## 三层工具分工

| 工具 | 视角粒度 | 典型用途 |
| :--- | :--- | :--- |
| **torch.profiler** | 框架算子与 Python 调用栈 | 快速关联 PyTorch 算子、发现 Python 侧开销与主机同步点 |
| **Nsight Systems (nsys)** | 整机系统时间线（CPU + GPU + NCCL） | 分析 CUDA Graph、KV 传输、通信与计算重叠、尾延迟抖动 |
| **Nsight Compute (ncu)** | 单 Kernel 硬件微架构指标 | 深入分析单算子 Roofline、Tensor Core 利用率、HBM 带宽与寄存器压力 |
| **DCGM** | 集群级常驻遥测与健康巡检 | 线上持续采集 SM/显存利用率、功耗温度、NVLink 吞吐与 ECC / Xid 故障告警 |

## 参考资料

- [NVIDIA Nsight Systems User Guide](https://docs.nvidia.com/nsight-systems/)
- [NVIDIA Nsight Compute Documentation](https://docs.nvidia.com/nsight-compute/)
- [PyTorch Profiler Official Documentation](https://pytorch.org/docs/stable/torch.profiler.html)
- [NVIDIA Data Center GPU Manager (DCGM) Documentation](https://docs.nvidia.com/datacenter/dcgm/latest/)
