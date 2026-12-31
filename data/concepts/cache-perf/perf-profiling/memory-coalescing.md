---
status: Verified
category: concept/cache-perf/perf-profiling
categories: ["concept/hardware-interconnect/memory-hierarchy"]
title_zh: "访存合并与 Bank 冲突"
short_title: "Mem Coalescing"
aliases: ["Memory Coalescing", "Bank Conflict", "访存合并", "存储体冲突", "Bank 冲突"]
---
# Memory Coalescing

访存合并（Memory Coalescing）指同一 Warp 内 32 个线程访问连续对齐的 HBM 地址从而合并为极少数缓存行事务；Bank Conflict 则是片上 Shared Memory 多线程同时撞击同一存储体导致的串行化停顿。

## 为什么“访存形态”决定 4×–8× 有效带宽差距

GPU 内存控制器并非按单个 `float16`（2B）去读 HBM，而是以 **32 字节扇区（Sector）** 和 **128 字节缓存行（Cache Line）** 为最小物理事务粒度。同一 Warp 内 32 个线程同时发起全局访存指令时，内存子系统会尝试把这 32 个地址合并（Coalesce）为尽量少的 32B 事务：

```mermaid
flowchart LR
    subgraph GOOD["合并访问 (Coalesced · 100% 带宽利用率)"]
        T1["Lane 0..31 访问连续 FP32 (addr + 0..124)"] --> S1["合并为 1 条 128B Cache Line (4个 32B Sector)"]
    end
    subgraph BAD["跨步离散访问 (Strided · 仅 12.5% 利用率)"]
        T2["Lane 0..31 按大步长跳读 (stride = 32B)"] --> S2["分裂为 32 条独立 32B Sector (读1024B仅用128B)"]
    end
```

| 访存模式（Warp 32 线程各读 4B = 128B 有效载荷） | 触发 32B Sector 数 | HBM 实际传输量 | 有效带宽利用率 |
| --- | --- | --- | --- |
| 连续对齐读取（Coalesced） | 4 Sectors | 128 B | **100%** |
| 整体偏移非对齐（Misaligned by 16B） | 5 Sectors | 160 B | 80% |
| 大跨步跳读（Stride $\ge 32\text{B}$，如按列读行主序矩阵） | 32 Sectors | 1,024 B | **12.5%（8× 带宽蒸发）** |

## 片上侧：Shared Memory Bank Conflict 与 Swizzle

片上 Shared Memory 物理上切分为 **32 个 4 字节宽的 Bank**：地址 `word_idx` 落在 `word_idx % 32` 号 Bank 上。
- **无冲突**：32 个线程访问 32 个不同 Bank（或广播读同一地址），单周期完成。
- **$N$-way 冲突**：若 $N$ 个线程访问同一 Bank 的不同地址（典型例子：按列读取宽为 32 的二维矩阵），硬件被迫串行化为 $N$ 个周期，片上带宽瞬间跌至 $1/N$。
- **工程解法**：传统做法在每行末尾加 1–4 个元素 **Padding**；现代 CUTLASS / TMA 核函数统一使用 **XOR Swizzle**（对列号异或行号低位），在不浪费任何 1 字节 SRAM 的前提下实现行读、列读双方向零冲突。

## 推理核函数排障要点

- **Paged KV Cache 内存布局**：分页 KV Cache（如 `HND` vs `NHD` 与 `head_dim` 向量化打包）必须让相邻线程沿最内维连续读取 128-bit（`float4` / `ld.global.v4`），否则 Decode 阶段的 Attention 核函数会出现严重非合并访存。
- **量化反量化权重排布**：W4A16 / FP4 / INT4 权重要预先做 **Interleaved / Marlin Layout** 离线重排，让 Warp 读入后只需极少位运算即可直接送入 Tensor Core，避免现场跨步解包。

::: tip Nsight Compute 黄金指标
检查 `L1/TEX Cache -> Global Load Efficiency` 与 `Sectors Per Request`：若 32 线程各读 FP32 时 `Sectors/Req` 远大于 4（如达到 16–32），说明出现了严重的非合并访存；若 `Shared Load Bank Conflicts` 居高不下，则需引入 Padding 或 XOR Swizzle。
:::

## 参考资料

- [Modal GPU Glossary — Memory Coalescing（CC BY 4.0）](https://modal.com/gpu-glossary/performance/memory-coalescing)
- [Modal GPU Glossary — Bank Conflict（CC BY 4.0）](https://modal.com/gpu-glossary/performance/bank-conflict)
