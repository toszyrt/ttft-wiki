---
status: Verified
category: concept/hardware-interconnect/memory-hierarchy
categories: ["concept/serving-scheduling/compilers-kernels"]
aliases: ["TMA", "Tensor Memory Accelerator", "异步张量搬运"]
requires:
  - { id: "hopper", note: "硬件异步张量拷贝引擎始于 Hopper (SM90) 并延续至 Blackwell" }
synergies:
  - { id: "sram-shared-memory", note: "由硬件直接从 Global Memory 异步装载多维分块进 Shared Memory" }
  - { id: "latency-hiding", note: "释放 Warp 寄存器与指令槽，将访存与 Tensor Core 计算深度重叠" }
---
# TMA

Tensor Memory Accelerator（TMA）是 Hopper（SM90）及 Blackwell 架构引入的专用硬件异步拷贝引擎，可在 HBM 与片上 Shared Memory 之间直接完成多维张量块搬运，解放寄存器与线程算力。

## 核心价值：把地址计算与搬运从 Warp 中剥离

在 Ampere（SM80）及更早架构中，哪怕使用 `cp.async`，线程束里的每个线程仍必须消耗大量指令槽和通用寄存器去计算多维张量偏移、越界判断（Predication）以及手动拼装防 Bank Conflict 的交错布局。

TMA 将这一整套逻辑下沉到了专用硬件单元：Host 端只需预先构造一张 **Tensor Map 描述符**（记录基址、多维 Shape、Stride、Box 尺寸与 Swizzle 模式），Kernel 内只需 **1 个线程** 发射单条异步指令，TMA 硬件即在后台完成：
1. **自动多维切片与边界零填充（Out-of-Bounds Zero Fill）**：省去所有边界 `if` 判断分支；
2. **硬件级 Swizzle 重排**：数据落入 Shared Memory 时自动按 32B/64B/128B 模式交错排布，消除 Tensor Core 读取时的 Bank Conflict；
3. **跨 SM Multicast（多播）**：在 Hopper/Blackwell Thread Block Cluster 中，可从 HBM 读一次数据直接广播到 Cluster 内多个 SM 的 Shared Memory，显著削减 L2/HBM 带宽压力。

## Warp Specialization 异步流水线

现代 Hopper / Blackwell 顶级推理核函数（CUTLASS 3.x、DeepGEMM、FlashAttention-3）普遍基于 TMA + WGMMA 构建 **生产者-消费者流水线（Warp Specialization）**：

```mermaid
flowchart LR
    P["Producer Warp Group (低寄存器预算)"] -->|"单线程发 TMA Tensor Map"| TMA["TMA 异步搬运引擎"]
    TMA -->|"自动 Swizzle + mbarrier 通知"| RING["Shared Memory 多级环形缓冲 (Stages 0..N)"]
    RING -->|"释放空槽信号"| P
    RING -->|"就绪数据喂给"| C["Consumer Warp Groups (高寄存器预算 · WGMMA)"]
```

- **动态寄存器重分配（`setmaxnreg`）**：Producer Warp 几乎不做计算，通过 Hopper 指令将多余寄存器让渡给 Consumer Warp Group（如 40 vs 232 寄存器/线程），既不溢写本地内存又维持深流水线重叠。
- **异步屏障（`mbarrier`）**：取代粗粒度的全块 `__syncthreads()`，让“搬运第 $k+1$ 块”与“计算第 $k$ 块”在硬件级真正并行。

## 推理优化关注点

- **字节对齐硬约束**：TMA 要求张量基址与行跨度（Stride）严格满足 **16 字节对齐**；若自定义量化权重或分页 KV Block 的步长未对齐，将无法走 TMA 快速路径。
- **Paged KV Cache 的挑战**：标准 TMA 面向连续多维张量，而 PagedAttention 的物理块在显存中是非连续页表；FlashAttention-3 / FlashInfer 通常以固定 Page Size（如 64/128 token）为单位，在页内发起 TMA 搬运以兼顾分页灵活性与硬件异步吞吐。

## 参考资料

- [Modal GPU Glossary — Tensor Memory Accelerator（CC BY 4.0）](https://modal.com/gpu-glossary/device-hardware/tensor-memory-accelerator)
- [FlashAttention-3: Fast and Accurate Attention with Asynchrony and Low-precision](https://arxiv.org/abs/2407.08608)
