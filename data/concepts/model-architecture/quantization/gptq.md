---
status: Verified
category: concept/model-architecture/quantization
aliases: ["GPTQ", "Generalized Post-Training Quantization"]
---
# GPTQ

GPTQ 是一种基于近似二阶海森矩阵（Hessian）信息的训练后 4-bit 权重量化算法，通过逐块量化并实时补偿未量化权重的误差，实现低困惑度损失的模型压缩。

## 与 AWQ 的取舍

- **校准成本**：GPTQ 需对校准集做二阶近似与逆矩阵计算，校准耗时高于 AWQ，且对校准集分布更敏感。
- **推理内核**：在线推理阶段两者均可复用高速反量化矩阵乘内核（如 Marlin W4A16 Kernel），在消费级显卡与 A800 上表现相近。

## 参考资料

- [GPTQ: Accurate Post-Training Quantization for Generative Pre-trained Transformers (arXiv:2210.17323)](https://arxiv.org/abs/2210.17323)
