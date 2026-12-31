---
status: Verified
category: concept/model-architecture/quantization
categories: ["concept/hardware-interconnect/compute-arch"]
aliases: ["INT8", "INT4", "整数量化"]
---
# INT8 / INT4

INT8（8-bit 整数）与 INT4（4-bit 整数）是经典的定点数整数量化格式，通过仿射或对称缩放因子（Scale / Zero-Point）将浮点权重或激活映射为均匀整数网格；代表方案包括混合精度分解离群值的 LLM.int8() 以及 W4A16 权重量化，在缺乏原生 FP8/FP4 指令的架构（如 Ampere A800）或显存受限场景中广泛应用。

## 两种主流落地路径

| 方案形态 | 典型代表 | 算子机制 | 适用场景 |
| --- | --- | --- | --- |
| **W8A8 (INT8)** | SmoothQuant | 权重量化 + 激活量化，调用 INT8 Tensor Core GEMM | 兼顾算力提升与显存减半（A800 / 存量 GPU 集群） |
| **W4A16 (INT4)** | AWQ / GPTQ | 仅权重压至 4 bit，Decode 阶段由反量化核函数（如 Marlin）即时解包回 FP16 / BF16 | 显存容量受限或小并发 Decode 带宽瓶颈场景 |

## 与 FP8 / FP4 浮点量化的对比

整数网格间距均匀，对大模型中常见的极端离群值（Outliers）更敏感，需要 SmoothQuant 迁移或 AWQ 通道保护；而在 Hopper / Blackwell 等具备原生低比特浮点 Tensor Core 的新一代 GPU 上，FP8 与 NVFP4 / MXFP4 通常能以更低校准成本获得更优的吞吐与精度平衡。

## 参考资料

- [LLM.int8(): 8-bit Matrix Multiplication for Transformers at Scale (Dettmers et al., arXiv:2208.07339)](https://arxiv.org/abs/2208.07339)
- [A Survey of Quantization Methods for Efficient Neural Network Inference (Gholami et al., arXiv:2103.13630)](https://arxiv.org/abs/2103.13630)
