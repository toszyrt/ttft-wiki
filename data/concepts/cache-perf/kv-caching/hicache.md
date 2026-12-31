---
status: Verified
category: concept/cache-perf/kv-caching
categories: ["concept/hardware-interconnect/memory-hierarchy"]
aliases: ["分层缓存", "Hierarchical Cache"]
requires:
  - { id: "h2d", note: "L1 显存 ↔ L2 主机内存吞吐受限于 PCIe/H2D 带宽" }
  - { id: "prefix-caching", note: "基于 Radix 前缀树管理跨层淘汰与预取" }
synergies:
  - { id: "mooncake", note: "接入 L3 分布式存储池实现跨机前缀共享" }
---
# HiCache

HiCache 是 SGLang 的分层 KV Cache 架构，将 GPU 显存作为 L1、主机内存（Host DRAM）作为 L2，并可进一步扩展接入 Mooncake 等分布式 L3 存储池，在长上下文多轮对话与高前缀复用场景下显著扩大有效缓存容量。

## 单机与多机分层拓扑

- **单机 L1 + L2 / 本地 L3**：Prefill 与 Decode 实例共享主机内存池（L2），热点 KV 块保留在 GPU 显存（L1），冷块异步卸载至 Host DRAM 或本地 NVMe；启动引擎前需确认各分片注册与内存额度一致。
- **多机共享 L3（搭配 Mooncake）**：通过独立存储节点与 RDMA 网络跨机共享前缀 KV 池，多台 Prefill 节点无需重复计算相同历史上下文，部署时需重点核对跨机 L3 地址、RDMA 设备绑定与主机锁页内存上限。

## 怎么验收

先用合成输入验证冷启动，再复用相同前缀观察各层命中量。命中 L2 或 L3 后仍然需要网络读取和 H2D 传输，应结合 TTFT 改善幅度与实际回读开销，确认省下的预填充时间能够覆盖数据搬运延迟。

::: warning 常见避坑
- **PCIe / NUMA 错配会拖垮 L2 回读**：多卡机上若 Host 内存未绑在对应 GPU 的本地 NUMA 节点，H2D 实测带宽可能腰斩，反而让 L2 命中比直接重算 Prefill 更慢。
- **L2 比例并非越大越好**：`hicache_ratio` 过大会挤占宿主机的页缓存与通信缓冲区，需为 RDMA 锁页内存与系统进程留足安全余量。
:::

## 参考资料

- [SGLang HiCache Design Documentation](https://docs.sglang.io/docs/advanced_features/hicache_design)
