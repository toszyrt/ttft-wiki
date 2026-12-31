# TTFT.WIKI — Open-Source LLM Inference Optimization Wiki

> **TTFT.WIKI** (`Time To First Token`) 是一个采用 **图鉴百科（Game-Wiki Style）× 晶圆光刻毛玻璃（LithoGlass）** 视觉语言的开源大模型推理优化知识库。

遵循两条核心工程原则：

1. **数据与 Web 工程彻底隔离（Strict Data / Web Separation）**：所有知识词条、硬件规格、开源模型档案与实测方案均以纯 Markdown / JSON / YAML 存放在 `data/`；编译工具链与 VitePress 前端独立位于 `web/`。参与内容共建无需触碰任何前端代码。
2. **《一切皆词条》（Everything is an Entry）**：GPU 硬件、开源权重模型、92+ 双语推理概念、评测标准三元组与可复现部署方案统一编译为类型化知识图谱，自动生成词条内链、悬停卡片、双向协同关系、3D 架构塔与全站图谱探索视图。

## 核心特性

- **正文词条自动内链与悬停图鉴卡**：正文中提及任意概念、GPU 或模型别名时自动转为带图标的高亮内链与悬停卡片（[web/compiler/markdown.py](web/compiler/markdown.py) 自动跳过代码块、标题、Mermaid、LaTeX 公式与单位误命中）。
- **语义协同图谱（Requires / Synergies / Alternatives）**：在 frontmatter 中单边声明依赖、协同或路线对照，自动生成双向关系卡片与 `/graph/` 交互式 Canvas 知识图谱。
- **交互式 3D 模型架构塔**：零第三方依赖的 HTML5 Canvas 3D 分层结构透视（`ModelVisualizer.vue`），直观展示 MoE、MLA、DSA 与混合注意力模型结构。
- **硬件与模型图鉴总表（Codex Table）**：支持 NVIDIA Ampere / Ada / Hopper / Blackwell 机型与开源权重模型的多维排序、筛选、比例读条与 `CNY ¥ / USD $` 汇率切换。
- **开源实测基准与安全审计**：收录公开可复现部署方案与帕累托前沿对比，并内置静态安全审计器（`bundles.py` & `oss-audit`）拦截凭据、私网地址与未实测数据。
- **按需加载全文检索**：构建期生成轻量 `/search-index.json`，聚焦搜索框时按需加载，保持首屏零臃肿。

## 目录结构

```text
ttft-wiki/
├── data/                           # 纯原始知识数据与文档（日常贡献区）
│   ├── taxonomy.yaml               # 多级 DAG 分类树与导航配置
│   ├── home.yaml                   # 首页门户配置与 GitHub 编辑链接
│   ├── scenario.json               # 全局汇率与经济性测算默认口径
│   ├── hardware/                   # NVIDIA GPU 主力机型规格
│   ├── models/<provider>/          # 开源权重模型与 3D 架构可视化规格
│   ├── concepts/<domain>/<subcat>/ # 四大领域、多级分类的推理百科词条
│   ├── plans/                      # 社区可复现最佳实践与公开基准方案
│   ├── standards/                  # 评测标准三元组：datasets / protocols / harnesses
│   ├── docs/                       # 社区专题源码研究与评测复盘（欢迎 PR 投稿）
│   └── assets/                     # 裸片图标、词条矢量图标与光刻底纹
├── web/                            # 独立隔离的知识图谱编译器、VitePress 站点与单测
│   ├── compiler/                   # Build-time Knowledge Graph Compiler (Python)
│   ├── site/                       # VitePress LithoGlass 主题与交互组件
│   └── tests/                      # Python 图谱/安全单测 + Node 经济性/容量规划单测
├── CONTRIBUTING.md / TEMPLATES.md / DESIGN.md / ATTRIBUTIONS.md / LICENSE
└── .github/                        # GitHub Pages 自动构建部署 + Issue 模板
```

## 本地开发与校验

```bash
# 1. 安装 Python 与 Node 依赖
pip install -r web/requirements.txt
cd web/site && npm ci && cd ../..

# 2. 运行编译器、安全审计、经济性与显存规划单测
cd web && python3 -B -m unittest discover -s tests -t . -v && cd ..
cd web/site && npm test && cd ../..

# 3. 校验知识图谱引用完整性与开源隐私红线
python3 -B web/compiler/cli.py check
python3 -B web/compiler/cli.py oss-audit --strict

# 4. 本地生产构建与预览（http://127.0.0.1:4173）
cd web/site && npm run build && npx vitepress preview . --host 127.0.0.1 --port 4173
```

## 部署与自定义域名（`ttft.wiki`）

- 仓库内置 [.github/workflows/pages.yml](.github/workflows/pages.yml)，推送至 `main` 分支后自动执行全量单测、图谱校验、隐私审计与 GitHub Pages 部署。
- **开箱即用子路径部署**：未配置 `data/CNAME` 时，CI 自动注入 `VITEPRESS_BASE="/ttft-wiki/"`，整站链接、图标、底纹与全文搜索均可直接通过 GitHub Pages 子路径正常访问。
- **绑定自定义域名 `ttft.wiki` 时**：在 GitHub `Settings -> Pages -> Custom domain` 填入 `ttft.wiki`，并新增 `data/CNAME`（内容为 `ttft.wiki`），Workflow 会自动切换为根路径 `base: '/'` 并将 `CNAME` 写入构建产物。
- 已在 [data/home.yaml](data/home.yaml) 启用 `repoUrl`，全站词条页可直接点击「编辑源码 ↗」发起 PR。

## 参与贡献与许可协议

欢迎通过 Pull Request 贡献概念词条、协同关系边、GPU/模型档案、可复现部署方案或专题源码研究！详见 [CONTRIBUTING.md](CONTRIBUTING.md) 与 [TEMPLATES.md](TEMPLATES.md)。

- **代码（`web/`）**：MIT License
- **知识内容（`data/`）**：CC BY-SA 4.0（详见 [LICENSE](LICENSE)）
