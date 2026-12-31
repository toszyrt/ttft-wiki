---
status: Verified
category: concept/serving-scheduling/compilers-kernels
aliases: ["Triton", "OpenAI Triton", "Triton Kernel"]
synergies:
  - { id: "torch-compile", note: "作为 TorchInductor 默认的 GPU 代码生成后端" }
  - { id: "kernel-patch", note: "新模型特殊融合算子最快的研发与热补丁手段" }
alternatives:
  - { id: "cutlass", note: "C++ 模板级极致手写 GEMM / Tensor Core 控制力" }
---
# Triton

Triton 是 OpenAI 开源的类 Python GPU 编程语言与编译器，以程序块（Tile / Block）而非单线程为抽象粒度，自动处理内存合并、片上共享内存分配与指令调度，大幅降低自定义推理算子的编写门槛。

## 在大模型推理中的应用

vLLM、SGLang 与 PyTorch Inductor 广泛使用 Triton 实现融合 MoE（Fused MoE）、PagedAttention、量化反量化与线性注意力核函数，使算法与系统工程师能用几十行 Python 代码达到接近手写 CUDA 的性能。

::: warning 生产部署避坑
- **首次 JIT 编译抖动**：Triton Kernel 首次遇到新 Shape 会现场编译并 Autotune，可能导致服务刚上线前几分钟 TTFT 飙升；生产镜像务必预热或持久化 Triton Cache（`TRITON_CACHE_DIR`）与已标定好的 `configs` JSON。
- **极致硬件特性滞后**：像 Hopper WGMMA 或 Blackwell 原生 NVFP4/tcgen05 极细粒度流水，初期通常先由 CUTLASS / DeepGEMM 跑出极限性能，再逐步下沉到 Triton。
:::

## 参考资料

- [Triton Language Documentation](https://triton-lang.org/main/index.html)
