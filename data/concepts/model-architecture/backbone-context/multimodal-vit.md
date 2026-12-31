---
status: Verified
category: concept/model-architecture/backbone-context
categories: ["concept/serving-scheduling/engines-runtime"]
title_zh: "视觉编码器"
short_title: "Vision (ViT)"
aliases: ["视觉编码器", "ViT", "多模态", "VLM", "Vision Encoder", "独立视觉编码器"]
synergies:
  - { id: "prefill-decode-phases", note: "图像编码处于 Prefill 前置路径，高分辨率多图易拉高 TTFT" }
  - { id: "prefix-caching", note: "对多轮对话中的重复图片哈希复用视觉 Token 与 KV" }
  - { id: "model:deepseek/deepseek-v4-1-flash", note: "内置 32 层 ViT 视觉编码器，支持纯文本模式释放显存" }
---
# Vision Encoder (ViT)

Vision Transformer（ViT，Dosovitskiy et al., 2020）将图像切分为固定尺寸 Patch 序列并经多层 Transformer 编码为视觉特征；多模态大模型（VLM）通常配备独立 24–32 层 ViT 将图像/视频投影进文本主干，纯文本高并发服务中按需关闭视觉分支可释放可观显存给 KV Cache。

## 推理优化关注点

- **视觉编码批处理（ViT Batching）**：动态分辨率图像会导致视觉特征长度不一，需要独立组批与图像特征缓存。
- **纯文本裁剪**：当线上业务 100% 为纯文本请求时，显式禁用视觉模块可省去 ViT 权重与激活显存，直接增大文本最大并发数。

## 参考资料

- [An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale (Dosovitskiy et al., arXiv:2010.11929)](https://arxiv.org/abs/2010.11929)
