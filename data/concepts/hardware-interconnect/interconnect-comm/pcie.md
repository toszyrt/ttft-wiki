---
status: Verified
category: concept/hardware-interconnect/interconnect-comm
aliases: ["PCIe", "PCIe Gen4", "PCIe Gen5", "PCIe P2P", "PCIe Switch", "PCIe ACS", "IOMMU"]
---
# PCIe

PCI Express（PCIe）是连接主机 CPU、系统内存、网卡（RDMA NIC）与 GPU 的通用高速串行总线；消费级显卡（如 RTX 4090 / RTX 5090）缺少 NVLink，多卡通信与 H2D 均高度依赖 PCIe 拓扑。

## 带宽参考（×16 通道单向）

- **PCIe 4.0 ×16**：理论 ~31.5 GB/s（实测锁页内存 H2D 约 24–26 GB/s），用于 A800 / RTX 4090。
- **PCIe 5.0 ×16**：理论 ~63 GB/s（实测锁页内存 H2D 约 48–57 GB/s），用于 H20 / B300 / RTX 5090。

## 推理优化关注点

- **无 NVLink 机型的跨 Switch 惩罚**：在无 NVLink 机型上运行 TP4 / TP8 时，跨 NUMA 节点与跨 PCIe Root Complex 会导致 AllReduce 延迟陡增，通常需确认是否处于同一 PCIe Switch（PIX/PXB）下并尽量优先采用数据并行（DP）或更小 TP 切分。
- **PCIe ACS 与 IOMMU 透传**：多网卡 GPUDirect RDMA 与跨机 PD 分离场景下，若 PCIe Switch 桥开启了 **PCIe ACS（Access Control Services）** 或内核未配置 `iommu=pt`（透传模式），GPU 与同 Switch 网卡间的 P2P 流量会被迫绕行 CPU Root Complex，导致跨机通信吞吐腰斩。

## 参考资料

- [NVIDIA CUDA Best Practices — Host-Device Transfer](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/)
- [Wikipedia — PCI Express](https://en.wikipedia.org/wiki/PCI_Express)
