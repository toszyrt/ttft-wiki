---
status: Verified
category: concept/hardware-interconnect/memory-hierarchy
categories: ["concept/hardware-interconnect/interconnect-comm"]
title_zh: "主机与显存传输"
short_title: "H2D / D2H"
aliases: ["H2D", "D2H", "Host to Device", "Device to Host", "Pinned Memory", "锁页内存"]
---
# H2D / D2H Transfer

H2D 是 Host to Device 的缩写，表示数据从主机内存传到 GPU 显存。反向传输称为 D2H。推理引擎将暂存在主机内存的 KV Cache 调回显存时，就会用到 H2D。

## 如何读机型页的数字

本站以 512 MB 锁页内存测量单卡传输，展示多次测试的带宽中位数。RTX 5090 测试机的 H2D 为 56.01 GB/s，D2H 为 56.46 GB/s。两者分别测量不同方向，不能相加当作单向速度。

同一张卡的显存 Triad 测试在 GPU 内部读写，测得 1.57 TB/s。估算主机缓存回传耗时，应该用 H2D 带宽。

## 估算一次回传需要多久

按 56.01 GB/s 持续传输 1 GB 数据，纯传输时间约为 17.9 毫秒。这里采用十进制单位。实际耗时还受分块大小、内存位置和并发传输影响。若回传与计算重叠，用户感受到的额外等待可能更短。

## 参考资料

- [CUDA 主机与设备内存模型](https://docs.nvidia.com/cuda/cuda-programming-guide/01-introduction/programming-model.html)
- [CUDA 数据传输与锁页内存最佳实践](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/index.html#pinned-memory)
