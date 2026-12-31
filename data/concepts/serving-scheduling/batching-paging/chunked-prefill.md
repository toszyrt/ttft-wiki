---
status: Verified
category: concept/serving-scheduling/batching-paging
title_zh: "分块预填充"
aliases: ["Chunked Prefill", "分块预填充", "Prefill 分块", "chunked_prefill_size"]
---
# Chunked Prefill

Chunked Prefill（分块预填充）将超长输入的 Prefill 切分成固定大小的 token 块（如 8192 或 32768），与正在进行的 Decode 请求在同一个 iteration 中混合调度（Continuous Batching），防止单条超长输入“霸占” GPU 导致所有在线用户的 Decode 卡顿。

## 核心参数调优

- **`chunked_prefill_size`**：分块越小，对 Decode ITL/TPOT 的抖动越小，但 Prefill 本身的计算效率与 TTFT 可能略微下降；混部架构下通常需精细平衡。
- **与 PD 分离的关系**：在单机混部方案中，Chunked Prefill 是保住 TPOT P95/P99 的关键防线；在 PD 分离方案中，Prefill 节点可将 `chunked_prefill_size` 调大（如 131072）以吃满 Tensor Core，而 Decode 节点专注稳定低延迟输出。

::: tip Chunk 大小速选参考
- **混部场景**：通常从 `2048`–`8192` 起步；若业务对 TPOT P95 要求苛刻（如 ≤25 ms），宁可调小 Chunk 略微让渡 TTFT。
- **PD 分离 P 节点**：无在线 Decode 被打断的风险，可将 `chunked_prefill_size` 放大到 `65536`–`131072` 减少切分带来的多次注意力 KV 读取开销。
:::

## 参考资料

- [Sarathi-Serve：Chunked Prefill 论文](https://arxiv.org/abs/2403.02310)
