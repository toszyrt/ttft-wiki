---
status: Verified
category: concept/hardware-interconnect/memory-hierarchy
categories: ["concept/cache-perf/kv-caching"]
title_zh: "高带宽显存"
aliases: ["HBM", "HBM2e", "HBM3", "HBM3e", "显存带宽", "单卡显存带宽", "显存 Triad", "显存 Copy", "GPU VRAM", "Global Memory"]
synergies:
  - { id: "memory-coalescing", note: "合并访存决定实际能跑出理论 HBM 带宽的百分之多少" }
  - { id: "vram-capacity", note: "容量与带宽共同锁定单卡可承载的模型尺寸与最大并发" }
---
# HBM

High Bandwidth Memory（HBM）是数据中心 GPU 采用的 3D 堆叠片外显存，以超宽位宽提供数 TB/s 级显存带宽，直接决定了大模型权重容量上限、KV Cache 空间与 Decode 阶段生成速度。

## 为什么 HBM 带宽决定 Decode 吞吐

自回归生成每个新 token 时，GPU 必须把全部激活权重与当前序列的 KV Cache 从 HBM 读入片上 SRAM。以单卡 8 TB/s（B300）或 4 TB/s（H20）计，Decode 阶段绝大多数时间受限于 HBM 访存带宽（Memory-Bound）。

## 典型代际与实测带宽参考

- **HBM2e**：A800 80 GB（理论 2.04 TB/s）
- **HBM3 / HBM3e**：H20 96 GB / H20-3e 141 GB（理论 4.0–4.8 TB/s，实测显存 Triad 约 3.69 TB/s）、B300 268 GiB（理论 8.0 TB/s，实测显存 Triad 6.96 TB/s / 显存 Copy 6.54 TB/s）

::: tip 理论带宽 vs 实测 Triad 带宽
建模 Roofline 拐点或估算 Decode 单步耗时时，应以 **显存 Triad / 显存 Copy** 实测值为准（通常为纸面理论峰值的 85%–92%），而非直接按理论峰值倒推。
:::

## 参考资料

- [Modal GPU Glossary — GPU RAM](https://modal.com/gpu-glossary/device-hardware/gpu-ram)
- [Wikipedia — High Bandwidth Memory (HBM)](https://en.wikipedia.org/wiki/High_Bandwidth_Memory)
