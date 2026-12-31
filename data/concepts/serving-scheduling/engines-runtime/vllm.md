---
status: Verified
category: concept/serving-scheduling/engines-runtime
aliases: []
synergies:
  - { id: "paged-attention", note: "vLLM 首创的分页 KV 显存管理核心引擎" }
  - { id: "continuous-batching", note: "与 Chunked Prefill 组合构成默认调度循环" }
  - { id: "lora-serving", note: "原生支持多租户 Multi-LoRA 热加载并发服务" }
---
# vLLM

vLLM 是广泛使用的开源大模型推理引擎，率先提出 PagedAttention 虚拟页式 KV Cache 内存管理与 Continuous Batching，生态兼容性强，常用于多框架横向基准对照与容器快照冷启动实验。

## 核心工程特性

- **PagedAttention**：将 KV Cache 拆分为固定大小的逻辑块并按需映射到物理显存页，消除显存碎片并支持块级前缀共享。
- **广泛 NVIDIA 硬件与模型覆盖**：对 NVIDIA Ampere / Ada Lovelace / Hopper / Blackwell 全系 GPU 及主流开源模型均有成熟适配，常与 SGLang、NVIDIA Dynamo 联合做吞吐、路由与冷启动对照评测。

::: tip 选型与调优笔记
- **V1 架构显著降低 CPU 调度税**：新版 vLLM V1 将调度器与模型执行解耦至独立进程并默认开启 Chunked Prefill 与 Prefix Caching，小模型高 QPS 场景相比旧版吞吐提升明显。
- 生产环境建议明确设置 `--gpu-memory-utilization` 与 `--max-num-batched-tokens`，并在多模型租户场景充分利用其成熟的 Multi-LoRA 与 Guided Decoding 支持。
:::

## 参考资料

- [Efficient Memory Management for Large Language Model Serving with PagedAttention (SOSP 2023, arXiv:2309.06180)](https://arxiv.org/abs/2309.06180)
- [vLLM Official Documentation](https://docs.vllm.ai/)
