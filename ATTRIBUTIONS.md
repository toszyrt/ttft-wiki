# Attributions & Third-Party Open-Source Credits

TTFT.WIKI 是一项非商业开源知识库项目，内容与设计站在多位优秀开源社区贡献者的肩膀上。以下列出本仓库参考、改写或引用的开源项目及其原始许可协议：

## 1. 概念词典、开放百科与权威技术规范参考
- **Modal GPU Glossary** (`https://github.com/modal-labs/gpu-glossary`)
  - 原始许可：内容 **CC BY 4.0** / 代码 **MIT**
  - 使用方式：参考了 GPU 微架构（SM / Warp / Tensor Core / HBM / Shared Memory / TMA / PTX / SASS）与性能剖析（Roofline / Occupancy / Memory Coalescing / Latency Hiding / CUPTI）的术语组织与原理阐述，并以中文推理工程语境重编、配图与图谱化。
- **Wikipedia（英文维基百科）** (`https://en.wikipedia.org/`)
  - 原始许可：**CC BY-SA 4.0**（与本仓库 `data/` 内容许可协议一致）
  - 使用方式：参考并核对了通用计算机体系结构与数值格式词条定义（FLOPS、HBM、PCI Express、RDMA、NUMA、CUDA、BLAS / GEMM、IEEE 754、Bfloat16、Roofline Model、Little's Law、Throughput、Tail Latency、SLA / SLO、Attention、Mixture of Experts），均在对应词条末尾附原始条目链接。
- **Hugging Face — The Ultra-Scale Playbook & Official Docs** (`https://github.com/nanotron/ultrascale-playbook` · `https://huggingface.co/docs/`)
  - 原始许可：**Apache-2.0**
  - 使用方式：参考了分布式并行策略（TP / DP / EP / CP）与集合通信公式推导，以及 Safetensors、Tokenizers、Transformers KV Cache 与解码采样策略的官方文档定义。
- **NVIDIA 官方架构白皮书、CUDA 编程文档与工具手册** (`https://docs.nvidia.com/` · `https://developer.nvidia.com/`)
  - 使用方式：以中文转述并核对 Ampere / Ada Lovelace / Hopper / Blackwell 架构特性、CUDA Graphs、CUDA Streams、NCCL、NVLink、GPUDirect RDMA、Nsight Systems / Nsight Compute / DCGM 与 `cuda-checkpoint` 机制，均指向 NVIDIA 官方一手文档链接。
- **Open Compute Project (OCP) Microscaling Formats (MX) Specification** (`https://www.opencompute.org/specifications`) & **CRIU** (`https://criu.org/`)
  - 使用方式：核对 MXFP8 / MXFP4 微缩放低比特格式规范与 Linux / GPU 容器进程快照恢复机制。
- **原始学术论文（arXiv / USENIX OSDI / SOSP / FAST / NeurIPS / CACM）**
  - 涵盖 Transformer (`1706.03762`)、ViT (`2010.11929`)、FlashAttention-1/2/3 (`2205.14135` / `2307.08691` / `2407.08608`)、GQA (`2305.13245`)、DeepSeek-V2 MLA (`2405.04434`)、DeepSeek-V3 (`2412.19437`)、DeepSeek-R1 (`2501.12948`)、DeepSeek NSA (`2502.11089`)、DeepSeek Engram (`2601.07372`)、Mamba (`2312.00752`)、RoFormer (`2104.09864`)、YaRN (`2309.00071`)、Switch Transformers (`2101.03961`)、LoRA (`2106.09685`)、S-LoRA (`2311.03285`)、Nucleus Sampling (`1904.09751`)、Speculative Decoding (`2211.17192`)、XGrammar (`2411.15100`)、AWQ (`2306.00978`)、GPTQ (`2210.17323`)、SmoothQuant (`2211.10438`)、LLM.int8() (`2208.07339`)、Quantization Survey (`2103.13630`)、PagedAttention / vLLM (`2309.06180`)、Orca (OSDI'22)、Sarathi-Serve (`2403.02310`)、SGLang / RadixAttention (`2312.07104`)、DistServe (`2401.09670`)、Mooncake (`2407.00079`)、FlashInfer (`2501.01005`)、Open Source Vizier (`2207.13676`) 与 *The Tail at Scale* (CACM 2013)。

## 2. 公开推理评测基准与实测配方参考
- **SemiAnalysis InferenceX（原 InferenceMAX）** (`https://github.com/SemiAnalysisAI/InferenceX`) & **AgentX Harness** (`https://github.com/SemiAnalysisAI/agentx-harness`)
  - 原始许可：**Apache-2.0**
  - 使用方式：收录了其公开的 `8K/1K` 单轮基准口径与 DeepSeek-R1 在 NVIDIA H200 / B200 上的公开实测吞吐与交互速度数据，均在对应配方页显式标注原始出处与统计口径。

## 3. 开源推理引擎、模型权重与官方硬件规格
- **SGLang** (`https://github.com/sgl-project/sglang`) — **Apache-2.0**
- **vLLM** (`https://github.com/vllm-project/vllm`) — **Apache-2.0**
- **NVIDIA Dynamo** (`https://github.com/ai-dynamo/dynamo`) — **Apache-2.0**
- **DeepSeek-R1 / V3** (`https://huggingface.co/deepseek-ai/DeepSeek-R1`) — **MIT License**（模型结构参数取自公开 `config.json` 与技术报告）
- **NVIDIA GPU 官方规格** (`https://www.nvidia.com/en-us/data-center/`) — 公开硬件参数规格
- **Mooncake** (`https://github.com/kvcache-ai/Mooncake`) — **Apache-2.0**

> 本项目**不抓取、不搬运**任何闭源商业数据平台（如 Artificial Analysis）的专有排行榜或受限数据集；所有收录词条与方案均附公开来源链接，如有疏漏欢迎提交 Issue 或 PR 指正。
