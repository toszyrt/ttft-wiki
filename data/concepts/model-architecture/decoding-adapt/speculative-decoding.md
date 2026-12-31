---
status: Verified
category: concept/model-architecture/decoding-adapt
categories: ["concept/serving-scheduling/batching-paging"]
title_zh: "投机解码"
short_title: "Spec. Decoding"
aliases: ["Speculative Decoding", "投机解码", "投机采样", "MTP", "EAGLE", "EAGLE-3", "EAGLE3", "DSPARK", "多 Token 预测"]
requires:
  - { id: "prefill-decode-phases", note: "本质是用单步验证的富裕算力换取 Decode 带宽瓶颈" }
synergies:
  - { id: "roofline-model", note: "提高 Decode 算术强度，向 Roofline 拐点右移" }
  - { id: "cuda-graph", note: "固定步长验证路径靠 CUDA Graph 压低 CPU 调度开销" }
  - { id: "ttft-tpot", note: "在低中并发下大幅降低单请求 TPOT" }
---
# Speculative Decoding

Speculative Decoding（投机解码）用极低开销的草稿头或轻量模型一次预测多个候选 token，再交由主模型在单次前向中并行验证，从而打破自回归解码每次仅产出 1 个 token 的显存带宽瓶颈。

## 主流实现路线

| 路线 | 原理简述 | 典型加速收益 | 适用前提 |
| --- | --- | --- | --- |
| **MTP（Multi-Token Prediction）** | 模型训练期原生自带多步预测头（如 DeepSeek-V3/V4） | 低中并发 TPOT 降低 30%–50% | 权重原生支持，无需额外训练草稿模型 |
| **EAGLE / EAGLE-3** | 基于主模型倒数第二层隐藏状态预测后续 token 树 | 代码/结构化输出接受率极高 | 需匹配对应模型版本的草稿权重 |
| **DSPARK / N-gram** | 结合上下文片段检索与轻量草稿块并行校验 | 长文本编辑与 Agent 工具调用增益显著 | 需标定最佳 `block_size` 防高并发算力争抢 |

## 并发权衡

投机解码的本质是**用富余的算力换显存带宽**。低中并发时能显著压低 TPOT；但在极高并发（接近计算瓶颈）时，过多未接受的草稿 token 反而会挤占主模型算力，需在 900s 官方脚本下实测拐点。

::: warning 上线前必查清单
- **接受率（Acceptance Length）是生死线**：代码补全、JSON 结构化生成、多轮编辑等高确定性任务平均接受长度常达 2.5–4.0+；而高温度（`temperature >= 1.0`）创意写作接受率骤降，往往得不偿失。
- **CUDA Graph 捕获显存预算**：开启投机解码会扩大单步验证的 token 数，需同步核对 `cuda_graph_max_bs` 与 KV 预留水位，避免启动阶段 OOM。
:::

## 参考资料

- [SGLang Speculative Decoding 指南](https://docs.sglang.ai/advanced_features/speculative_decoding.html)
- [Fast Inference from Transformers via Speculative Decoding (Leviathan et al., arXiv:2211.17192)](https://arxiv.org/abs/2211.17192)
