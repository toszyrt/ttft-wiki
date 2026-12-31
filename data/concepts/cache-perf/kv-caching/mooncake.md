---
status: Verified
category: concept/cache-perf/kv-caching
categories: ["concept/hardware-interconnect/interconnect-comm"]
aliases: ["Mooncake Store", "Transfer Engine", "L3 缓存"]
requires:
  - { id: "rdma", note: "依赖 RoCE / IB 实现跨节点零拷贝直传" }
synergies:
  - { id: "sglang", note: "作为 SGLang PD 分离与 HiCache L3 官方后端" }
  - { id: "vllm", note: "可经 KV Connector 接入 vLLM 分布式缓存" }
---
# Mooncake

Mooncake 是面向大语言模型推理的以 KV Cache 为中心的分布式架构，包含高性能 KV 传输引擎（Transfer Engine）与跨节点分布式存储池（Mooncake Store），常作为 SGLang HiCache 的 L3 共享存储层。

## 分层架构中的位置

```text
GPU HBM (L1)  <── H2D / D2H ──>  主机内存 HiCache (L2)  <── RDMA / TCP ──>  Mooncake Store (L3: DRAM + SSD)
```

- **跨 Worker / 跨节点共享**：Worker 0 生成的长前缀 KV Cache 写入 Mooncake 后，Worker 1 收到相同前缀请求时可直接拉取复用，不必重算 Prefill。
- **支持大容积长稳回放**：在 AgentX 256K 等多轮长轨迹场景中，单机 DRAM 与 NVMe SSD 组成的 TB 级 L3 池可把缓存命中率推高至 90%–95% 以上。

## 调优关注点

生产部署时需同时权衡预取门槛（避免短前缀触发无谓回读）、写回策略（`write_through` vs `write_back`）以及 RDMA 传输带宽，防止 L3 回读阻塞导致 TTFT P95/P99 恶化。

::: tip 生产运维要点
- **启动顺序强约束**：务必先确认 Mooncake Master 与所有存储 Owner 分片注册就绪，再拉起推理引擎；若存储节点重启，需核对客户端重连与元数据恢复窗口，避免缓存静默降级为全量重算。
- **短前缀不要走 L3**：几百 token 的短前缀直接本地 Prefill 往往快过跨网查 L3，合理设置最小前缀命中门槛可大幅减少无效元数据请求。
:::

## 参考资料

- [Mooncake 开源仓库与设计文档](https://github.com/kvcache-ai/Mooncake)
- [Mooncake 论文（FAST '25）](https://arxiv.org/abs/2407.00079)
