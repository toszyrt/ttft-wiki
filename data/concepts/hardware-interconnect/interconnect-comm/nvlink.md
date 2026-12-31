---
status: Verified
category: concept/hardware-interconnect/interconnect-comm
categories: ["concept/serving-scheduling/parallel-topology"]
aliases: ["NVSwitch", "NVLink 5.0", "NVLink 4.0"]
---
# NVLink

NVLink 是 NVIDIA 专为多 GPU 机内互联设计的高速点对点总线，搭配 NVSwitch 可让 8 卡（乃至 GB200/GB300 NVL72 机柜）以全互联方式共享高带宽低延迟通道。

## 代际带宽参考

| 平台 | NVLink 代际 | 单卡双向总带宽 | 相比 PCIe 5.0 ×16 |
| --- | --- | ---: | ---: |
| H100 / H200 / H20 | NVLink 4.0 | 900 GB/s | ~7× |
| B200 / B300 SXM6 | NVLink 5.0 | 1,800 GB/s | ~14× |
| RTX 5090 / L40S | 无（仅 PCIe） | 128 GB/s（PCIe 5.0） | 1× |

## 对推理拓扑的直接影响

高带宽 NVLink 让 TP4 / TP8 与机内 EP8 的通信占比压到极低；而在无 NVLink 的 PCIe 机型（如 RTX 5090、L40S）上，8 卡 AllReduce 带宽往往只有 30–50 GB/s，更适合单卡/双卡独立副本（DP）而不是 8 卡 TP。

::: tip 核验卡间互联健康度
上线前务必跑一次 `nvidia-smi topo -m` 与 `nccl-tests`（`all_reduce_perf`）：正常 SXM 机型卡间应全部显示 `NV*`（NVSwitch 全互联），若发现退化为 `PIX` / `PHB` / `SYS` 说明驱动、Fabric Manager 或链路异常，TP 性能会直接掉一个量级。
:::

## 参考资料

- [NVIDIA NVLink 与 NVSwitch 架构](https://www.nvidia.com/en-us/data-center/nvlink/)
