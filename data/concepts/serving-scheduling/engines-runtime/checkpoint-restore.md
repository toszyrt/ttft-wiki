---
status: Verified
category: concept/serving-scheduling/engines-runtime
title_zh: "容器快照恢复"
short_title: "CRIU Snapshot"
aliases: ["CRIU", "快照恢复", "快照冷启动", "容器快照", "GPU Snapshot", "Checkpoint/Restore"]
---
# Checkpoint / Restore (CRIU)

CRIU（Checkpoint/Restore in Userspace）配合 NVIDIA cuda-checkpoint 与 CUDA 驱动 Checkpointing API，可先锁定并导出进程 GPU 显存与上下文状态、再由 CRIU 冻结 Linux 进程镜像为快照文件，在弹性扩容或故障重启时跳过百秒级模型加载与图捕获实现秒级恢复。

## 在推理运行时中的价值

- **缩短冷启动时间**：大模型加载权重、初始化分布式进程组与捕获 CUDA Graph 常耗时数十秒至数分钟，快照恢复可将该过程压缩至数秒级。
- **工程权衡**：需重点关注快照体积、页面按需回填（Page Cache / Writeback）对恢复后首批请求 TTFT/ITL 的短暂影响，以及与驱动、容器运行时的版本兼容性。

## 参考资料

- [CRIU Official Wiki — GPU Checkpointing](https://criu.org/index.php?title=GPU_Checkpointing)
- [NVIDIA Technical Blog — Checkpointing CUDA Applications with CRIU](https://developer.nvidia.com/blog/checkpointing-cuda-applications-with-criu/)
- [NVIDIA/cuda-checkpoint GitHub & CUDA Driver Checkpoint API](https://github.com/NVIDIA/cuda-checkpoint)
