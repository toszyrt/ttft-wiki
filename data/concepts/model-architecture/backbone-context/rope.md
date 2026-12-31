---
status: Verified
category: concept/model-architecture/backbone-context
categories: ["concept/model-architecture/attention"]
title_zh: "旋转位置编码"
aliases: ["RoPE", "Rotary Position Embedding", "旋转位置编码", "YaRN"]
---
# RoPE

Rotary Position Embedding（RoPE）通过对 Query 和 Key 向量施加随位置变化的复数旋转矩阵来注入位置信息，使注意力点积自然只依赖相对位置差，已成为开源大模型长上下文外推的标准方案。

## 推理优化关注点

- **KV Cache 兼容性**：旋转是在写入 KV Cache 前（或 MLA 解压吸收后）应用到 Key 向量上，因此前缀缓存复用必须保证位置索引一致。
- **长上下文扩展（YaRN / NTK-Aware）**：通过调整旋转基频与分段缩放，可将训练上下文平滑扩展至 128K–1M。
- **融合算子**：主流引擎将 RoPE 与 QKV 投影或 KV Cache 写入融合为单个 CUDA Kernel，消除额外显存读写。

## 参考资料

- [RoFormer: Enhanced Transformer with Rotary Position Embedding (arXiv:2104.09864)](https://arxiv.org/abs/2104.09864)
- [YaRN: Efficient Context Window Extension of Large Language Models (arXiv:2309.00071)](https://arxiv.org/abs/2309.00071)
