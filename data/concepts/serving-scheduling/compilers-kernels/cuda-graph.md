---
status: Verified
category: concept/serving-scheduling/compilers-kernels
categories: ["concept/hardware-interconnect/compute-arch"]
aliases: ["CUDA Graphs", "Graph Capture", "重捕图", "弹性图捕获"]
requires:
  - { id: "cuda-stream", note: "将多次 Kernel Launch 录制成单图提交，消除 CPU 派发瓶颈" }
synergies:
  - { id: "torch-compile", note: "图融合后配合 CUDA Graph 进一步压低小 batch Decode 延迟" }
  - { id: "ttft-tpot", note: "直接压缩每步解码的框架调度毛刺（TPOT）" }
---
# CUDA Graph

CUDA Graph 是 NVIDIA CUDA 提供的执行图机制，允许将一整串 GPU Kernel 启动、内存拷贝与流依赖关系预先录制（Capture）为静态有向无环图并一次提交（Replay），在高频小批量 Decode 迭代中大幅消除 CPU 侧逐算子发射开销并稳定尾延迟。

## 在推理优化中的关键关注点

- **为什么 Decode 离不开 CUDA Graph**：Decode 每步计算量小但算子调用次数极多，直接逐个下发很容易变成 CPU Launch Bound，导致 ITL / TPOT 抖动。
- **动态热重载与重捕图**：当在线替换模型权重、LoRA 适配层或 JIT 算子实现时，必须安全销毁旧图、重置缓存与尾图状态并重新捕获 CUDA Graph，否则执行流仍会跑在旧 Kernel 上。
- **与 Profiling 的配合**：使用 nsys / ncu 定位单算子耗时时，通常需区分图捕获前后的 launch 行为，避免把整张 Graph 当作单一黑盒而看不到内部核函数占比。

::: warning 显存与启动时间权衡
- **阶梯 Batch Size 捕获成本**：每多捕获一个 Batch Size 档位都会占用额外显存（用于图节点状态与固定 Scratchpad）并拉长服务启动时间；生产部署需根据实际并发分布设定合理的 `cuda_graph_max_bs`（通常 128–256），超出上限的极端大 Batch 自动回退 Eager 即可。
- **动态控制流不兼容**：CUDA Graph 要求算子序列与张量地址在图内静态固定，包含 Host-Device 同步（`.item()` / 动态分支）的自定义补丁会导致捕获直接报错。
:::

## 参考资料

- [NVIDIA CUDA C++ Programming Guide — CUDA Graphs](https://docs.nvidia.com/cuda/cuda-c-programming-guide/index.html#cuda-graphs)
- [NVIDIA CUDA Graph Best Practices for PyTorch](https://docs.nvidia.com/dl-cuda-graph/latest/)
