---
status: Verified
category: concept/cache-perf/perf-profiling
categories: ["concept/hardware-interconnect/compute-arch"]
title_zh: "SM 占用率"
aliases: ["Occupancy", "SM 占用率", "GPU Occupancy", "活跃 Warp"]
---
# SM Occupancy

Occupancy 是 SM 上当前处于活跃状态的 Warp 数量与硬件支持最大 Warp 数之比，反映了 GPU 通过多 Warp 切换隐藏访存延迟的可用并发储备。

## 三大资源天花板决定上限

每个 SM 的总硬件资源是固定的，单个 Thread Block 申请的任何一种资源超标，都会通过“木桶短板效应”把同时驻留的活跃 Block / Warp 数压低：

$$\text{Theoretical Occupancy} = \frac{\text{Active Warps per SM}}{\text{Max Warps per SM (如 64)}}$$

```mermaid
flowchart LR
    B["Thread Block 配置"] --> R["寄存器上限: 65,536 regs / SM"]
    B --> S["共享内存上限: 最高 228 KB / SM"]
    B --> W["块数量上限: 32 Blocks / 64 Warps"]
    R --> MIN["取三者最小值 -> 实际驻留 Active Warps"]
    S --> MIN
    W --> MIN
```

| 限制因素（以 H100 SM90 为例） | SM 硬上限 | 典型“断崖”示例 |
| --- | --- | --- |
| **寄存器文件** | 65,536 × 32-bit 寄存器 | 每线程用 32 regs 可达 100% Occupancy；一旦涨到 **65 regs**（比 64 多 1 个），活跃线程直接跌至 $\le 50\%$ |
| **Shared Memory** | 228 KB / SM | 每 Block 申请 120 KB 时，SM 最多塞进 1 个 Block（$2 \times 120 > 228$） |
| **Block 尺寸** | 32 Blocks & 64 Warps / SM | 若每 Block 仅设 32 线程（1 Warp），即便塞满 32 个 Block 也只能达到 50% Occupancy |

## 常见误区：为什么“满 Occupancy”反而可能更慢？

::: warning 别把 100% Occupancy 当唯一优化目标
在经典 CUDA 教程中常强调拉高 Occupancy，但在现代大模型推理核函数（FlashAttention、CUTLASS GEMM、DeepGEMM）里，**25%–50% Occupancy 跑满 90%+ Tensor Core 算力是常态**：
- **更大的片上 Tile 复用**：把寄存器和 Shared Memory 集中喂给 1–2 个大 Block，可以让每个加载进 SRAM 的权重元素被复用 $2\times$–$4\times$ 次，直接降低 HBM 流量。
- **指令级并行（ILP）与多级流水**：配合 TMA 异步预取与 WGMMA，单 Warp 内即可发射多条无依赖异步指令，不再完全依赖堆砌海量 Warp 来遮盖延迟。
- **反例（纯 Memory-Bound 逐元素算子）**：对于 RMSNorm、RoPE、SwiGLU 或小 Batch KV 拷贝等低算术强度算子，高 Occupancy 依然关键，因为需要足够的活跃 Warp 发射在途 HBM 读请求。
:::

## 参考资料

- [Modal GPU Glossary — Occupancy（CC BY 4.0）](https://modal.com/gpu-glossary/performance/occupancy)
- [CUDA C++ Best Practices Guide — Occupancy](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/)
