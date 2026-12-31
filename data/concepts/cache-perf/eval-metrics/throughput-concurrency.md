---
status: Verified
category: concept/cache-perf/eval-metrics
categories: ["concept/serving-scheduling/batching-paging"]
title_zh: "吞吐量与并发"
short_title: "Throughput"
aliases: ["吞吐量与并发", "吞吐量", "TPS", "TPM", "RPS", "输出吞吐", "输入吞吐", "总吞吐", "并发数", "并发度", "最大并发", "Token Throughput"]
---
# Throughput & Concurrency

吞吐量（Throughput）衡量推理系统在单位时间内产出的总工作量，常见口径包括输出/输入每秒 token 数（Output / Input TPS）、每分钟 token 数（TPM）与每秒请求数（RPS）。根据利特尔法则，提升并发请求数可摊薄权重访存开销以拉高吞吐，但当系统接近饱和拐点时会伴随排队激增与单请求延迟恶化。

## 吞吐—延迟帕累托前沿

推理调优的核心不是孤立追求最大 TPS，而是在满足 TTFT / TPOT SLO（Goodput）的前提下，把单机或集群推到吞吐—延迟曲线的最优拐点。

## 参考资料

- [NVIDIA Technical Blog — LLM Inference Benchmarking: Fundamental Concepts](https://developer.nvidia.com/blog/llm-inference-benchmarking-fundamental-concepts/)
- [Wikipedia — Throughput](https://en.wikipedia.org/wiki/Throughput)
