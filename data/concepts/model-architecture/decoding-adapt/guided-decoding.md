---
status: Verified
category: concept/model-architecture/decoding-adapt
categories: ["concept/serving-scheduling/engines-runtime"]
title_zh: "受限解码与结构化输出"
aliases: ["Guided Decoding", "Structured Outputs", "Constrained Decoding", "XGrammar", "结构化输出", "受限解码"]
requires:
  - { id: "sampling-decoding", note: "在采样前通过词表 Bitmask 屏蔽非法 token 的 logits" }
  - { id: "tokenizer-vocab", note: "有限状态机（FSM）需按目标模型完整词表预编译转移表" }
synergies:
  - { id: "sglang", note: "原生集成压缩状态机与 XGrammar，支持跳跃式快进解码" }
---
# Guided Decoding

受限解码（Guided / Constrained Decoding）在每步采样前根据 JSON Schema、正则表达式或上下文无关文法（CFG）构建词表掩码（Token Mask），保证模型输出 100% 符合指定格式而不必反复重试。

## 性能瓶颈与加速技术

朴素逐 token 正则校验会在 CPU 侧阻塞解码循环；现代引擎（如 SGLang 集成的 **XGrammar** 与压缩有限状态机）通过提前预编译文法掩码与 **Jump-Forward（确定性字符前跳）**，将结构化解码额外耗时压低至亚毫秒级，甚至比自由生成更快。

## 参考资料

- [XGrammar: Flexible and Efficient Structured Generation Engine (arXiv:2411.15100)](https://arxiv.org/abs/2411.15100)
