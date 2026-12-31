---
status: Verified
category: concept/model-architecture/attention
categories: ["concept/cache-perf/kv-caching"]
title_zh: "分组与多查询注意力"
aliases: ["GQA", "MQA", "MHA", "KV 头", "Grouped-Query Attention", "Multi-Query Attention", "分组查询注意力"]
---
# GQA / MQA

Grouped-Query Attention（GQA）与 Multi-Query Attention（MQA）通过让多个 Query 头共享更少的 Key/Value 头，大幅压缩 KV Cache 体积与 Decode 访存带宽开销。

## 三种多头注意力对比

- **MHA（Multi-Head Attention）**：每个 Query 头独享一对 KV 头，KV Cache 最大。
- **MQA（Multi-Query Attention）**：所有 Query 头共享唯一一对 KV 头，KV 体积最小，但表达能力略有折损。
- **GQA（Grouped-Query Attention）**：将 Query 头分为若干组，每组共享一对 KV 头，在精度与显存/带宽效率间取得最佳平衡（如 Qwen、Llama、GLM 等广泛采用）。

## 与张量并行（TP）的约束

当 TP 度大于 KV 头数（例如仅 4 个 KV 头却切 TP8）时，KV 头会被复制到多卡造成显存冗余；这也是现代大模型引入 MLA 或限制单实例 TP 度的重要原因。

## 参考资料

- [GQA: Training Generalized Multi-Query Transformer Models (arXiv:2305.13245)](https://arxiv.org/abs/2305.13245)
