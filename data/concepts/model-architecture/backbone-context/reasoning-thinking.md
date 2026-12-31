---
status: Verified
category: concept/model-architecture/backbone-context
categories: ["concept/cache-perf/eval-metrics"]
title_zh: "思考模式与思维链"
short_title: "Reasoning / CoT"
aliases: ["思考模式", "Thinking", "Reasoning", "思维链", "CoT", "Reasoning Parser"]
synergies:
  - { id: "prefill-decode-phases", note: "思考链显著拉长输出 Token 数，使集群瓶颈明显偏向 Decode" }
  - { id: "speculative-decoding", note: "长 CoT 生成时靠 MTP/投机解码压低端到端思考等待时间" }
  - { id: "ttft-tpot", note: "需在业务侧区分首字响应（含思考）与正文首字延迟" }
---
# Reasoning & Thinking

思考模式（Test-Time Reasoning / Chain-of-Thought）通过强化学习激励模型在给出最终答案前展开长段内部思维链推理，显著提升数学、代码与复杂逻辑任务表现，同时大幅拉长 Decode 输出长度，将系统瓶颈进一步推向长序列解码带宽与流式思考标签解析。

## 推理服务关注点

- **输出占比暴涨**：思考模式使单请求输出 token 数从数百增至数千甚至上万，系统瓶颈进一步向 Decode 显存带宽与 KV Cache 容量倾斜。
- **流式解析（Reasoning Parser）**：引擎需配置对应的 `reasoning_parser`（如 `glm45` / `deepseek-r1`）与 `tool_call_parser`，将思考过程与正文/工具调用结构化拆流返回。

## 参考资料

- [DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning (arXiv:2501.12948)](https://arxiv.org/abs/2501.12948)
- [Chain-of-Thought Prompting Elicits Reasoning in Large Language Models (Wei et al., arXiv:2201.11903)](https://arxiv.org/abs/2201.11903)
