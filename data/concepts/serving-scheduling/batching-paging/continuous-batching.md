---
status: Verified
category: concept/serving-scheduling/batching-paging
categories: ["concept/cache-perf/eval-metrics"]
title_zh: "连续批处理"
short_title: "Cont. Batching"
aliases: ["Continuous Batching", "In-flight Batching", "Iteration-level Scheduling", "连续批处理", "持续批处理", "动态组批"]
synergies:
  - { id: "chunked-prefill", note: "避免新到达的长提示词在同批中阻塞 Decode 迭代" }
  - { id: "throughput-concurrency", note: "消除静批尾部空转，显著抬升系统总吞吐" }
---
# Continuous Batching

Continuous Batching（又称 Iteration-Level Scheduling 或 In-flight Batching）在每个单步解码迭代粒度动态调整批次：只要有请求生成 EOS 结束，下一迭代立即插入新到达请求，彻底消除静态批处理的木桶等待气泡。

## 与静态批处理（Static Batching）的差异

静态批处理必须等批次内最长序列完全结束才能释放槽位并启动下一批，GPU 在尾部阶段严重空转。连续批处理将“请求级调度”降维到“迭代级调度”，通常可带来数倍至十倍以上的吞吐提升，并与 Chunked Prefill 配合控制尾延迟。

::: tip 调度器调参笔记
- **`max_running_requests` 不是越大越好**：放进过多并发请求会把 KV Cache 水位顶到触发频繁抢占（Preemption / Swap-out），吞吐不升反降且 P99 延迟雪崩。
- **关注调度开销**：当单步 Decode 仅 10–15 ms 时，Python 侧循环调度与组批开销会直接吃掉 10%–20% 吞吐，配合零开销异步调度（Zero-Overhead Scheduler）与 CUDA Graph 至关重要。
:::

## 参考资料

- [Orca: A Distributed Serving System for Transformer-Based Generative Models (OSDI 2022)](https://www.usenix.org/conference/osdi22/presentation/yu)
