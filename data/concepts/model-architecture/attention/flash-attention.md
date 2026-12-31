---
status: Verified
category: concept/model-architecture/attention
categories: ["concept/hardware-interconnect/memory-hierarchy", "concept/serving-scheduling/compilers-kernels"]
aliases: ["FlashAttention", "FlashAttention-2", "FlashAttention-3", "FlashDecoding", "FlashInfer Attention", "IO-Aware Attention"]
requires:
  - { id: "sram-shared-memory", note: "分块驻留片上 SRAM 避免中间矩阵写回 HBM" }
  - { id: "tensor-core", note: "主矩阵乘路径依赖 Tensor Core 吞吐" }
synergies:
  - { id: "tma", note: "FA3 在 Hopper/Blackwell 上靠 TMA 异步预取掩盖访存" }
  - { id: "paged-attention", note: "分页 KV 布局下保持高片上访存效率" }
  - { id: "fp8", note: "FP8 注意力进一步压低 IO 与算力瓶颈" }
---
# FlashAttention

FlashAttention 是一种 IO 感知的精确注意力算法，通过片上 SRAM 分块（Tiling）与 Online Softmax 重缩放，将显存复杂度从 O(N²) 降至 O(N) 并消除中间注意力矩阵的 HBM 读写。

## 核心原理

标准注意力需将 $N \times N$ 的 $S = QK^T$ 与 $P = \mathrm{softmax}(S)$ 写回 HBM；FlashAttention 将 $Q, K, V$ 切块加载进片上 SRAM，边遍历边维护行最大值与归一化分母，直接累算出输出 $O$，数学结果与标准注意力完全等价。

## 演进分支

- **FlashAttention-2**：改进线程块切分与 Warp 间归约，降低非矩阵算子开销。
- **FlashAttention-3**：针对 Hopper（SM90）深度结合 TMA、WGMMA 异步流水与 FP8 块量化。
- **FlashDecoding / Split-KV**：针对 Decode 阶段长上下文小 batch，把 KV 序列维切分到多个 SM 并行计算再归约。

::: tip 调优与选型笔记
- **Prefill 看 FA3，Decode 看 Split-KV / FlashInfer**：小 Batch 超长序列 Decode 时，如果不切分 KV 序列维度，大多数 SM 会处于空转状态；开启 Split-KV（FlashDecoding）能立刻把长上下文 Decode 利用率拉升数倍。
- **注意因果掩码与滑动窗口**：不同后端（FA2 / FA3 / FlashInfer / FlashMLA）对 `sliding_window`、FP8 KV 和 MLA 潜变量的支持矩阵各不相同，切换 Attention 后端前先用短压测核对数值与延迟。
:::

## 参考资料

- [FlashAttention: Fast and Memory-Efficient Exact Attention (arXiv:2205.14135)](https://arxiv.org/abs/2205.14135)
- [FlashAttention-2: Faster Attention with Better Parallelism and Work Partitioning (arXiv:2307.08691)](https://arxiv.org/abs/2307.08691)
- [FlashAttention-3: Fast and Accurate Attention with Asynchrony and Low-precision (arXiv:2407.08608)](https://arxiv.org/abs/2407.08608)
