# AGENTS.md

仓库导航与工作纪律。术语先读 [GLOSSARY.md](GLOSSARY.md)；上游声明见 [upstream/sources.json](upstream/sources.json)、[upstream/manifest.json](upstream/manifest.json) 与 [upstream/README.md](upstream/README.md)；自检入口见 [Makefile](Makefile) 与 `scripts/validate_repo.py`。

## 工作纪律

1. 任何改动收尾前运行 `make verify`，8 项门禁、`adapt --check`、离线单测、`bash -n` 与 `git diff --check` 全绿才算完成。
2. 改动走特性分支 + PR，不直推 `main`；`.githooks/pre-push` 会拦截直推。
3. `skills/mattpocock/**` 与 `skills/pstack/**` 由 `scripts/adapt_upstreams.py` 生成，不手改；只改 `upstream/manifest.json`、`upstream/overlays/*.md` 或适配脚本后重跑 `make adapt-upstream`。
4. 新增或改名技能必须同步 `README.md`、`upstream/README.md` 与 `upstream/manifest.json`；仓库不设 `skills/local/`。
5. 引用一律用相对路径；禁止写入本机绝对路径、用户名、个人邮箱或令牌。公开库的 commit 作者与提交者邮箱必须是 GitHub no-reply。
6. `AGENTS.md` 保持 `<= 45` 行；超出时删减，不扩额。

## Rule-to-Enforcer Table

| # | 规则 | 确定性检查（`scripts/validate_repo.py` / `.github/workflows/ci.yml`） |
| :--- | :--- | :--- |
| 1 | YAML frontmatter 合法（支持多行描述）且 `name` 等于目录名 | `check_frontmatter` |
| 2 | 触发方式与上游一致：11 个 Matt 自动技能保持模型可调用，全部 pstack 技能用户调用；`agents/openai.yaml` 与 `disable-model-invocation` 严格一致 | `check_invocation` |
| 3 | 文档与技能相对链接可达；所有 `../` 引用按真实路径可达且带 realpath 兼容脚注；无 `skills/local|base|core|heavy` | `check_links` |
| 4 | 全部生成技能在 `README.md` 与 `upstream/README.md` 中齐名，全局技能名唯一 | `check_catalog` |
| 5 | `skills/**` 与 `upstream/overlays/**` 无 Cursor 模型名、路径、工具锁或耦合词 | `check_neutrality` |
| 6 | 全仓无本机路径、用户名、主机名、个人邮箱与令牌 | `check_privacy` |
| 7 | 中文自写文档无 AI 套话；英文只查精确黑名单词，不误伤上游原文 | `check_slop` |
| 8 | `AGENTS.md <= 45` 行且含规则表；`sources.json`、`manifest.json`、overlay 与锁文件 Schema 合法 | `check_governance` |
| 9 | 公开库所有 commit 作者与提交者邮箱均为 GitHub no-reply | `check_commit_identity` |

CI 在 `ubuntu-latest` + Python 3.11 上离线执行同一 `make verify`；PR 事件额外校验英文 Conventional Commit 标题。
