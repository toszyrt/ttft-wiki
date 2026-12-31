---
status: Verified
category: concept/hardware-interconnect/memory-hierarchy
categories: ["concept/cache-perf/perf-profiling"]
title_zh: "片上共享内存"
short_title: "SRAM / ShMem"
aliases: ["SRAM", "Shared Memory", "共享内存", "Register File", "片上内存", "L1 Cache"]
---
# SRAM / Shared Memory

SRAM 是位于 GPU 芯片内部（On-Chip）的高速片上存储，包含寄存器文件、L1 缓存与可编程共享内存（Shared Memory），带宽比片外 HBM 高一个数量级以上。

## GPU 存储金字塔（从寄存器到主机内存）

理解 GPU 推理优化的第一定律是：**离计算单元越近，带宽呈指数级飙升，而容量呈数量级萎缩**。一次算子融合能否带来 3×–5× 端到端提速，本质上取决于能否把中间张量“锁”在片上 SRAM 内，避免落盘到片外 HBM。

```mermaid
flowchart TD
    R["Register File (每 SM 256 KB · 最低延迟 ~1 cycle · 局部线程私有)"]
    S["Shared Memory / L1 (每 SM 最高 228 KB · ~30 cycles · 块内协作/Swizzle)"]
    L2["L2 Cache (全卡共享 50-128 MB · ~200 cycles · 跨 SM 复用)"]
    HBM["HBM3 / HBM3e (80-268 GiB · ~400-600 cycles · 2-8 TB/s)"]
    CPU["Host DRAM / HiCache (TB 级 · PCIe/NVLink C2C · 64-900 GB/s)"]
    R <--> S <--> L2 <--> HBM <--> CPU
```

| 存储层级 | 物理位置 | 典型带宽量级（以 H100/B200 级） | 典型容量 | 典型延迟 | 推理典型驻留数据 |
| --- | --- | --- | --- | --- | --- |
| **Register File** | SM 片上 | $>100$ TB/s（全卡聚合） | 256 KB / SM | ~1–2 cycles | GEMM 累加器、Online Softmax $(m, l)$ 状态 |
| **Shared Memory / L1** | SM 片上 | ~20–33 TB/s（全卡聚合） | 最高 228 KB / SM | ~20–30 cycles | $Q/K/V$ 分块 Tile、权重块、Swizzle 缓冲 |
| **L2 Cache** | 芯片片上共享 | ~10–12 TB/s | 50–128 MB | ~200 cycles | 热点共享权重、跨 Block 复用激活 |
| **HBM（Global Memory）** | 封装内片外堆叠 | 3.35–8.0 TB/s | 80–268 GiB | ~400–600 cycles | 完整模型权重、Paged KV Cache 池 |

## 推理优化关注点

- **FlashAttention 的本质是 IO-Aware Tiling**：标准注意力需要把 $O(N^2)$ 的分数矩阵 $S = QK^T$ 与 $P = \text{softmax}(S)$ 写回 HBM 再读出；FlashAttention 将 $Q, K, V$ 切成刚好塞进每 SM 100–200 KB Shared Memory 的分块，配合 Online Softmax 统计量驻留寄存器，将 HBM 访存复杂度从 $O(N^2)$ 降至 $O(N)$。
- **动态共享内存与容量上限**：Hopper / Blackwell 每个 SM 拥有 256 KB 统一片上 SRAM（L1 + Shared Memory），其中最多 **228 KB** 可分配给 Shared Memory（超过 48 KB 需显式调用 `cudaFuncSetAttribute`）。如果单个 Block 申领了 220 KB Shared Memory，则每个 SM 只能同时驻留 1 个 Block，直接限制 Occupancy。
- **Shared Memory 32-Bank 结构**：片上共享内存按 4 字节（32-bit）步长交错划分在 **32 个独立 Bank** 中，只有消除 Bank Conflict（例如使用 TMA Swizzle 或 Padding）才能跑出标称的几十 TB/s 片上带宽。

## 参考资料

- [Modal GPU Glossary — Shared Memory（CC BY 4.0）](https://modal.com/gpu-glossary/device-software/shared-memory)
- [Modal GPU Glossary — Memory Hierarchy（CC BY 4.0）](https://modal.com/gpu-glossary/device-hardware/gpu-ram)
