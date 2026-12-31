---
status: Verified
category: concept/model-architecture/attention
categories: ["concept/cache-perf/kv-caching"]
title_zh: "多头潜在注意力"
aliases: ["Multi-head Latent Attention", "FlashMLA", "多头潜在注意力", "潜变量注意力"]
synergies:
  - { id: "kv-cache", note: "低秩联合压缩将 KV 显存缩减 80%–93%" }
  - { id: "fp8", note: "配合 FP8 潜变量缓存进一步拉高并发上限" }
  - { id: "moe", note: "DeepSeek-V2/V3/V4 标配的稀疏主干搭档" }
alternatives:
  - { id: "gqa-mqa", note: "通过共享 KV 头减存，算子生态更通用" }
  - { id: "linear-attention", note: "用固定状态替代 KV 线性增长，常与全注意力混搭" }
---
# MLA

MLA（Multi-head Latent Attention）是 DeepSeek-V2/V3/V4 系列采用的低秩键值联合压缩注意力机制。它把高维的 Key 和 Value 投影到低维潜在向量再缓存，将 KV Cache 显存占用压缩一个数量级。

## 核心原理与数据流（低秩联合压缩 + 解耦 RoPE）

标准 MHA/GQA 每生成一个 token 都要按注意力头分别缓存完整的 $K$ 与 $V$；MLA 则把输入隐状态 $h_t$ 压缩为一个极窄的**联合潜向量 $c_t^{KV}$**（如 DeepSeek-R1 中 $d_c = 512$），再拼接一个共享的解耦旋转位置编码键向量 $k_t^R$（$d_R = 64$），每层每 token 只需缓存 **576 维**（而非 128 头全展开的 $2 \times 128 \times 128 = 32,768$ 维）：

```mermaid
flowchart LR
    H["隐状态 h_t (7168维)"] -->|"降维投影 W_DKV"| CKV["联合潜向量 c_KV (512维 · 写入 KV Cache)"]
    H -->|"共享 RoPE 键"| KR["解耦位置键 k_R (64维 · 写入 KV Cache)"]
    CKV -->|"Prefill: 升维展开 K / V"| PRE["标准 FlashAttention (Compute-Bound)"]
    CKV -->|"Decode: 矩阵吸收 W_UK 并入 Q"| DEC["FlashMLA 直接点积 c_KV (极低 HBM 访存)"]
    KR --> PRE
    KR --> DEC
```

## 为什么对推理至关重要（以 DeepSeek-R1 为例定量对比）

单层每 token 在 BF16（2 字节）下的 KV Cache 大小由公式决定：
$$\text{KV}_{\text{MLA}} = L \cdot (d_c + d_R) \cdot b, \qquad \text{KV}_{\text{GQA}} = L \cdot 2 \cdot n_{kv} \cdot d_{\text{head}} \cdot b$$

以 **DeepSeek-R1（61 层，128 头）** 对比同级别 GQA/MHA（BF16 基准）：

| 对比维度 | 等效 128 头 MHA | 典型 8 KV 头 GQA（如 Llama-70B 80L） | DeepSeek-R1 MLA（61L · 512+64） |
| --- | --- | --- | --- |
| 每 token KV 显存（BF16） | ~3,904 KiB | 320 KiB | **68.6 KiB**（FP8 仅 **34.3 KiB**） |
| 128K 单条长上下文 KV（FP8） | ~244 GiB（单卡装不下） | ~20.0 GiB | **~4.29 GiB** |
| Decode 算存比 | 极低（严重带宽受限） | 较低 | **大幅抬升**（所有 128 个 Q 头复用同一条 576 维潜向量） |
| 算子依赖 | FlashAttention | FlashAttention / FlashInfer | **FlashMLA** / TRTLLM MLA 等专用内核 |

## 选型与调优建议

在 B300 / B200 / H200 / H20 上部署 DeepSeek 系列模型时，优先开启 FP8 KV Cache 与 FlashMLA（或 FlashMLA Mega）内核，并注意与 HiCache、PD 分离 的块对齐要求保持一致。

::: warning 常见坑
- **矩阵吸收（Matrix Absorption）只在 Decode 划算**：Decode 阶段可将升维投影矩阵 $W_{UK}$ 与 $W_{UV}$ 直接吸收到 $Q$ 和输出投影侧，无需在 HBM 中展开完整 K/V；而 Prefill 阶段序列长、算力密集，强行吸收权重反而增加计算量，现代引擎会自动在 Prefill 走展开路径、Decode 走吸收路径。
- **TP 切分与 KV 重复存储**：MLA 压缩后的潜变量向量是所有注意力头共享的，采用纯 TP（张量并行）会在每张卡上复制一份潜变量 KV；高并发部署建议配合 **DP Attention + EP** 彻底消除重复占用。
:::

## 参考资料

- [DeepSeek-V2 论文：MLA 架构说明](https://arxiv.org/abs/2405.04434)
- [FlashMLA 开源仓库（MIT）](https://github.com/deepseek-ai/FlashMLA)
- [DeepSeek-R1 开源权重与配置（MIT）](https://huggingface.co/deepseek-ai/DeepSeek-R1)
