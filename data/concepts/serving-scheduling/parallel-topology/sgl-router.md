---
status: Verified
category: concept/serving-scheduling/parallel-topology
categories: ["concept/cache-perf/kv-caching"]
title_zh: "缓存感知路由"
short_title: "SGLang Router"
aliases: ["SMG", "SGLang Router", "sgl-router", "sgl-model-gateway", "Cache-Aware Router", "Cache-Aware", "cache_aware", "缓存感知路由", "P2C", "power_of_two"]
synergies:
  - { id: "inference-router", note: "现代推理网关从随机均衡走向 KV 感知的典型实现" }
alternatives:
  - { id: "dynamo", note: "基于异步 KV 事件索引而非字符前缀预测树" }
---
# SGLang Router (SMG)

缓存感知路由（Cache-Aware Router，如 SGLang 的 sgl-router / sgl-model-gateway）在网关层维护各后端实例与 DP Rank 的前缀缓存拓扑，优先把具有相同上下文前缀的请求路由到已命中缓存的实例，同时在负载失衡时切回负载均衡策略。

## 常见路由策略对比

| 策略 | 核心逻辑 | 优势 | 潜在风险 |
| --- | --- | --- | --- |
| **Random / Round-Robin** | 均匀轮询或随机分发 | 实现最简单、无状态 | 破坏多轮会话前缀局部性，缓存命中率骤降 |
| **P2C（Power of Two Choices）** | 随机抽 2 个后端选负载更低者 | 抑制突发排队、延迟方差小 | 忽略 KV 前缀亲和性 |
| **Cache-Aware + Balanced** | 命中前缀走亲和节点；队列差超阈值则切均衡 | 兼顾高缓存命中率与低 TTFT P95 | 阈值（`load_gap` / `load_factor`）需结合业务实测标定 |

## DP-Aware 路由

在多卡数据并行（DP）架构下，启用 `dp_aware` 可直接按 DP Rank 维度的 `least_tokens` 或 `least_in_flight` 调度，避免某个 DP Rank 形成热点拖慢整机尾延迟。

::: tip 缓存亲和 vs 负载均衡拐点
- **防“热点雪崩”**：如果所有多轮 Agent 请求共享同一个长 System Prompt，纯前缀亲和会把流量全部打到同一台 Worker 导致排队爆炸；务必配置平衡因子（`balance_abs_threshold` / `balance_rel_threshold`）让过载时自动溢出并暖起备用副本。
- **网关与引擎模板对齐**：字符前缀树（SMG 原生）与 token block hash（Dynamo）对分词边界敏感，切忌在网关前后悄悄修改字段顺序或追加动态空白字符。
:::

## 参考资料

- [SGLang Router 文档](https://docs.sglang.ai/router/router.html)
