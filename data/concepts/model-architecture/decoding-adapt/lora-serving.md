---
status: Verified
category: concept/model-architecture/decoding-adapt
categories: ["concept/serving-scheduling/engines-runtime"]
aliases: ["LoRA", "Multi-LoRA", "S-LoRA", "Punica", "低秩适配"]
---
# Multi-LoRA

Low-Rank Adaptation（LoRA）通过冻结基础模型权重并附加极小的低秩旁路矩阵（A / B）实现轻量化微调；Multi-LoRA 推理支持在单套基座权重上并发服务数十至数百个不同业务适配器。

## 系统级优化要点

- **SGMV / Punica 融合内核**：把一个 batch 中不同请求对应的不同 LoRA 适配器打包在一次 GPU 核函数调用中完成，避免逐适配器循环启动开销。
- **适配器显存池化**：像管理 KV Cache 一样对高频 LoRA 权重做 GPU 常驻缓存、低频适配器按需从主机内存 H2D 换入。

## 参考资料

- [S-LoRA: Serving Thousands of Concurrent LoRA Adapters (arXiv:2311.03285)](https://arxiv.org/abs/2311.03285)
- [LoRA: Low-Rank Adaptation of Large Language Models (Hu et al., arXiv:2106.09685)](https://arxiv.org/abs/2106.09685)
