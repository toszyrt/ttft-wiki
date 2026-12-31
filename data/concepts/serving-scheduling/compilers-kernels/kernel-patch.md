---
status: Verified
category: concept/serving-scheduling/compilers-kernels
categories: ["concept/serving-scheduling/engines-runtime"]
title_zh: "算子与内核补丁"
aliases: ["Kernel Patch", "内核补丁", "算子补丁", "热补丁", "热重载"]
synergies:
  - { id: "kernel-libraries", note: "算子补丁通常直接作用在 FlashInfer / DeepGEMM / sgl-kernel 之上" }
---
# Kernel Patch

内核补丁指在官方推理引擎或底层算子库发布版本之上叠加的针对性代码改动（如新架构算子适配、Bug 修复或融合优化）。复现任意部署方案时，需先明确补丁所处的应用阶段与构建指纹，确保实验结果可追溯。

## 部署清单里的三种应用阶段

| 阶段 | 核对内容 |
| --- | --- |
| `build` | 在容器镜像构建期打入补丁。需固定基础镜像摘要、代码 commit、补丁顺序与构建产物哈希。 |
| `image` | 运行镜像已内置修改。需公开对应上游构建来源或 Dockerfile 与镜像 digest，避免重复应用。 |
| `startup` | 容器启动期对目标路径应用热补丁。需校验原始文件与补丁后文件指纹，并在启动推理进程前完成依赖检查。 |

## 工程复现要点

- **禁止仅记录浮动标签**：只写 `:latest` 无法保证两次拉取为同一二进制产物，公开方案应固定上游版本 tag 或 SHA256 digest。
- **及时回归上游**：一旦补丁合入 SGLang / vLLM / FlashInfer 主干，应尽快移除定制补丁层，降低升级与维护成本。

## 参考资料

- [Git — `git apply` Documentation](https://git-scm.com/docs/git-apply)
- [Docker Build Best Practices — Pin Base Image Versions](https://docs.docker.com/build/building/best-practices/#pin-base-image-versions)
