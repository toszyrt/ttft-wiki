# Contributing to TTFT.WIKI

感谢参与建设 **TTFT.WIKI** —— 面向大模型推理优化工程师的开源图鉴式知识库！

本仓库严格执行 **知识数据（`data/`）与 Web 工程（`web/`）物理隔离**：绝大多数内容贡献只需编辑 `data/` 下的 Markdown 或 JSON/YAML 文件，无需改动任何前端或编译代码。

---

## 快速定位：我要贡献什么？

| 贡献类型 | 修改路径 | 参考模板 |
| :--- | :--- | :--- |
| 新增 / 补充概念词条与协同图谱 | `data/concepts/<domain>/<subcat>/<slug>.md` | [TEMPLATES.md](TEMPLATES.md#1-新增概念词条dataconceptsdomainsubcatslugmd) |
| 新增 GPU 机型规格 | `data/hardware/<id>.json` | 参考 `data/hardware/h200.json` |
| 新增开源权重模型（及 3D 架构塔） | `data/models/<provider>/<id>.json` | 参考 `data/models/deepseek/deepseek-v4-1-flash.json` |
| 提交可复现的最佳实践 Build | `data/plans/<yymmdd_handle_model_hw>/plan.md` | [TEMPLATES.md](TEMPLATES.md#2-新增最佳实践dataplansyymmdd_owner_model_hwplanmd) |
| 撰写深度源码研究 / 评测复盘 | `data/docs/{kernel,engine,router,runtime,benchmark}/<slug>.md` | [TEMPLATES.md](TEMPLATES.md#3-新增研究文档或评测复盘datadocskernelenginerouterruntimebenchmarkslugmd) |
| 为词条绘制专属矢量图标 | `data/assets/icons/concepts/<slug>.svg` | 推荐 `32×32` 简洁矢量 SVG，自动按 `<slug>` 匹配 |

---

## 词条写作规范（如何写出“好逛”的图鉴词条）

1. **首段纯文本单句摘要**：放在 `# 标题` 后的第一段，不要夹杂原始 `$...$` LaTeX，以便搜索结果、悬停卡片和总表预览干净利落。
2. **善用语义关系边（`requires` / `synergies` / `alternatives`）**：
   - `requires`：前置依赖（方向边；目标词条页会自动反向生成「赋能支撑」卡片）。
   - `synergies`：协同组合（对称边；单边声明即可双向展示）。
   - `alternatives`：路线对照（对称边；说明不同方案间的工程权衡）。
3. **补充实战调优与避坑笔记**：使用 VitePress 的 `::: tip` / `::: warning` 框记录真实线上踩坑、参数拐点或速算公式。
4. **证据可追溯**：硬件规格、模型结构、基准测试与官方价目必须提供公开可访问的 `https://` 参考来源，并区分“源码推导”与“实测结果”。

---

## 安全红线（CI 强制拦截）

提交部署包（`data/plans/*/bundle/`）或评测数据时**严禁包含**：
- 任何真实 API Key、Token、私钥、Kubeconfig、密码或内网/私有 IP；
- 线上用户真实请求/响应原文（`messages` / `request_json` / `response_content`）；
- 未脱敏的内网 Git / 私有镜像仓库地址。

`web/compiler/bundles.py` 与 `cli.py oss-audit` 会在 CI 中自动阻断违规内容。

---

## 本地提交前自检

```bash
# 1. 运行 Python 知识图谱与安全边界单测
cd web && python3 -B -m unittest discover -s tests -t . -v

# 2. 运行前端 ROI 经济性单测
cd web/site && npm test

# 3. 校验图谱引用完整性（0 报错、0 告警）
python3 -B web/compiler/cli.py check

# 4. 校验生产构建并本地预览
cd web/site && npm run build && npx vitepress preview . --host 127.0.0.1 --port 4173
```

---

## 开源许可说明

- `web/` 下所有源码按 **MIT License** 开源；
- `data/` 下所有词条内容与原创图标按 **CC BY-SA 4.0** 共享；
- 提交 PR 即表示你同意按上述双许可协议公开你的贡献。
