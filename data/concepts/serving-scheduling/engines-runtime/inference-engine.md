---
status: Verified
category: concept/serving-scheduling/engines-runtime
title_zh: "推理引擎"
short_title: "Infer Engine"
aliases: ["推理引擎", "推理框架", "Inference Engine", "Serving Engine"]
synergies:
  - { id: "sglang", note: "以 RadixAttention、HiCache 与高速调度著称的主力开源引擎" }
  - { id: "vllm", note: "首创 PagedAttention、模型生态覆盖最全的开源推理框架" }
  - { id: "tensorrt-llm", note: "NVIDIA 官方底层编译与最新架构算子标杆" }
---
# Inference Engine

大模型推理引擎是统筹模型加载、张量/专家并行、KV Cache 分页管理、Continuous Batching、投机解码与高性能 CUDA 算子调度的核心系统软件，决定了同样硬件下实际可兑现的吞吐与延迟上限。

## 主流开源推理引擎

- **SGLang**：以 RadixAttention、高性能 PD 分离、HiCache / Mooncake 分层缓存与 XGrammar 结构化输出见长，在大规模 MoE 与长上下文高并发部署中广泛应用。
- **vLLM**：生态最广，首创 PagedAttention，支持最全的模型架构与量化格式。
- **TensorRT-LLM**：NVIDIA 官方极致算子性能参考实现。

## 参考资料

- [NVIDIA Technical Blog — Mastering LLM Techniques: Inference Optimization](https://developer.nvidia.com/blog/mastering-llm-techniques-inference-optimization/)
- [vLLM Documentation](https://docs.vllm.ai/)
- [SGLang GitHub Repository](https://github.com/sgl-project/sglang)
