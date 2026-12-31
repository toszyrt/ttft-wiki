---
status: Verified
category: concept/hardware-interconnect/compute-arch
categories: ["concept/serving-scheduling/compilers-kernels"]
aliases: ["Tensor Core", "Tensor Cores", "张量核心", "MMA", "WGMMA", "UMMA"]
---
# Tensor Core

Tensor Core 是嵌入在 SM 中的专用矩阵乘加（MMA，D = A × B + C）硬件单元，单周期完成整块小矩阵运算，是现代大模型 Prefill 与 GEMM 算力的核心来源。

## 演进与指令级跃迁

从 Volta（第 1 代）到 Ampere（SM80）、Hopper（SM90）再到 Blackwell（SM100/SM103），Tensor Core 的单卡峰值算力比标量 CUDA Core 高出 **1–2 个数量级**，且编程协作粒度不断扩大：

| 架构代际 | Tensor Core 代数 | 核心矩阵指令 | 协作执行粒度 | 代表低精度格式 |
| --- | --- | --- | --- | --- |
| **Ampere (SM80)** | 第 3 代 | `mma.sync` | 单 Warp（32 线程） | TF32 / BF16 / FP16 / INT8 |
| **Hopper (SM90)** | 第 4 代 | `wgmma.mma_async` | Warp Group（4 Warp = 128 线程） | 新增原生 **FP8** (E4M3/E5M2) |
| **Blackwell (SM100/103)** | 第 5 代 | `tcgen05.mma` (UMMA) | 单线程异步发射 + 专属 **TMEM** | 新增原生 **NVFP4 / MXFP4** |

```mermaid
flowchart LR
    HBM["HBM 全局显存"] -->|"TMA 异步分块"| SMEM["Shared Memory (A / B Tiles)"]
    SMEM -->|"无须先拷贝到通用寄存器"| WGMMA["Tensor Core (WGMMA / UMMA)"]
    WGMMA -->|"FP32 累加防溢出"| ACC["累加器 (Registers / Blackwell TMEM)"]
    ACC -->|"Epilogue 量化与写回"| OUT["输出激活 Tensor"]
```

Hopper 的 **WGMMA** 允许矩阵操作数直接从 Shared Memory 喂给 Tensor Core，大幅缓解寄存器压力；Blackwell 更进一步在每个 SM 内开辟 256 KB 专用 **Tensor Memory（TMEM）** 存放累加器，让 1 个线程即可异步驱动整个 CTA（乃至 2-CTA 协同）的超大矩阵乘加。

## 推理优化关注点

- **Tile 维度对齐（$M, N, K$）**：Tensor Core 硬件指令对矩阵块大小有刚性要求（如 FP16/BF16 对齐 8/16，FP8/FP4 与 TMA 往往要求 16 字节或 64/128 通道对齐）。若词表大小或中间层维度未对齐，会触发 Padding 或回退到低效尾块核函数。
- **Decode 小 $M$ 饥饿问题**：在自回归 Decode 阶段，如果 Batch 只有 $M = 1$（向量-矩阵乘 GEMV），硬件依然按最小 Tile（如 $M = 16$ 或 $M = 64$）调度 Tensor Core，造成 $>90\%$ 算力空转。必须借助 **Continuous Batching** 凑大 $M$，或用 **MTP / 投机解码** 将单请求验证转化为 $M = k + 1$ 的小矩阵乘。
- **FP8 / FP4 累加精度陷阱**：Hopper 原生 FP8 WGMMA 内部累加器位宽受限，长 $K$ 维度 GEMM 容易产生精度漂移；DeepSeek / DeepGEMM 通过定期将局部累加值 **Promote 到 CUDA Core FP32 寄存器** 来兼顾高吞吐与无损精度。

::: tip 选型速查
判断一张卡跑某量化格式能否“真加速”而非“仅省显存”：看它是否具备该精度的**原生 Tensor Core**。例如 H200 有原生 FP8 但无原生 FP4，跑 FP4 只能走 W4A16/W4A8 反量化，仅在 Memory-Bound 的小 Batch Decode 提速，Prefill 反而不如 FP8。
:::

## 参考资料

- [Modal GPU Glossary — Tensor Core（CC BY 4.0）](https://modal.com/gpu-glossary/device-hardware/tensor-core)
- [NVIDIA Blackwell Architecture Technical Brief](https://resources.nvidia.com/en-us-blackwell-architecture)
