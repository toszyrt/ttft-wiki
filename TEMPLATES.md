# TEMPLATES.md — 新增词条模板

## 1. 新增概念词条（`data/concepts/<domain>/<subcat>/<slug>.md`）

物理目录必须与 `category` 一致（例如 `data/concepts/hardware-interconnect/compute-arch/hopper.md`）：

```markdown
---
status: Verified
category: concept/serving-scheduling/batching-paging
categories: ["concept/cache-perf/eval-metrics"]
title_zh: "连续批处理"                # 可选：有通用中文译名时填写（专有名词如 CUDA / HBM 留空），便于后续 i18n
short_title: "Cont. Batching"        # 可选：英文主标题超过 15 字符时给知识图谱节点提供简洁展示名
aliases: ["Continuous Batching", "In-flight Batching", "连续批处理", "动态组批"]
# 可选图谱语义边（支持纯 slug 默认指向 concept:<slug>，或完整 EntryId 如 hardware:b300）
requires:
  - { id: "kv-cache", note: "前置硬件/机制说明" }
synergies:
  - { id: "chunked-prefill", note: "协同增益说明（单边声明即可双向展示）" }
alternatives:
  - { id: "pd", note: "同类路线对照（双向展示）" }
---

# Continuous Batching

首段为纯文本单句摘要（以权威论文/官方文档口径为准，勿包含原始 `$...$` LaTeX 或反引号，避免卡片预览出现源码）。

## 核心机制

正文中提及任意已收录词条或别名时，编译器会自动转为彩色内链。

## 参考资料

- [Authoritative Primary Paper / Official Docs / Wikipedia](https://example.org)
```

## 2. 新增最佳实践（`data/plans/<yymmdd_owner_model_hw>/plan.md`）

目录名与 `id` 保持一致，使用 `YYMMDD_<作者>_<模型>_<机型>[_<模式>]` 日期前置小写格式，实测指标直接内嵌在 `metrics` 字段中：

```markdown
---
{
  "id": "261228_handle_dsr1_h200x8_tp8",
  "owner": "your-github-handle",
  "model": "deepseek/deepseek-r1",
  "hardware": "h200",
  "nodes": 1,
  "gpus_per_node": 8,
  "route": "pd",
  "name": "单机 PD 分离",
  "layout": "1×P4 + 1×D4",
  "date": "2026-12-28",
  "source": "https://example.com/mr/1",
  "manifests": [],
  "metrics": {
    "dataset": "agentx",
    "protocol": "agentx-3600s",
    "harness": "agentx-harness-2612",
    "concurrency": 1200,
    "input_tps": 4540000,
    "cache_hit_rate": 95.2,
    "output_tps": 42920,
    "ttft_p95_ms": 4320,
    "tpot_p95_ms": 21.4,
    "latency_name": "TPOT P95",
    "latency_ms": 21.4,
    "window": "官方 3600s 全程",
    "demo": false,
    "acceptance": "2026-12-28 正式实测",
    "source": "https://github.com/SemiAnalysisAI/agentx-harness/blob/master/docs/metrics-reference.md"
  },
  "config": {
    "engine": "SGLang"
  }
}
---

# 方案标题

一句话总结方案定位与核心收益。

## 部署说明

详细参数、调优结论与复现步骤。
```

## 3. 新增研究文档或评测复盘（`data/docs/{kernel,engine,router,runtime,benchmark}/<slug>.md`）

支持在分类下按年份或主题建任意子目录（如 `data/docs/engine/2026/<slug>.md`）：

```markdown
---
status: Verified          # 可选 Archived（归档后默认从 /wiki/ 主列表隐藏，但仍可访问）
author: your-github-handle             # 作者 handle；多人合著可写 authors: [alice, bob]
pinned: false             # 置顶的核心常青综述会优先显示在首页与列表顶部
# superseded_by: doc:research/engine/new-doc  # 归档时可指向替代的新文档
---

# 文档标题

一句话摘要。

## 正文

支持 Mermaid 图表、LaTeX 公式与 `::: info` 提示框。
```
