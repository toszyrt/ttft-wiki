---
status: Verified
category: concept/cache-perf/kv-caching
categories: ["concept/serving-scheduling/parallel-topology"]
title_zh: "前缀缓存复用"
aliases: ["Prefix Caching", "Prefix Cache", "Prompt Cache", "RadixAttention", "Radix Cache", "Radix Tree", "Radix 树", "前缀缓存", "前缀复用", "缓存命中", "缓存命中率"]
requires:
  - { id: "kv-cache", note: "复用已有上下文块级 KV 避免重复 Prefill" }
synergies:
  - { id: "sgl-router", note: "将相同前缀路由至已缓存节点，成倍放大命中率" }
  - { id: "hicache", note: "把热点前缀溢出到主机内存与 NVMe，突破显存容量墙" }
  - { id: "sglang", note: "原生 RadixAttention 自动管理前缀树复用" }
---
# Prefix Caching

Prefix Caching（前缀缓存复用）将多轮对话或共享 System Prompt / 工具定义的公共前缀 KV Cache 保留在显存或分层存储中，后续请求命中相同前缀时直接跳过重复 Prefill 计算。

## SGLang RadixAttention 机制

SGLang 使用基数树（Radix Tree）组织所有已缓存的 token 序列块，并配合 LRU 淘汰策略管理显存：

- **高收益场景**：多轮 Agent 轨迹（如 AgentX 256K）、代码库问答、超长固定系统提示词与 Few-shot 模板，缓存命中率往往可达 **90%–96%**。
- **与成本测算直接挂钩**：高前缀命中不仅大幅缩短 TTFT、释放 Prefill 算力，在外部 API 定价体系中也会显著拉低加权输入单价。

## 工程注意事项

前缀必须**逐 token 完全一致**才能命中。业务侧切忌在 System Prompt 开头插入变化的时间戳或随机 Request ID，否则会导致整条前缀缓存失效。

## 参考资料

- [SGLang 论文：RadixAttention](https://arxiv.org/abs/2312.07104)
- [vLLM Automatic Prefix Caching](https://docs.vllm.ai/en/stable/features/automatic_prefix_caching.html)
