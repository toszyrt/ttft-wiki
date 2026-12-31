---
status: Verified
category: concept/cache-perf/eval-metrics
title_zh: "评测协议"
short_title: "Eval Protocol"
aliases: ["测试方法", "评测协议", "评测标准", "验收口径", "Benchmark Protocol"]
synergies:
  - { id: "goodput", note: "统一并发模型、统计窗口与 SLO 阈值以测量真实有效吞吐" }
  - { id: "protocol:agentx-3600s", note: "长稳 3600s 上线验收协议" }
---
# Evaluation Protocol

评测协议规范了压测工具版本、预热剔除、正式统计窗口时长（如 900s 迭代调优 / 3600s 上线验收）、并发加载方式与错误率门槛，保证不同方案与提交间的性能数据可复现、可横比。

## 常用公开评测协议

- [AgentX 官方 900s 全程（迭代调优）](/protocols/agentx-900s/)：用于参数调优与内核/路由 A/B 对照。
- [AgentX 官方 3600s 全程（上线验收）](/protocols/agentx-3600s/)：用于长稳性能验收与正式回本测算。

## 口径红线

严禁人为截取峰值片段替代全程统计；引擎或配置发生实质变更时，必须重新跑测并关联新实测记录，禁止拿旧数据凑数。

## 参考资料

- [MLCommons MLPerf Inference Rules & Scenarios](https://docs.mlcommons.org/inference/)
- [NVIDIA Technical Blog — LLM Inference Benchmarking: Fundamental Concepts](https://developer.nvidia.com/blog/llm-inference-benchmarking-fundamental-concepts/)
