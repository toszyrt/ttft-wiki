# AGENTS.md — 仓库协作与数据维护指南

本仓库是开源大模型推理优化知识库 **TTFT.WIKI**，采用**原始知识数据与 Web 工程完全隔离**的《一切皆词条》架构：

- `data/`：纯知识数据与文档（日常修改、新增词条/模型/方案/专题指南全部在这里）。
- `web/`：纯 Web 编译与前端构建工具链（`compiler/`、`site/`、`tests/`），平时维护内容无需改动 `web/`。

## 关键目录与规范

| 内容类型 | 存放路径 | 规范要点 |
| :--- | :--- | :--- |
| 多级分类树 | `data/taxonomy.yaml` | 支持任意深度子类与交叉分类（DAG），所有 `category` 必须在此注册 |
| 全局计费口径 | `data/scenario.json` | 默认汇率、折扣、峰谷权重与统计基准日 |
| 开源模型 & 厂商 | `data/models/<provider>/` | 仅收录开源权重模型；可附 `architecture_viz` 驱动 3D 交互架构塔 |
| GPU 物理机型 | `data/hardware/<id>.json` | NVIDIA 主力数据中心与消费级计算卡规格（附官方公开来源） |
| 最佳实践方案 | `data/plans/<yymmdd_handle_...>/plan.md` | 日期前置小写唯一 ID，实测指标直接内嵌在 frontmatter，可选 `bundle/` 打包清单 |
| 评测标准三元组 | `data/standards/{datasets,protocols,harnesses}/` | 公开数据集 + 测试协议 + 压测工具版本 |
| 核心概念词条 | `data/concepts/<domain>/<subcat>/<slug>.md` | 物理子目录与 `category:` 保持一致，英文主标题 + 可选 `title_zh`，附权威外部参考链接 |
| 专题指南 | `data/docs/{kernel,engine,router,runtime,benchmark}/` | 社区深度源码研究与公开评测复盘 |
| 图标资产 | `data/assets/icons/` | 词条与硬件统一矢量 SVG / PNG 资产 |

## 校验与构建命令

```bash
cd web && python3 -B -m unittest discover -s tests -t . -v
cd web/site && npm test
python3 -B web/compiler/cli.py check
python3 -B web/compiler/cli.py oss-audit --strict
cd web/site && npm run build
```

> 严禁在仓库或 `data/plans/*/bundle/` 中写入真实密钥、Token、私有 IP、内网域名或线上用户请求原文；`bundles.py` 与 `oss-audit` 会在 CI 中自动阻断。
