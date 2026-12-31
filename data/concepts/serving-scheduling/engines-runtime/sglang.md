---
status: Verified
category: concept/serving-scheduling/engines-runtime
aliases: ["SGLang Runtime"]
synergies:
  - { id: "sgl-router", note: "配套 Rust 网关实现前缀感知与 PD 编排" }
  - { id: "cuda-graph", note: "Decode 路径靠 CUDA Graph 与 Torch Compile 压低框架开销" }
alternatives:
  - { id: "vllm", note: "社区生态最广、模型首发适配最快的开源引擎" }
  - { id: "tensorrt-llm", note: "NVIDIA 官方深度编译栈，极致单卡算子优化" }
---
# SGLang

SGLang 是面向高吞吐大模型推理的开源服务引擎，以 RadixAttention 自动前缀复用、HiCache 分层缓存、原生 PD 分离与轻量 Rust 路由网关（sgl-model-gateway / SMG）为核心特性，广泛用于 Hopper 与 Blackwell 多卡/多机高并发推理部署。

## 核心工程特性

- **RadixAttention**：利用基数树（Radix Tree）自动识别并跨请求复用共享前缀 KV Cache，在 Agent 多轮工具调用场景下显著降低 TTFT。
- **PD 分离与 Mooncake 对接**：支持 Prefill 与 Decode 节点解耦，并结合 Mooncake Transfer Engine 通过 RDMA 零拷贝传输 KV Cache。
- **生态算子后端**：灵活接入 FlashInfer、DeepGEMM、Triton 与自定义 Kernel Patch，支持 FP8 / NVFP4 / MXFP4 量化与投机解码。

::: tip 上线调优起步清单
- 优先核对 `--mem-fraction-static`（决定留给 KV Cache 的静态显存比例，通常 0.80–0.88，过高易在图捕获或长上下文激活峰值时 OOM）。
- 多轮高前缀复用场景默认受益于 RadixAttention，搭配 `sgl-router` 的 `cache_aware` 策略能进一步把跨实例命中率拉满。
:::

## 参考资料

- [SGLang: Efficient Execution of Structured Language Model Programs (arXiv:2312.07104)](https://arxiv.org/abs/2312.07104)
- [SGLang GitHub Repository (Apache-2.0)](https://github.com/sgl-project/sglang)
- [SGLang Official Documentation](https://sgl-project.github.io/)
