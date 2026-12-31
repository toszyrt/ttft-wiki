---
status: Verified
category: concept/cache-perf/kv-caching
categories: ["concept/hardware-interconnect/memory-hierarchy"]
title_zh: "键值缓存"
aliases: ["KV 缓存", "KVCache", "KV 存储", "KV 块", "KV 事件"]
requires:
  - { id: "hbm", note: "自回归解码每步都要从 HBM 读取完整历史 KV" }
synergies:
  - { id: "vram-capacity", note: "长上下文与高并发下 KV Cache 往往比权重更早吃满显存" }
  - { id: "hicache", note: "分级缓存将冷 KV 下沉到 Host RAM / SSD 扩大有效池" }
---
# KV Cache

KV Cache 保存注意力层已经算出的键向量（Key）和值向量（Value）。模型逐个生成 token 时，可以直接读取前面位置的结果，节省重复计算。

## 两种复用发生在什么时候

- 同一次生成中，每一步把新 token 的 Key 和 Value 加入缓存。后续步骤读取历史缓存，继续计算注意力。
- 不同请求之间，开启前缀缓存后，若输入开头相同且命中可复用的缓存块，引擎可以跳过这部分预填充。后面新生成的 token 仍需逐步解码。

## 为什么高命中率仍可能等很久

命中 GPU 显存中的缓存可以直接读取。若缓存暂存在主机内存，引擎还要通过 H2D 搬回数据。在 HiCache 中，若命中的是 L3 共享存储，还要考虑存储读取和网络传输。评估收益时，建议同时看各层命中量、回传耗时和首 token 延迟。

选型时还需为并发序列预留缓存空间。对于保留完整历史的常规注意力层，序列越长，缓存占用越大。滑动窗口等机制会改变增长方式，容量估算要结合模型结构。

::: tip 显存速算公式
标准 GQA 模型每 token 的 KV Cache 占用为：

$$\text{KV/token} = 2 \times L \times n_{\text{kv}} \times d_{\text{head}} \times \text{bytes}$$

例如 64 层、8 个 KV 头、128 维头宽、BF16（2 Bytes）时，单 token 占 **256 KiB**；一条 128K 序列就需要 **32 GiB** 显存。开启 FP8 KV Cache 可直接减半，而 MLA 架构可进一步压低至数十 KiB 级别。
:::

## 参考资料

- [Transformers 的 KV 缓存机制](https://huggingface.co/docs/transformers/en/cache_explanation)
- [缓存卸载与滑动窗口](https://huggingface.co/docs/transformers/en/kv_cache)
- [vLLM 自动前缀缓存与适用范围](https://docs.vllm.ai/en/latest/features/automatic_prefix_caching/)
