---
status: Verified
category: concept/serving-scheduling/engines-runtime
categories: ["concept/cache-perf/eval-metrics"]
title_zh: "推理自动调优"
short_title: "Autotuning"
aliases: ["推理自动调优", "自动调优", "Autotune"]
requires:
  - { id: "eval-protocol", note: "需要统一负载、SLO 门槛与重复复测协议判定优劣" }
synergies:
  - { id: "sglang", note: "自动搜索并发、Chunked Prefill、CUDA Graph 与缓存参数" }
  - { id: "kernel-patch", note: "结合候选算子内核与热重载机制自动筛选最优实现" }
  - { id: "goodput", note: "以联合 SLA 达标下的最大吞吐作为优化目标函数" }
---
# Inference Autotuning

推理自动调优系统在给定模型、GPU 机型、真实业务负载与 TTFT / TPOT 联合 SLA 约束下，通过黑盒贝叶斯优化（如 Open Source Vizier / Optuna）或 LLM Agent 自动探索引擎配置、并行拓扑与候选算子参数，产出可复现的最优部署方案。

## 两类典型自动调优范式

- **服务参数级调优**：通过 `ask() / tell()` 驱动 Sweep 与 Trial 循环，结合贝叶斯优化（GP Bandit / Vizier）与自动化压测客户端（如 NVIDIA AIPerf）探测并发上限，系统搜索 `chunked_prefill_size`、`max_running_requests`、`cuda_graph_max_bs` 与缓存开关组合。
- **算子与内核级调优**：针对特定模型形状与 GPU 架构（如 GEMM Tile 尺寸、Triton `num_warps` / `num_stages` 或候选融合内核），在隔离微基准与端到端服务压测间进行对照筛选，避免单算子提速但端到端退化。

::: tip 自动调优避坑经验
- **强基线优先**：从经过验证的强 Baseline 起步配合约束搜索，收敛效率远高于无约束全局随机搜索。
- **防假阳性晋升**：单次 A/B 测出 1%–2% 吞吐增益极易受 GPU 频率热漂移或请求到达噪声影响，关键晋升建议采用对称 ABBA 或固定工作量复测确认。
:::

## 参考资料

- [Open Source Vizier: Distributed Infrastructure and API for Blackbox Optimization (arXiv:2207.13676)](https://arxiv.org/abs/2207.13676)
- [The Vizier Gaussian Process Bandit Algorithm (Google DeepMind, arXiv:2408.11527)](https://arxiv.org/abs/2408.11527)
