---
status: Verified
category: concept/model-architecture/quantization
categories: ["concept/serving-scheduling/engines-runtime"]
title_zh: "模型权重"
aliases: ["模型权重", "权重总量", "权重体积", "权重文件", "Weights", "Safetensors", "Checkpoint 权重"]
synergies:
  - { id: "precision-quantization", note: "权重位宽（BF16 / FP8 / FP4）直接决定显存静态基线与加载速度" }
  - { id: "vram-capacity", note: "权重加载后的剩余显存才属于 KV Cache 并发池" }
  - { id: "checkpoint-restore", note: "超大 MoE 权重冷启动耗时靠显存/容器快照优化" }
---
# Model Weights

模型权重是神经网络训练完成后固化的参数张量集合；现代开源大模型普遍采用 Hugging Face Safetensors 格式替代不安全的 Pickle 文件，支持零拷贝内存映射（mmap）与多卡并行分片加载，显著缩短百 GB 级模型启动耗时。

## 推理部署关注点

- **权重修订（Revision）**：同系列模型的不同权重快照（Revision / Commit）可能在视觉模块、量化缩放方式或 RoPE 配置上存在差异，上线与对比必须锁定精确修订号。
- **加载加速**：结合本地 NVMe 预热、RDMA 权重分发或 Dynamo / CRIU 快照恢复可将百 GB 级模型冷启动从数分钟压至数十秒。

## 参考资料

- [Hugging Face Safetensors Official Documentation](https://huggingface.co/docs/safetensors/index)
