---
status: Verified
category: concept/cache-perf/eval-metrics
categories: ["concept/serving-scheduling/batching-paging"]
short_title: "TTFT / TPOT"
aliases: ["TTFT", "TPOT", "ITL", "首字延迟", "首 Token 延迟"]
---
# TTFT / TPOT / ITL

大模型在线推理最核心的三类延迟指标，用于刻画用户从发出请求到读完回答全过程的交互流畅度。

## 指标定义与官方统计字段

在本站统一的 AgentX（AIPerf）官方脚本口径下，直接读取 `profile_export_aiperf.json` 中的对应分位数：

| 指标 | 全称与含义 | 官方导出字段 | 工程关注点 |
| --- | --- | --- | --- |
| **TTFT** | Time To First Token，首字延迟（含排队 + 路由 + KV 回读 + Prefill） | `time_to_first_token.p95 / p99` | Agent 多轮长上下文最容易爆的指标，通常要求 P95 ≤ 5 s |
| **TPOT** | Time Per Output Token，平均单输出 token 耗时 | `inter_token_latency.p95 / p99` | 决定阅读流式输出的丝滑程度，通常要求 P95 ≤ 30–40 ms |
| **ITL** | Inter-Token Latency，相邻两个输出 token 的间隔 | `inter_token_latency` | 暴露 Decode 阶段因 Prefill 抢占或 GC 导致的卡顿抖动 |

## 为什么必须同时看 P95 和 P99

均值或 P50 容易掩盖缓存未命中、L3 回读阻塞或突发 300s 流量峰值造成的长尾卡顿；只有同时盯住正式全段的 **TTFT P95/P99** 与 **TPOT P95/P99**，才能真实反映线上体验。

::: tip 压测防失真提醒
- **区分 TPOT 与 ITL**：TPOT 是整条回复的平均每 token 生成耗时，容易把中间一次长达 2 秒的卡顿摊平；只有同时监控 **ITL P99**，才能揪出 Prefill 抢占、L3 同步阻塞或 Python GC 引起的瞬间卡死。
- **切勿在冷缓存下对比热缓存结果**：同一套方案在 0% 命中与 95% 命中下的 TTFT 可相差 10 倍，报告中必须同时标明实测 `cache_hit_rate`。
:::

## 参考资料

- [AgentX Harness 官方指标定义](https://github.com/SemiAnalysisAI/agentx-harness/blob/master/docs/metrics-reference.md)
- [NVIDIA Technical Blog — LLM Inference Benchmarking: Fundamental Concepts](https://developer.nvidia.com/blog/llm-inference-benchmarking-fundamental-concepts/)
