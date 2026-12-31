---
status: Verified
category: concept/model-architecture/quantization
aliases: ["AWQ", "Activation-aware Weight Quantization", "激活感知权重量化", "W4A16"]
synergies:
  - { id: "hbm", note: "W4A16 把权重访存量压缩 4 倍，专治中小 batch Decode 带宽瓶颈" }
alternatives:
  - { id: "gptq", note: "基于二阶 Hessian 误差补偿的经典 W4A16 权重量化" }
  - { id: "fp4", note: "在 Blackwell 上升级为激活+权重双 4-bit（W4A4）" }
---
# AWQ

Activation-aware Weight Quantization（AWQ）是一种低比特训练后权重量化方法（典型为 W4A16），通过观察激活分布保护约 1% 的关键显著权重通道，以极小精度损失将显存占用压缩至约 1/4。

## 核心思想

AWQ 发现大模型中不同权重通道的重要性并不均等：与高幅值激活相乘的少量显著通道决定了绝大部分输出精度。通过对这些通道做等价尺度放大（同时缩小对应激活），无需混合精度硬件即可把全部权重统一压到 INT4。

## 推理适用场景

在中小并发、Memory-Bound 主导的 Decode 场景（如单机 RTX 4090 / RTX 5090 / A800 部署开源模型），W4A16（Marlin / ExLlama 核函数）可将权重读取量减半至 1/4，显著提升单请求生成速度。

## 参考资料

- [AWQ: Activation-aware Weight Quantization for LLM Compression (arXiv:2306.00978)](https://arxiv.org/abs/2306.00978)
