---
status: Verified
category: concept/cache-perf/eval-metrics
title_zh: "推理成本与 ROI"
short_title: "Cost & ROI"
aliases: ["ROI", "成本与 ROI", "推理经济性", "月租", "经济性", "保本折扣", "输入单价", "输出单价", "缓存单价", "命中单价", "扣租月余额", "成本测算"]
---
# Inference Economics & ROI

自建推理经济性以单位算力月租成本对比同等实测吞吐折算的官方 API 销售额（计入缓存命中折扣、峰谷系数、对外售价折扣与机器利用率），核心衡量指标为扣租月余额、保本最低折扣与保本最低利用率。

## 核心测算公式

- **加权输入单价** = $(1 - \text{cache}) \times P_{\text{in}} + \text{cache} \times P_{\text{cached}}$
- **预计月销售额** = 每秒产值 × 月秒数 × 峰谷权重 × 利用率 × 对外折扣
- **扣租月余额** = 预计月销售额 − 方案折算 GPU 月租

详见 [计费与销售假设](/pricing/scenario/) 及各 [最佳实践方案](/plans/) 页的 4 滑块实时试算器。

## 参考资料

- [SemiAnalysis InferenceX — Total Cost of Ownership & Token Economics](https://github.com/SemiAnalysisAI/InferenceX)
- [NVIDIA Technical Blog — LLM Inference Benchmarking: Fundamental Concepts](https://developer.nvidia.com/blog/llm-inference-benchmarking-fundamental-concepts/)
