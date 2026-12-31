---
status: Verified
category: concept/serving-scheduling/batching-paging
categories: ["concept/cache-perf/kv-caching"]
aliases: ["PagedAttention", "分页注意力", "分页 KV", "KV Block"]
requires:
  - { id: "kv-cache", note: "将连续 KV 显存按固定 Block 切分，消除碎片" }
synergies:
  - { id: "continuous-batching", note: "动态分配/回收物理块让高并发迭代调度成为可能" }
  - { id: "prefix-caching", note: "按 Block 哈希做 Copy-on-Write 共享公共前缀" }
---
# PagedAttention

PagedAttention 借鉴操作系统虚拟内存分页机制，将连续逻辑序列的 KV Cache 切分为固定大小（如 16/64 token）的非连续物理显存块按需分配，近乎消除显存碎片并支持写时复制（Copy-on-Write）前缀共享。

## 解决的核心痛点

传统静态预分配必须为每个请求一次性预留 `max_model_len` 连续显存，导致 60%–80% 的显存被未使用的内部碎片浪费；PagedAttention 通过块表（Block Table）做逻辑块到物理块的映射，可将 KV Cache 显存浪费压缩至 4% 以下，直接放大有效批大小。

::: tip Block Size 调优提示
- **小块（16 token）**：碎片极低、前缀共享粒度更细，但块表查表与非连续访存开销略高。
- **大块（64 / 128 token）**：更契合 FlashAttention-3 / FlashMLA 与 HiCache 跨层 DMA 搬运吞吐，但短回复末尾平均浪费半个块。多级缓存与 MLA 场景通常优先选用 64 对齐块大小。
:::

## 参考资料

- [Efficient Memory Management for Large Language Model Serving with PagedAttention (arXiv:2309.06180)](https://arxiv.org/abs/2309.06180)
