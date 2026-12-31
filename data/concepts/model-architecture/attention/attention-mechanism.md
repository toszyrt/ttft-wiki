---
status: Verified
category: concept/model-architecture/attention
categories: ["concept/model-architecture/backbone-context"]
title_zh: "注意力机制"
short_title: "Attention"
aliases: ["注意力机制", "注意力头", "注意力层", "全注意力", "Full Attention", "Self-Attention", "自注意力", "Attention"]
synergies:
  - { id: "kv-cache", note: "自回归推理将历史注意力 K/V 缓存起来避免平方级重算" }
  - { id: "flash-attention", note: "IO-Aware 分块算法把注意力访存从 O(N²) 压至 O(N)" }
  - { id: "mla", note: "潜变量压缩版注意力，大幅削减长上下文 KV 显存" }
---
# Attention Mechanism

自注意力（Scaled Dot-Product Self-Attention，Vaswani et al., 2017）是 Transformer 建模序列长程依赖的核心算子，通过 softmax(QKᵀ / √d_k)V 计算所有 token 之间的相关性；其随序列长度呈二次增长的计算量 O(N²) 与线性膨胀的 KV Cache 访存开销，是长上下文推理优化的主战场。

## 注意力家族演进路线

- **KV 压缩派**：MHA → GQA / MQA → MLA（DeepSeek 潜变量低秩压缩）
- **硬件 IO 感知派**：FlashAttention / FlashAttention-2 / FlashAttention-3 / FlashDecoding
- **亚二次复杂度派**：DSA 稀疏注意力、滑动窗口注意力与线性注意力混合架构（如 GLM-5.3-Flash、Qwen3.8-27B）

## 参考资料

- [Attention Is All You Need (Vaswani et al., arXiv:1706.03762)](https://arxiv.org/abs/1706.03762)
- [Wikipedia — Attention (machine learning)](https://en.wikipedia.org/wiki/Attention_(machine_learning))
