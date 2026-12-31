---
status: Verified
category: concept/model-architecture/attention
categories: ["concept/model-architecture/backbone-context"]
title_zh: "线性注意力与状态空间模型"
short_title: "Linear Attn"
aliases: ["线性注意力", "Linear Attention", "Hybrid Attention", "混合注意力", "SSM", "Mamba"]
---
# Linear Attention & SSM

线性注意力（Linear Attention）与选择性状态空间模型（SSM / Mamba）以固定大小的递归隐状态替代随上下文长度线性膨胀的 KV Cache，将序列建模复杂度降至 O(N) 且解码显存保持常数级；在大规模开源模型（如 Qwen3 / GLM 混合架构）中常与全注意力或稀疏注意力交替排布以兼顾吞吐与精准检索。

## 在主流开源模型中的应用

- **GLM-5.3-Flash**：34 层线性注意力 + 11 层 DSA，显著降低 256K 长文本显存压力。
- **Qwen3.8-27B**：每 4 层包含 3 层线性注意力 + 1 层全注意力（48 线性 + 16 全注意力），配合 Mamba Radix Cache 支持前缀复用。

## 推理引擎特殊要求

线性注意力层的状态不是逐 token 追加的 KV Block，而是就地更新的固定状态张量；实现前缀缓存（Prefix Caching）与投机解码（如 `enable_linear_replayssm_spec`）时必须支持状态快照与回滚。

## 参考资料

- [Mamba: Linear-Time Sequence Modeling with Selective State Spaces (Gu & Dao, arXiv:2312.00752)](https://arxiv.org/abs/2312.00752)
- [Transformers are RNNs: Fast Autoregressive Transformers with Linear Attention (arXiv:2006.16236)](https://arxiv.org/abs/2006.16236)
