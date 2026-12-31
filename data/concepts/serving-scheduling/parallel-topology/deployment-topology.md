---
status: Verified
category: concept/serving-scheduling/parallel-topology
title_zh: "部署拓扑"
short_title: "Topology"
aliases: ["部署拓扑", "集群规模", "单机多卡", "单机混部", "双机集群", "多机部署", "1P1D", "4P4D"]
---
# Deployment Topology

部署拓扑描述了推理服务在单机多卡或多机多卡上的实例切分方式（如单机混部 4×TP2、单机 PD 分离 1×P4+1×D4、双机 PD 分离 2×P4+1×D8），需综合权重体积、卡间 NVLink 域边界与机间 RDMA 带宽权衡选型。

## 常见拓扑模式对比

- **单机整机（TP8 / TP8+CP8）**：跨卡全走 NVLink，通信延迟极低，部署运维最简单。
- **单机多副本混部（如 4×(TP2+DP2)）**：故障域隔离清晰、无跨实例 KV 搬运，适合中小规模或低延迟均衡场景。
- **单机 / 多机 PD 分离**：解耦 Prefill 与 Decode 相互干扰，在高并发长上下文下实现更优 Goodput 与吞吐扩展性。

## 参考资料

- [DistServe: Disaggregating Prefill and Decoding for Goodput-optimized LLM Serving (arXiv:2401.09670)](https://arxiv.org/abs/2401.09670)
- [HuggingFace Ultra-Scale Playbook — Parallelism & Topology](https://huggingface.co/spaces/nanotron/ultrascale-playbook)
