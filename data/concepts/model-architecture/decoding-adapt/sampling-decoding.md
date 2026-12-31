---
status: Verified
category: concept/model-architecture/decoding-adapt
title_zh: "采样策略"
short_title: "Sampling"
aliases: ["采样策略", "Token 采样", "Temperature", "Top-P", "Top-K", "Greedy Decoding", "Nucleus Sampling"]
synergies:
  - { id: "speculative-decoding", note: "低温度/贪心采样下草稿接受率最高，高温度会显著拉低加速比" }
  - { id: "guided-decoding", note: "采样前施加语法掩码确保 100% 合法 JSON / 工具调用格式" }
---
# Sampling & Decoding

解码采样策略决定了自回归每步如何从词表 logits 概率分布中选取下一个 token，涵盖确定性 Greedy / Beam Search 与随机化 Temperature、Top-K、Top-P（Nucleus Sampling，动态截断累积概率达 p 的最小词表核以抑制退化重复）；大词表高并发服务中需依赖融合 GPU 采样内核控制尾延迟。

## 工程注意事项

- 与 **投机解码** 结合时，随机采样（`temperature > 0`）需采用严格拒绝采样（Rejection Sampling）以保证最终分布与原模型数学完全一致。
- 与 **受限解码（XGrammar）** 结合时，词表掩码需在 Softmax 归一化前就地施加。

## 参考资料

- [The Curious Case of Neural Text Degeneration — Nucleus Sampling (Holtzman et al., arXiv:1904.09751)](https://arxiv.org/abs/1904.09751)
- [Hugging Face Generation Strategies Guide](https://huggingface.co/docs/transformers/en/generation_strategies)
