---
status: Verified
category: concept/model-architecture/backbone-context
categories: ["concept/serving-scheduling/parallel-topology"]
title_zh: "混合专家"
aliases: ["Mixture of Experts", "混合专家", "路由专家", "共享专家", "DeepEP"]
synergies:
  - { id: "parallelism", note: "EP（专家并行）+ DP Attention 是大 MoE 提效核心" }
  - { id: "nvlink", note: "卡间高带宽 All-to-All 分发决定 EP 扩展效率" }
  - { id: "rdma", note: "跨机 EP 依赖 RDMA 低延迟通信内核（如 DeepEP）" }
  - { id: "speculative-decoding", note: "Decode 阶段批量激活更多专家，摊薄权重读取开销" }
---
# MoE

MoE（Mixture of Experts，混合专家）通过门控路由器在每个 token 上仅激活少量专家子网络（FFN），在不成比例增加单步计算量的前提下把总参数量扩展到数百亿甚至数千亿。

## 推理部署特征

MoE 模型对显存容量和集合通信的要求与稠密模型截然不同：

- **显存看总参，计算看激活参**：整机或跨机集群必须装下所有专家权重，但单 token 计算量只与激活专家数有关。
- **All-to-All 通信热点**：采用专家并行（EP）时，每个 token 需跨卡分发（Dispatch）到目标专家再聚合（Combine），对 NVLink 与 RDMA 带宽极敏感。
- **负载倾斜（Expert Imbalance）**：热点专家会导致部分 GPU 排队拖尾，需结合路由均衡与 DeepEP 等通信重叠内核缓解。

## 工程实践要点

大并发场景下，Prefill 阶段往往偏计算受限，Decode 阶段受限于专家权重读取带宽与 All-to-All 延迟，因此常与 PD 分离、DP + EP 组合使用。

::: tip 为什么大 MoE 普遍推崇「DP Attention + EP」？
纯 TP 切分 256/384 个细粒度专家时，每张卡分到的单个矩阵维度过窄、GEMM 效率暴跌，且每层都要同步两次 AllReduce；改用 **DP Attention + EP** 后，各卡独立并发处理不同请求的 Attention，再通过一次高效 All-to-All 路由到对应专家卡执行 Grouped GEMM，显著提高算力利用率和全局并发上限。
:::

## 参考资料

- [DeepEP 高性能 MoE 通信库](https://github.com/deepseek-ai/DeepEP)
- [DeepSeek-V3 技术报告](https://arxiv.org/abs/2412.19437)
- [Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity (arXiv:2101.03961)](https://arxiv.org/abs/2101.03961)
- [Wikipedia — Mixture of experts](https://en.wikipedia.org/wiki/Mixture_of_experts)
