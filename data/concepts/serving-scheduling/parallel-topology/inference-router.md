---
status: Verified
category: concept/serving-scheduling/parallel-topology
categories: ["concept/cache-perf/kv-caching"]
title_zh: "推理路由"
short_title: "Router"
aliases: ["推理路由", "推理网关", "路由策略", "负载均衡", "Load Balancing", "Cache-Aware Routing", "推理路由器"]
---
# Inference Router

推理路由位于客户端与多实例/多 DP Rank 推理集群之间，负责在“最大化前缀缓存命中率（Cache Affinity）”与“防止单实例排队过载（Load Balancing）”之间做动态权衡，并在 PD 分离架构下协同编排 Prefill 与 Decode 节点配对。

## 主流策略演进

- **Round-Robin / Least-Requests / Power-of-Two (P2C)**：只看负载，简单稳定，但会打散同一会话的 KV 前缀缓存。
- **Cache-Aware 路由**：通过近似前缀树（如 SGLang Model Gateway / SMG 原生路由）、主动缓存查询或实时 KV 事件索引（如 NVIDIA Dynamo）将同前缀请求导向持有缓存的 Worker，同时在负载失衡超过阈值时自动切换为负载均衡。

详见相关词条 sgl-router 与 NVIDIA Dynamo。

## 参考资料

- [SGLang Router Documentation](https://docs.sglang.ai/router/router.html)
- [NVIDIA Dynamo — KV-Aware Smart Router Architecture](https://docs.nvidia.com/dynamo/)
