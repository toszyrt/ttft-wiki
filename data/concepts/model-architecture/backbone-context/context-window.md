---
status: Verified
category: concept/model-architecture/backbone-context
categories: ["concept/cache-perf/kv-caching"]
title_zh: "上下文窗口"
aliases: ["最大上下文", "上下文窗口", "上下文上限", "Context Length", "Context Window", "长上下文"]
requires:
  - { id: "rope", note: "旋转位置编码与 YaRN/NTK 外推决定长距离位置泛化能力" }
synergies:
  - { id: "kv-cache", note: "上下文拉长至 256K–1M 时 KV Cache 成为显存与带宽首要瓶颈" }
  - { id: "mla", note: "MLA / 稀疏注意力是支撑百万级上下文的架构级解法" }
---
# Context Window

上下文窗口（Context Window / Max Sequence Length）指模型单次前向推理可接受的输入提示词与生成输出 token 总长度上限（如 128K、256K、1M）。其上限在算法侧受限于位置编码外推能力（RoPE / YaRN），在系统侧则直接受限于显存可容纳的 KV Cache 总量与长序列注意力延迟。

## 理论上限 vs 实际服务上限

模型结构声明的 `max_position_embeddings`（如 1M token）只是位置编码理论上限；线上服务实际配置的 `context_length` 必须综合考量单机显存余量、并发数、Chunked Prefill 切分粒度与 HiCache / Mooncake 分层卸载能力。

## 长上下文核心支撑技术

- **架构压缩**：MLA、GQA、稀疏注意力与线性注意力混合；
- **系统优化**：PagedAttention、Prefix Caching、Context Parallelism（CP）与 KV Cache 量化。

## 参考资料

- [YaRN: Efficient Context Window Extension of Large Language Models (Peng et al., arXiv:2309.00071)](https://arxiv.org/abs/2309.00071)
- [RoFormer: Enhanced Transformer with Rotary Position Embedding (arXiv:2104.09864)](https://arxiv.org/abs/2104.09864)
