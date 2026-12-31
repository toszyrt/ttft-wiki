---
status: Verified
category: concept/hardware-interconnect/interconnect-comm
categories: ["concept/serving-scheduling/parallel-topology"]
aliases: ["RDMA", "RoCE", "RoCEv2", "RoCE v2", "RoCE LAG", "InfiniBand", "IB", "GPUDirect RDMA", "GPUDirect"]
---
# RDMA / RoCE

RDMA（Remote Direct Memory Access）允许网卡绕过操作系统内核协议栈与 CPU 拷贝，直接在两台节点（或跨进程）的注册内存/显存之间传输数据；RoCE（RDMA over Converged Ethernet）是在以太网上承载 RDMA 的主流形态。

## 在推理优化中的核心作用

1. **跨机 PD 分离 KV 传输**：Prefill 节点算完长前缀 KV Cache 后，通过 GPUDirect RDMA 直接写入 Decode 节点显存，避免 TCP 栈造成的 CPU 飙升与尾延迟放大。
2. **Mooncake L3 共享存储互联**：当多个 Worker 共享 800 GiB DRAM + NVMe SSD 组成 L3 KV 池时，RDMA 显著降低跨进程回读的 TTFT 开销。
3. **跨机 MoE EP All-to-All**：双机及以上规模部署 DeepSeek 等大 MoE 时，双路 400G/800G RoCE 直接决定专家通信耗时上限。

## 排障清单

启用 RDMA 前需核对：网卡设备映射、容器特权与锁页内存（`IPC_LOCK` / `memlock`）配额、PFC/ECN 无损以太网流控状态以及正确的 `NCCL_IB_HCA` / `MC_IB_DEVICE` 列表。

::: warning 隐性降级陷阱
很多时候容器内看似正常启动，实际因缺少 `/dev/infiniband` 映射或 `memlock unlimited` 限制，NCCL / Mooncake 悄悄回退到了 TCP Socket——吞吐会暴跌 10 倍以上。务必在启动日志中显式确认命中 `NET/IB` 且单链路 `ib_write_bw` 达标。
:::

## 参考资料

- [NVIDIA GPUDirect RDMA 官方文档](https://docs.nvidia.com/cuda/gpudirect-rdma/)
- [Mooncake Transfer Engine](https://kvcache-ai.github.io/Mooncake/design/transfer-engine/index.html)
- [Wikipedia — Remote direct memory access (RDMA)](https://en.wikipedia.org/wiki/Remote_direct_memory_access)
