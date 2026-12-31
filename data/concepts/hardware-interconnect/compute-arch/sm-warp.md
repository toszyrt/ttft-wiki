---
status: Verified
category: concept/hardware-interconnect/compute-arch
categories: ["concept/cache-perf/perf-profiling"]
title_zh: "流多处理器与线程束"
aliases: ["SM", "SM 与 Warp", "Streaming Multiprocessor", "Warp", "SIMT", "Warp Scheduler", "流多处理器"]
synergies:
  - { id: "gpu-occupancy", note: "单个 SM 上驻留足够多的活跃 Warp 才能掩盖长访存延迟" }
  - { id: "latency-hiding", note: "零开销 Warp 切换是 GPU 吞吐优先架构的根基" }
  - { id: "cuda-programming", note: "Thread Block / Warp 划分直接映射到 SM 硬件调度单元" }
---
# SM & Warp

Streaming Multiprocessor（SM）是 NVIDIA GPU 的核心计算单元，每个 SM 内部通过 Warp Scheduler 以 32 个线程为一组（Warp）按 SIMT 模型并行调度执行指令。

## 执行层次与硬件映射

GPU 由数十至上百个独立 SM（如 H100 为 132 个 SM、B200 为 148 个 SM）构成。软件编写的线程按 **Grid → Thread Block（CTA）→ Warp（32 线程）** 三层组织，经硬件调度器逐级映射到物理计算单元：

```mermaid
flowchart LR
    G["Grid (单次 Kernel 启动)"] -->|"按 Block 分发"| SM["SM 流多处理器 (如 H100 132个)"]
    SM -->|"4个 Warp Scheduler"| W["Warp (32线程 SIMT)"]
    W -->|"标量/控制指令"| CC["CUDA Core / INT32 / SFU"]
    W -->|"矩阵乘加指令"| TC["Tensor Core (MMA / WGMMA)"]
    SM ---|"片上共享"| MEM["Register File (256 KB) + SRAM / L1"]
```

每个 SM 内部被细分为 **4 个 Sub-partition（处理块）**，每个 Sub-partition 配备独立的 Warp Scheduler、指令发射器、寄存器切片和 Tensor Core。由于所有活跃 Warp 的寄存器上下文常驻在片上 256 KB 寄存器文件中，Warp Scheduler 可以在 **0 个时钟周期的上下文切换代价** 下，每个周期从就绪队列里挑选下一个 Warp 发射指令。

## 关键物理规格对照

| 硬件维度 | Ampere (SM80) | Hopper (SM90) | Blackwell (SM100/103) | 推理核函数含义 |
| --- | --- | --- | --- | --- |
| 每 Warp 线程数 | 32 | 32 | 32 | SIMT 最小执行与调度粒度 |
| 每 SM 最大活跃 Warp | 64 (2048 线程) | 64 (2048 线程) | 64 (2048 线程) | 决定延迟隐藏的并发上限 |
| 每 SM 寄存器文件 | 256 KB (65,536×32b) | 256 KB (65,536×32b) | 256 KB + TMEM | 寄存器用超会直接削减活跃 Block 数 |
| Warp 调度器 / SM | 4 | 4 | 4 | 每周期最多并发发射 4 条 Warp 指令 |

## 推理优化关注点

- **Warp Divergence（分支发散）**：同一 Warp 的 32 个线程共享同一程序计数器（PC），遇到 `if/else` 分支发散时，硬件通过执行掩码（Predicate Mask）串行跑完所有分支路径，有效吞吐减半。在 MoE 路由与变长序列（Ragged Batch）处理中应尽量按专家或块对齐分组。
- **Wave Quantization（波次量化尾效应）**：若 GPU 有 132 个 SM，某算子启动了 140 个 Thread Block（且每 SM 仅能驻留 1 个 Block），则第一波 132 个 SM 满载、第二波仅 8 个 SM 工作，整体算力利用率瞬间腰斩。Decode 小 Batch 场景需通过 **Split-K / FlashDecoding** 拆出足够多的 Block 填满全部 SM。

::: tip 排障信号（Nsight Compute）
在 NCU 报告中若看到 `SM Busy` 与 `Compute (SM) Throughput` 偏低，但单 Block 运行极快，优先检查 `Grid Size` 是否远小于物理 SM 数（或刚好略微超出 SM 数的整数倍导致严重 Tail Wave）。
:::

## 参考资料

- [Modal GPU Glossary — Streaming Multiprocessor（CC BY 4.0）](https://modal.com/gpu-glossary/device-hardware/streaming-multiprocessor)
- [Modal GPU Glossary — Warp（CC BY 4.0）](https://modal.com/gpu-glossary/device-software/warp)
