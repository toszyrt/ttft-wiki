---
status: Verified
category: concept/cache-perf/eval-metrics
categories: ["concept/cache-perf/perf-profiling"]
title_zh: "尾延迟"
short_title: "Tail Latency"
aliases: ["尾延迟", "Tail Latency", "P95", "P99", "SLA 延迟", "长尾延迟"]
---
# Tail Latency (P95 / P99)

尾延迟（Tail Latency）指请求响应时间分布的高分位数（典型为 P95、P99 与 P99.9）而非均值。正如 Jeffrey Dean 与 Luiz Barroso 在《The Tail at Scale》中所指出的，分布式系统中的队列偏斜、长提示词阻塞或偶发抖动在规模放大后会迅速主导用户体验，因此在线推理验收严格以 TTFT / TPOT 的尾延迟分位为准。

## 尾延迟典型诱因

- 未开启 Chunked Prefill 导致超长输入抢占解码步；
- DP Rank 间路由负载不均或短时间突发流量排队；
- KV Cache 显存耗尽触发请求重算（Recomputation）或 L3 同步回读阻塞。

## 参考资料

- [Jeffrey Dean & Luiz André Barroso — The Tail at Scale (CACM 2013)](https://cacm.acm.org/magazines/2013/2/160173-the-tail-at-scale/fulltext)
- [Wikipedia — Latency (engineering)](https://en.wikipedia.org/wiki/Latency_(engineering))
