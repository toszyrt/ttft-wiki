---
status: Verified
category: concept/model-architecture/quantization
aliases: ["SmoothQuant", "W8A8", "INT8 量化"]
---
# SmoothQuant

SmoothQuant 是一种面向 W8A8（权重与激活同为 INT8）的训练后量化方法，通过数学等价的平滑缩放因子将激活中难以量化的极端离群值（Outliers）迁移至权重侧，解锁 INT8 Tensor Core 算力。

## 为什么激活比权重难量化

当模型参数超过数十亿规模时，激活张量的少数特定通道会出现幅值远大于其它通道的离群值，直接按张量量化会导致精度崩溃。SmoothQuant 引入逐通道缩放系数 $s$，令 $Y = (X \operatorname{diag}(s)^{-1}) (\operatorname{diag}(s) W)$，在数学等价前提下抹平激活峰值。

## 推理适用场景

在不支持原生 FP8 的 Ampere 架构（如 A800）上，SmoothQuant W8A8 是同时加速 Prefill 计算密集阶段与降低 Decode 显存占用的经典方案。

## 参考资料

- [SmoothQuant: Accurate and Efficient Post-Training Quantization (arXiv:2211.10438)](https://arxiv.org/abs/2211.10438)
