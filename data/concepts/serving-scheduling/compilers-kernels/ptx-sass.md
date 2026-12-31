---
status: Verified
category: concept/serving-scheduling/compilers-kernels
categories: ["concept/hardware-interconnect/compute-arch"]
aliases: ["PTX", "SASS", "NVCC", "CUDA 汇编"]
requires:
  - { id: "sm-warp", note: "最终由 ptxas 编译为对应 SM 架构的底层 SASS 机器指令" }
synergies:
  - { id: "cutlass", note: "极致优化 GEMM 与 MMA/WGMMA 指令排布时常需检查生成 SASS" }
  - { id: "triton", note: "Triton IR 经 LLVM 降级至 PTX 再编译到目标卡 SASS" }
---
# PTX / SASS

PTX（Parallel Thread Execution）是 NVIDIA GPU 跨架构的虚拟指令集 IR，SASS（Streaming Assembler）则是特定代际芯片真正执行的底层机器码；高性能算子调优常通过检视 SASS 确认寄存器溢出与流水线排布。

## 编译链路

CUDA C++ / Triton / CUTLASS → `nvcc` / LLVM 生成 **PTX** → 驱动 JIT 或 `ptxas` 编译为目标架构（如 `sm_90a`、`sm_100a`）的 **SASS** 二进制码。通过 `cuobjdump --dump-sass` 可精确核对是否命中目标 Tensor Core 指令、是否存在寄存器溢出（Local Memory Spill）。

## 参考资料

- [Modal GPU Glossary — PTX](https://modal.com/gpu-glossary/device-software/ptx)
- [Modal GPU Glossary — SASS](https://modal.com/gpu-glossary/device-software/sass)
