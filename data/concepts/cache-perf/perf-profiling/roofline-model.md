---
status: Verified
category: concept/cache-perf/perf-profiling
categories: ["concept/hardware-interconnect/compute-arch"]
title_zh: "屋顶线模型"
aliases: ["Roofline", "Roofline Model", "屋顶线模型"]
requires:
  - { id: "arithmetic-intensity", note: "横轴由算子 FLOP/Byte 决定是否触碰拐点" }
  - { id: "hbm", note: "斜坡区上界由实测 HBM 带宽锁定" }
synergies:
  - { id: "nsight-cupti", note: "Nsight Compute 可直接输出实测内核的 Roofline 落点" }
  - { id: "batching-size", note: "调大 Batch 是把 Decode 推向算力区最直接的杠杆" }
---
# Roofline Model

Roofline 模型用硬件峰值算力（TFLOPS）与峰值显存带宽（TB/s）共同画出一张性能上界包络图，以拐点（Ridge Point）为界直观判定推理算子处于算力受限区还是显存带宽受限区。

## 核心公式

$$\text{Peak}_{\text{eff}} = \min\!\big(\text{Peak FLOP/s},\; \text{AI} \times \text{BW}_{\text{HBM}}\big)$$

- **拐点（Ridge Point）** = 峰值算力 / 峰值带宽（例如 FP8 算力 3,459 TFLOPS ÷ 带宽 6.96 TB/s ≈ **497 FLOP/Byte**）。
- 当算子的算术强度低于拐点时落在斜坡区（Memory-Bound），盲目提升算力无济于事，必须靠增大 batch、量化或缓存复用提高算术强度。

::: tip 实战速判口诀
- **看 Batch 大小秒判瓶颈**：稠密模型 Decode 阶段单 token 线性层的算术强度近似等于有效 Batch Size（FP16/BF16 下约 `Batch` FLOP/Byte，FP8 下约 `2 × Batch`）。若 `Batch < Ridge Point`，几乎必然是**显存带宽受限**——此时加投机解码、降权重比特或压 KV 体积最立竿见影。
- **用实测带宽画 Roofline**：切忌直接拿纸面理论峰值算拐点；如 B300 理论 8.0 TB/s 而实测 Triad 6.96 TB/s，按实测上界画出的 Roofline 才能准确判断算子是否已吃满硬件。
:::

## 参考资料

- [Modal GPU Glossary — Roofline Model](https://modal.com/gpu-glossary/performance/roofline-model)
- [Wikipedia — Roofline model](https://en.wikipedia.org/wiki/Roofline_model)
