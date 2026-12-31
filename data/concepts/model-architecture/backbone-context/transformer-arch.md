---
status: Verified
category: concept/model-architecture/backbone-context
aliases: ["Transformer", "模型架构", "稠密模型", "Dense 模型", "Decoder-Only", "Encoder-Decoder"]
synergies:
  - { id: "attention-mechanism", note: "核心序列混合层，决定上下文建模能力与 KV Cache 结构" }
  - { id: "moe", note: "将稠密 FFN 替换为稀疏专家，突破总参量与推理成本的线性绑定" }
  - { id: "gemm", note: "QKV/O 投影与 FFN 线性层占据推理绝大多数浮点计算量" }
---
# Transformer

Transformer（Vaswani et al., 2017）是当代大语言模型的统一基础神经网络架构，完全抛弃循环与卷积结构，由词嵌入、多层多头自注意力、残差归一化与前馈网络（Dense FFN 或稀疏 MoE）堆叠而成；其层数、隐藏维度、注意力形态与专家稀疏比决定了推理的计算/访存特征。

## 推理视角的核心结构参数

- **层数（Layers）与隐藏维度（Hidden Size）**：决定串行计算深度与单层通信次数（TP AllReduce 每层通常 2 次）。
- **Dense vs MoE**：稠密模型每次推理激活全部参数，结构简单；MoE 模型仅激活少量专家，以更大权重显存换取极低单 token 计算量。
- **编码器–解码器 / 因果主干**：如 DeepSeek-V4.1-Flash 采用 20 层编码 + 20 层解码因果混合结构。

## 参考资料

- [Attention Is All You Need (Vaswani et al., arXiv:1706.03762)](https://arxiv.org/abs/1706.03762)
- [Efficiently Scaling Transformer Inference (Pope et al., arXiv:2211.05102)](https://arxiv.org/abs/2211.05102)
