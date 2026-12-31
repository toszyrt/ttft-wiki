---
status: Verified
category: concept/cache-perf/eval-metrics
categories: ["concept/cache-perf/perf-profiling"]
title_zh: "有效吞吐与 SLO"
aliases: ["Goodput", "有效吞吐", "SLO", "SLA", "SLO 达标吞吐", "联合达标率"]
requires:
  - { id: "ttft-tpot", note: "同时满足 TTFT 与 TPOT/ITL 尾延迟阈值的请求才计入有效吞吐" }
  - { id: "latency-tail", note: "以 P95 / P99 分位约束替代平均延迟，防止长尾雪崩" }
synergies:
  - { id: "cost-roi", note: "唯有 SLO 达标的 Goodput 才能转化为真实的线上计费收入" }
---
# Goodput & SLO

Goodput 指在严格满足预设服务等级目标（SLO，如 TTFT P95 与 TPOT P95 均不超限）前提下，系统每秒能够稳定完成的请求或 token 吞吐，是衡量线上推理经济性的真实指标。

## 为什么不能只看裸吞吐（Raw Throughput）

一味拉高并发或无节制排队可以让总输出 TPS 看起来很高，但会导致首字延迟（TTFT）飙升至数十秒、用户体感卡顿。DistServe 与 AgentX 验收体系均强调以 **SLO 约束下的 Goodput** 作为方案横评与回本测算的准入门槛。

## 参考资料

- [DistServe: Disaggregating Prefill and Decoding for Goodput-optimized LLM Serving (OSDI 2024)](https://arxiv.org/abs/2401.09670)
- [Wikipedia — Service-level agreement (SLA / SLO)](https://en.wikipedia.org/wiki/Service-level_agreement)
