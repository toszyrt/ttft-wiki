---
status: Verified
category: concept/model-architecture/backbone-context
categories: ["concept/serving-scheduling/engines-runtime"]
title_zh: "分词器与词表"
short_title: "Tokenizer"
aliases: ["Tokenizer", "Fastokens", "分词器", "词表", "词表大小", "Vocab Size", "Chat Template"]
synergies:
  - { id: "prefix-caching", note: "网关与引擎的 Chat Template 与分词必须逐 token 对齐，否则前缀缓存全失" }
  - { id: "cpu-architecture", note: "大并发请求下 Rust/Fast Tokenizer 仍可能成为网关 CPU 热点" }
---
# Tokenizer & Vocabulary

Tokenizer（常见为 BPE / Byte-Level BPE）负责在原始字符串与离散 Token ID 序列之间双向映射，词表大小（如 128K–248K）直接决定 Embedding 与 LM Head 矩阵显存及输出投影算力；在网关与引擎分离部署时必须严格保证分词器与 Chat Template 逐 token 一致。

## 推理工程常见坑点

- **Router 与引擎分词对齐**：Dynamo / Cache-Aware 路由若在网关侧计算 Token Block Hash，必须与后端引擎复用同一份 Tokenizer 与模板，否则会导致缓存索引全部错位。
- **CPU 分词开销**：高并发短请求场景下，Python 侧 Tokenizer 易成为 CPU 瓶颈，主流引擎普遍采用 Rust `tokenizers` / **Fastokens** 并在独立进程异步执行。

## 参考资料

- [Hugging Face Tokenizers Official Documentation](https://huggingface.co/docs/tokenizers/index)
