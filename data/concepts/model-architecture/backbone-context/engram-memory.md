---
status: Verified
category: concept/model-architecture/backbone-context
categories: ["concept/cache-perf/kv-caching"]
title_zh: "Engram 条件记忆"
aliases: ["Engram", "Engram 条件记忆", "条件记忆"]
synergies:
  - { id: "moe", note: "将静态事实查表从计算专家中剥离，与稀疏 MoE 互补提效" }
  - { id: "model:deepseek/deepseek-v4-1-flash", note: "在 L1 / L14 层内嵌 Engram O(1) 条件记忆查表" }
  - { id: "nvlink", note: "多卡模式下可通过 GPU peer_read 零拷贝共享记忆表" }
---
# Engram Memory

Engram 是 DeepSeek 提出的条件记忆（Conditional Memory）稀疏模块，作为与 MoE 互补的新稀疏维度，通过现代化的 O(1) 可扩展 N-gram 查表将静态知识检索从动态前馈计算中剥离；在生产部署时需规划其 GPU 驻留或高速 Peer Read / 主机内存访问路径以避免查表拖慢解码主循环。

## 推理部署要点

- 在单机与双机 B300 方案中，通常配置 `engram: gpu / peer_read` 以避免查表延迟拖慢解码主循环。
- 规划显存预算时需把 Engram 查表体积与主干权重一并计入静态内存占用。

## 参考资料

- [Conditional Memory via Scalable Lookup: A New Axis of Sparsity for Large Language Models (DeepSeek, arXiv:2601.07372)](https://arxiv.org/abs/2601.07372)
