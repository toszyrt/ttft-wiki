---
status: Verified
category: concept/serving-scheduling/parallel-topology
categories: ["concept/hardware-interconnect/interconnect-comm"]
title_zh: "并行策略"
short_title: "Parallelism"
aliases: ["并行策略", "TP", "DP", "EP", "CP", "TP2", "TP4", "TP8", "DP2", "DP4", "DP8", "DP64", "EP1", "EP2", "EP4", "EP8", "CP4", "CP8", "DPA8", "Attn-DP", "张量并行", "专家并行", "数据并行", "上下文并行"]
requires:
  - { id: "nccl", note: "AllReduce / AllGather / All-to-All 集合通信执行层" }
  - { id: "nvlink", note: "机内高并发 TP 强依赖 NVLink 带宽" }
synergies:
  - { id: "collective-ops", note: "不同并行策略对应不同的通信原语开销特征" }
  - { id: "deployment-topology", note: "结合机内/跨机互联带宽决定 P 与 D 的切分形态" }
---
# Parallelism Strategies

大模型推理中常用的四种并行切分维度，分别用于切分单层矩阵、复制服务实例、切分 MoE 专家以及切分超长序列。

## 四种并行如何分工

| 并行方式 | 切分与显存分摊 | 主要通信原语 | 典型适用场景 |
| --- | --- | --- | --- |
| **TP** 张量 | 单层权重按列/行切分（权重 $1/TP$；GQA KV $1/TP$，MLA KV 会复制） | AllReduce（每层 2 次） | 降低单请求延迟、装下单卡放不下的大权重 |
| **DP** 数据 | 多组独立请求副本（各卡独占所服务请求的 KV，无权重分摊） | 无（或 Attention DP 协同） | 提升总吞吐、消除 MLA KV 重复并放大 MoE Batch |
| **EP** 专家 | MoE 路由专家分布到多卡（路由专家权重按 $1/EP$ 切分） | AllToAll（Dispatch + Combine） | 600B+ 大 MoE 模型释放海量 KV Cache |
| **CP** 上下文 | 长输入序列按 Token 切片（长上下文激活与 KV 均摊至 $CP$ 卡） | Ring / AllGather KV | 加速 128K–1M 超长上下文 Prefill TTFT |

## 现代 MoE 推理的“黄金组合”：DP Attention + EP FFN

在 DeepSeek-V3 / R1 等 **MLA + 超大 MoE** 模型上，传统纯 `TP8` 存在两大致命短板：一是 MLA 压缩后的低秩 KV 潜变量无法按头切分，纯 TP8 会在 8 张卡上**重复存 8 份相同的 KV Cache**；二是小 Batch 下 TP8 每层做 2 次 AllReduce 通信占比飙升。

因此现代推理引擎（SGLang / vLLM / NVIDIA Dynamo）普遍采用 **Attention 走 DP、MoE FFN 走 EP** 的解耦并行流：

```mermaid
flowchart LR
    REQ["并发请求池"] -->|"DP 拆分独立请求 (无重复 KV)"| ATTN["MLA Attention (DP8 · 各卡独占自己请求的 KV)"]
    ATTN -->|"AllToAll Dispatch (按 Top-K 专家路由)"| MOE["MoE 路由专家 (EP8 · 每卡仅存 1/8 专家权重)"]
    MOE -->|"AllToAll Combine"| OUT["归位回原 DP 卡生成下一个 Token"]
```

## 组合选型规律（结合互联层级）

- **低延迟优先（高 `tok/s/user`，如 50–150 tok/s）**：在单机 NVLink 域内提高 **TP** 尺寸（如 TP4 / TP8），把单步权重读取带宽拉满到 4–8 张卡聚合带宽。
- **高性价比吞吐优先（高 `tok/s/GPU`）**：尽可能缩小 TP、放大 **DP**，在 MoE 模型上配 **DP Attention + EP**（或在大集群里配合 PD 分离：Prefill 走 TP+CP 压 TTFT，Decode 走大 DP+EP 吃高并发）。
- **跨机（RDMA）**：严禁跨机大尺寸 TP；优先跨机 DP、跨机大 EP（如 DeepEP 32–72 卡 Decode 域）或跨机 PD 分离（如 2×P4 + 1×D8）。

::: warning 常见并行踩坑
- **盲目拉大 TP 反而降吞吐**：单卡或双卡就能放下的中等稠密模型（如 27B–32B），硬拆成 TP8 会让单卡 GEMM 过瘦且增加 128+ 次每步 AllReduce 同步，吞吐往往大幅劣于 `DP8` 或 `DP4 × TP2`。
- **GQA 头数必须整除 TP**：当模型的 `num_key_value_heads` 小于 TP 尺寸（例如 4 个 KV 头跑 TP8）时，KV 会在多卡上被重复复制，抵消显存分摊收益。
- **EP 负载倾斜（Straggler）**：若热门专家集中在同一张卡上，AllToAll Combine 会被迫等待最慢卡；生产环境需配合 **EPLB（专家负载均衡与热点冗余复制）**。
:::

## 参考资料

- [HuggingFace Ultra-Scale Playbook — 5D Parallelism（Apache-2.0）](https://huggingface.co/spaces/nanotron/ultrascale-playbook)
- [SGLang 并行与分布式部署文档](https://docs.sglang.ai/)
- [vLLM 分布式推理指南](https://docs.vllm.ai/en/stable/serving/distributed_serving.html)
