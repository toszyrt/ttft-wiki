---
status: Verified
category: concept/cache-perf/perf-profiling
categories: ["concept/hardware-interconnect/compute-arch"]
title_zh: "延迟隐藏"
aliases: ["Latency Hiding", "延迟隐藏", "Little's Law", "利特尔法则", "Warp Stall"]
---
# Latency Hiding

延迟隐藏（Latency Hiding）是 GPU 吞吐优先架构的核心哲学：不在单线程上做复杂分支预测，而是通过足够多的并发 Warp 与在途异步请求覆盖数百周期的 HBM 访存延迟。

## 利特尔法则（Little's Law）的定量直觉

CPU 花费大片芯片面积做分支预测、乱序执行和超大缓存以降低**单线程延迟**；GPU 则把面积全部换成算术单元与多组 Warp 调度器，靠海量并发请求“淹没”长达数百周期的 HBM 往返时间：

$$\text{所需在途字节数（In-Flight Bytes）} = \text{硬件带宽（Bandwidth）} \times \text{访存延迟（Latency）}$$

以 **H100 SXM**（HBM3 带宽 $3.35\text{ TB/s}$，HBM 访存延迟 $\approx 400\text{ ns}$）为例：
- 要让 HBM 带宽跑满，全卡任意时刻必须在途维持 $3.35\text{ TB/s} \times 400\text{ ns} \approx 1.34\text{ MB}$ 的未决内存事务；
- 均摊到 132 个 SM 上，每个 SM 需要维持约 **10.2 KB** 的并发在途访存——若每线程仅发起一次 16B（`float4`）加载，单 SM 至少需要 **20 个活跃 Warp** 同时处于在途状态才能打满带宽。

```mermaid
flowchart LR
    subgraph W0["Warp 0 时间轴"]
        A1["发 HBM 读"] --> A2["等待 ~400 cycles (Long Scoreboard Stall)"] --> A3["收到数据计算"]
    end
    subgraph W1["Warp 1..N 穿插执行 (0周期切换)"]
        B1["Warp 1 计算"] --> B2["Warp 2 发读"] --> B3["Warp 3 Tensor Core"]
    end
```

## 两大隐藏手段与推理核函数实践

1. **线程级并发（TLP / Occupancy）**：在 SM 上同时驻留多个 Warp；当 Warp 0 因等待 HBM 数据触发 `Stall Long Scoreboard` 时，Warp Scheduler 零开销切到 Warp 1 发射指令。
2. **指令级并发与软件流水线（ILP / Multi-Stage Pipelining）**：即便 Occupancy 不高，单个 Warp 也能通过 **双缓冲 / 多级环形缓冲（$N$-stage Pipeline）** 在算第 $k$ 块数据时提前用 TMA / `cp.async` 预取第 $k+1, k+2$ 块，让访存和 Tensor Core 计算完全重叠。

::: tip Nsight Compute 诊断口诀
查看 NCU 的 **Warp State Statistics**：
- `Stall Long Scoreboard` 占比最高 → 等待全局 HBM 数据，优先查访存合并、加大 Multi-Stage 预取深度或提高向量化宽度（`128-bit load`）；
- `Stall Short Scoreboard` / `Stall MIO Throttle` → 片上共享内存或特殊函数队列堵车，查 Bank Conflict；
- `Stall Barrier` → 块内 `__syncthreads()` 等待不均衡，检查负载切分或换用异步 `mbarrier`。
:::

## 参考资料

- [Modal GPU Glossary — Latency Hiding（CC BY 4.0）](https://modal.com/gpu-glossary/performance/latency-hiding)
- [Modal GPU Glossary — Warp Stall（CC BY 4.0）](https://modal.com/gpu-glossary/performance/warp-stall)
- [Wikipedia — Little's law](https://en.wikipedia.org/wiki/Little%27s_law)
