# 专题指南与深度研究投稿约定（`data/docs/`）

`data/docs/` 按推理技术栈自底向上分为 5 个一级子目录，**目录结构即 Wiki 分类**（无需在 frontmatter 中重复声明分类）：

| 目录 | 分类 | 覆盖范围 |
| :--- | :--- | :--- |
| `kernel/` | **Kernel** | GPU 算子实现、微架构分析、Profiling 与微基准 |
| `engine/` | **Engine** | 推理引擎调度、批处理、KV Cache、投机解码与并行拓扑 |
| `router/` | **Router** | 请求分发、负载感知、Prefix / KV-Aware 与 PD 分离路由 |
| `runtime/` | **Runtime** | 推理运行时、容器/显存快照、冷启动与可观测性 |
| `benchmark/` | **评测复盘** | 公开基准横评、多机 PD 扩展性复盘与性能调优记录 |

## 投稿规范

1. 将 Markdown 文档放入对应子目录，文件名使用小写字母与连字符（如 `data/docs/kernel/nsys-ncu-workflow.md`），支持按年份或主题进一步建子目录。
2. 文档头部包含 `status: Verified` frontmatter、一个 `# 标题`、一段纯文本单句摘要，随后为正文（支持 Mermaid 图表、LaTeX 公式、`::: tip` / `::: warning` 提示框，正文中提及的站内词条将自动生成内链）。
3. 所有外部依据、源码引用与镜像标签均须使用公开可访问链接，严禁包含私网地址、私有凭据或未脱敏数据。
4. 可参考同目录下的 `guide.md.example` 模板。
