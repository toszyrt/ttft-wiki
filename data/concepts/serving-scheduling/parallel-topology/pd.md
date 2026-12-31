---
status: Verified
category: concept/serving-scheduling/parallel-topology
categories: ["concept/cache-perf/kv-caching", "concept/hardware-interconnect/interconnect-comm"]
title_zh: "PD 分离"
short_title: "PD Disagg."
aliases: ["PD 分离", "PD", "Prefill-Decode 分离", "Prefill-Decode", "PD 路由", "分离架构", "Disaggregated Prefill"]
requires:
  - { id: "kv-cache", note: "需跨实例零拷贝迁移 KV 块" }
  - { id: "rdma", note: "跨机高带宽低延迟传输主干" }
synergies:
  - { id: "mooncake", note: "Transfer Engine 承担 P→D 异步 KV 传输" }
  - { id: "sgl-router", note: "前缀亲和路由避免冷 Prefill 击穿" }
  - { id: "hicache", note: "L2/L3 复用前缀减少 Prefill 算力占比" }
alternatives:
  - { id: "chunked-prefill", note: "同机混布下切分长 Prefill 缓解 Decode 抖动" }
---
# PD Disaggregation

Prefill-Decode 分离（PD Disaggregation）将算力受限的提示词预填充（Prefill）与显存带宽受限的自回归解码（Decode）解耦部署在独立 GPU 实例池上，消除两者共置干扰并独立配置最优并行切分与 SLO 预算，由高速 RDMA 引擎将 Prefill 产出的 KV Cache 传至 Decode 池继续生成。

## 如何读拓扑

在本站的方案里，P 和 D 分别表示两种实例。例如 B300 SXM6 的单机方案写作 1×P4 + 1×D4，表示一个四卡的输入处理实例和一个四卡的生成实例。双机方案用两个四卡 P 实例和一个八卡 D 实例。

## 如何比较

先对齐模型版本、数据集和统计窗口，再比较首字延迟、逐步生成延迟和吞吐。单独记录跨实例传输 KV Cache 的开销，避免把传输时间算进模型计算时间。

::: tip 调优与避坑笔记
- **配比核心（P:D 比例）**：长输入短输出（如 RAG、Agent 多轮长上下文）优先倾斜 Prefill 算力；长思考链（Reasoning）或长代码生成优先倾斜 Decode 带宽与显存池。
- **网络隔离**：生产环境中务必把 P→D 的 KV 传输与 L3 缓存回读分到独立 RoCE/IB 通道，否则突发长 Prefill 会把 Decode 的 KV 迁移链路打满导致 TTFT/TPOT 同步飙升。
:::

## 参考资料

- [vLLM 的分离式预填充说明](https://docs.vllm.ai/en/stable/features/disagg_prefill/)
- [DistServe: Disaggregating Prefill and Decoding for Goodput-optimized LLM Serving (OSDI 2024, arXiv:2401.09670)](https://arxiv.org/abs/2401.09670)
