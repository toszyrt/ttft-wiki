# Community Best-Practice Builds (`data/plans/`)

欢迎通过 Pull Request 提交可复现的开源大模型推理最佳实践方案！

- 目录名与 `id` 格式：`YYMMDD_<handle>_<model>_<gpu>[_<mode>]`（全小写，如 `261201_oss_dsr1_h200x8_sglang`）。
- 必须使用公开上游容器镜像、公开评测基准三元组与真实实测指标（`"demo": false`）。
- 严禁包含私有域名、RFC1918 私网 IP、真实密钥/Token 或线上用户请求原文（CI 中的 `web/compiler/bundles.py` 与 `cli.py oss-audit --strict` 会自动拦截）。
