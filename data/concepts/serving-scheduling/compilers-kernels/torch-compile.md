---
status: Verified
category: concept/serving-scheduling/compilers-kernels
aliases: ["torch.compile", "TorchCompile", "TorchInductor", "TorchDynamo"]
---
# torch.compile

torch.compile 是 PyTorch 2.x 引入的即时编译栈，通过 TorchDynamo 捕获 Python 计算图并交由 TorchInductor 自动完成算子融合与 Triton 代码生成，显著降低小算子 Python 调度与显存读写开销。

## 推理引擎中的角色

在 vLLM 与 SGLang 中，`torch.compile` 常与 CUDA Graph 协同使用：前者将逐元素算子（RMSNorm、SiLU、残差加、量化缩放）自动融合为单个 Triton 内核，后者把融合后的内核序列固化为整图回放，兼顾开发灵活性与接近手写 C++ 的执行效率。

## 参考资料

- [PyTorch torch.compile Tutorial](https://pytorch.org/tutorials/intermediate/torch_compile_tutorial.html)
