---
status: Verified
category: concept/model-architecture/attention
categories: ["concept/model-architecture/backbone-context"]
title_zh: "稀疏注意力"
short_title: "Sparse Attn"
aliases: ["稀疏注意力", "DSA", "DSA 稀疏注意力", "SWA", "Sliding Window", "Sliding Window Attention", "滑动窗口", "滑动窗口注意力", "Sparse Attention"]
synergies:
  - { id: "context-window", note: "打破 O(N²) 复杂度，是 256K–1M 长上下文可落地的核心" }
  - { id: "linear-attention", note: "现代超长上下文模型常采用线性注意力 + 稀疏注意力混合层" }
alternatives:
  - { id: "flash-attention", note: "精确全注意力，短上下文精度无损但超长 Prefill 耗时陡增" }
---
# Sparse Attention

稀疏注意力（涵盖局部滑动窗口 SWA、分块稀疏及 DeepSeek 原生可训练稀疏注意力 NSA / DSA）通过只对关键历史 token 子集与局部窗口执行注意力计算，将 128K–1M 超长上下文下的 Prefill 与 Decode 注意力复杂度从 O(N²) 大幅压低，同时保留长程语义检索能力。

## 在主流开源模型中的应用

- **DeepSeek-V4.1-Flash**：结合 DSA 稀疏注意力与滑动窗口机制，支撑 1M 长上下文高效推理。
- **GLM-5.3-Flash**：45 层主干中采用 11 层 DSA 稀疏注意力与 34 层线性注意力交替布局。

## 推理系统适配要点

稀疏注意力通常依赖定制 TileLang / FlashMLA / Triton 算子实现块级稀疏索引，需与引擎的 PagedAttention 块表布局严格对齐。

## 参考资料

- [Native Sparse Attention: Hardware-Aligned and Natively Trainable Sparse Attention (DeepSeek, arXiv:2502.11089)](https://arxiv.org/abs/2502.11089)
- [Longformer: The Long-Document Transformer (arXiv:2004.05150)](https://arxiv.org/abs/2004.05150)
