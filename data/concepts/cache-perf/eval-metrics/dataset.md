---
status: Verified
category: concept/cache-perf/eval-metrics
title_zh: "评测数据集"
short_title: "Eval Dataset"
aliases: ["数据集", "评测数据集", "Benchmark Dataset", "压测数据集"]
synergies:
  - { id: "eval-protocol", note: "固定数据集配对固定测试协议，才能横向对比不同引擎与硬件" }
  - { id: "dataset:agentx", note: "256K 多轮高前缀复用 Agent 开源压测基准" }
---
# Evaluation Dataset

评测数据集定义了大模型推理压测所使用的真实提示词分布、多轮对话轨迹、上下文长度与前缀复用特征，是横向对比推理吞吐与延迟的前提基准。

## 为什么必须对齐数据集

不同数据集的输入输出长度比、前缀共享率（Cache Hit Rate）与并发到达规律差异极大。合成固定长度样本适合算子微基准，而多轮 Agent 真实轨迹回放（如 [AgentX 256K](/datasets/agentx/)）才能真实考验 KV Cache 分层、路由亲和与尾延迟控制能力。

## 收录的公开数据集

- [AgentX 256K](/datasets/agentx/)：SemiAnalysis 官方多轮 Agent 真实轨迹回放数据集（393 条完整多轮轨迹，最长 256K token）。

## 相关概念

评测数据集需配合统一的评测协议（900s / 3600s）、TTFT / TPOT 与 Goodput 门槛联合解读。

## 参考资料

- [MLCommons MLPerf Inference Documentation](https://docs.mlcommons.org/inference/)
- [SemiAnalysis AgentX Harness](https://github.com/SemiAnalysisAI/agentx-harness)
