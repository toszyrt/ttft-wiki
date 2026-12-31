---
status: Verified
category: concept/hardware-interconnect/compute-arch
categories: ["concept/serving-scheduling/compilers-kernels"]
aliases: ["CUDA", "CUDA Kernel", "CUDA 编程模型", "Thread Block", "Grid"]
---
# CUDA

CUDA 是 NVIDIA GPU 的通用并行计算平台与编程模型，通过主机（Host CPU）向设备（Device GPU）发射由 Grid → Thread Block → Warp → Thread 组织的核函数（Kernel），支撑了绝大多数现代大模型推理算子与引擎。

## 参考资料

- [Modal GPU Glossary — CUDA Programming Model](https://modal.com/gpu-glossary/device-software/cuda-programming-model)
- [NVIDIA CUDA C++ Programming Guide](https://docs.nvidia.com/cuda/cuda-c-programming-guide/)
- [Wikipedia — CUDA](https://en.wikipedia.org/wiki/CUDA)
