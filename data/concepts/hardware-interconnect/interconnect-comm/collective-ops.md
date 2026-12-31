---
status: Verified
category: concept/hardware-interconnect/interconnect-comm
categories: ["concept/serving-scheduling/parallel-topology"]
title_zh: "集合通信原语"
short_title: "Collectives"
aliases: ["AllReduce", "All-Reduce", "AllGather", "All-Gather", "ReduceScatter", "Reduce-Scatter", "AllToAll", "All-to-All", "集合通信", "集合通信原语"]
---
# Collective Operations

集合通信原语描述多张 GPU 协同交换与归约张量的基本通信模式，其中 AllReduce 主导张量并行，AllToAll 主导 MoE 专家并行，AllGather / ReduceScatter 主导序列与上下文并行。

## 四大核心原语与通信量公式

在 $N$ 张 GPU 协同通信、单卡张量大小为 $M$ 字节时，不同原语的理论最小收发流量与延迟特征截然不同（以经典 **Ring / Tree** 算法为基准，不含 NVSwitch 硬件多播加速）：

| 原语 | 语义 | 单卡理论算法通信量（Ring） | 大模型推理典型场景 |
| --- | --- | --- | --- |
| **AllReduce** | 各卡贡献同形状张量，归约求和后分发给全部卡（等价于 `ReduceScatter + AllGather`） | $2 \cdot \frac{N-1}{N} \cdot M$ | Tensor Parallelism（TP）每层 Attention / FFN 输出汇总 |
| **AllGather** | 将各卡 $M/N$ 分片拼接并广播给全部卡 | $\frac{N-1}{N} \cdot M$ | Sequence Parallelism 恢复完整激活、权重分片收集 |
| **ReduceScatter** | 归约求和并将结果按 $M/N$ 切分回各卡 | $\frac{N-1}{N} \cdot M$ | TP + SP 拆分 AllReduce，降低单卡峰值激活显存 |
| **AllToAll** | 每张卡向其它每张卡发送各自不同的数据块 | $\frac{N-1}{N} \cdot M$（不均衡时受最慢卡拖尾） | MoE 路由 **Dispatch**（分发 token 到目标专家）与 **Combine**（汇总结果） |

```mermaid
flowchart LR
    subgraph TP["张量并行 (TP) · AllReduce = ReduceScatter + AllGather"]
        G1["GPU 0..N-1 各自局部输出"] -->|"ReduceScatter"| RS["各卡拿到 1/N 归约分片"]
        RS -->|"AllGather"| AG["全卡恢复一致完整张量"]
    end
    subgraph EP["专家并行 (EP) · AllToAll Dispatch / Combine"]
        TK["按 Gate 路由分组的 Tokens"] -->|"AllToAll Dispatch"| EXP["目标 GPU 上的路由专家 FFN"]
        EXP -->|"AllToAll Combine"| RET["按原序还原回各请求卡"]
    end
```

## 延迟受限 vs 带宽受限（Decode 与 Prefill 的关键分水岭）

通信总耗时可近似拆为 **启动延迟（$\alpha$）+ 传输带宽项（$\beta \cdot \text{Volume}$）**：
$$T_{\text{comm}} \approx \alpha_{\text{launch}} + \frac{\text{Volume}}{B_{\text{link}}}$$

- **Decode 小 Batch 阶段（Latency-Bound）**：一次 TP8 AllReduce 的数据量可能只有几百 KB（如 $B=8, H=7168, \text{BF16} \Rightarrow 112\text{ KB}$），传输时间几乎忽略不计，瓶颈完全落在 **Kernel 启动与同步延迟 $\alpha$**（每层 2 次 × 60+ 层 = 每生成 1 个 token 触发 120+ 次全局同步）。这也是为什么小包场景下 **Custom One-Shot / Two-Shot NVLink AllReduce** 与 **NVLS（NVSwitch 硬件组播）** 比标准 Ring NCCL 快数倍。
- **Prefill / 大 Batch MoE 阶段（Bandwidth-Bound）**：单次通信量达到数十 MB，受限于互联有效带宽 $B_{\text{link}}$，核心手段变为 **计算-通信重叠（Comm-Compute Overlap）**，如 DeepEP 的低延迟双缓冲 AllToAll（如 DeepSeek-V3/R1 的 Two-Batch Overlap / TBO）。

::: tip 跨机互联红线
机内 NVLink 双向带宽达 **900–1,800 GB/s**，延迟仅微秒级；跨机 InfiniBand / RoCE 单卡通常仅 **50–100 GB/s**（差一个数量级）。因此 **TP AllReduce 必须锁死在单机 NVLink 域内**；跨机扩展优先使用无高频同步的 DP 或可异步重叠的跨机 EP / PD 分离 KV 传输。
:::

## 参考资料

- [HuggingFace Ultra-Scale Playbook — Collective Operations & Math（Apache-2.0）](https://huggingface.co/spaces/nanotron/ultrascale-playbook)
- [NVIDIA NCCL Collective Operations](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/usage/collectives.html)
