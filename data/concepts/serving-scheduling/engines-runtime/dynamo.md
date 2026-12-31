---
status: Verified
category: concept/serving-scheduling/engines-runtime
categories: ["concept/serving-scheduling/parallel-topology"]
aliases: ["Dynamo", "Dynamo Snapshot"]
synergies:
  - { id: "pd", note: "内置分布式 PD 编排与 KV 事件驱动路由" }
  - { id: "checkpoint-restore", note: "Dynamo Snapshot 通过容器/显存快照压低扩缩容冷启动" }
  - { id: "kv-cache", note: "通过 KV 事件流维护全局块级前缀视图" }
---
# NVIDIA Dynamo

NVIDIA Dynamo 是面向分布式大规模推理的开源编排与运行时框架，涵盖 KV-Aware 智能路由、PD 分离调度、分布式 KV 存储管理以及基于 CRIU 的容器快照冷启动加速（Dynamo Snapshot）。

## 关键工程关注点

- **KV 事件驱动路由**：通过引擎实时上报 KV Block 事件构建全局路由索引，与 SMG 原生 Cache-Aware 路由形成路线对照。
- **Dynamo Snapshot 冷启动**：将已加载权重与初始化完成的推理进程（如 vLLM）制作成内存/显存快照，在扩容或故障恢复时秒级恢复服务，大幅压缩冷启动耗时。

## 参考资料

- [NVIDIA Dynamo Official Documentation](https://docs.nvidia.com/dynamo/)
- [NVIDIA Dynamo GitHub Repository (Apache-2.0)](https://github.com/ai-dynamo/dynamo)
