# AGENTS.md

仓库导航与工作纪律。术语先读 [GLOSSARY.md](GLOSSARY.md)；上游声明见 [upstream/sources.json](upstream/sources.json) 与 [upstream/README.md](upstream/README.md)；自检入口见 [Makefile](Makefile) 与 `scripts/validate_repo.py`。

## 工作纪律

1. 任何改动收尾前运行 `make verify`，8 项门禁、离线单测、`bash -n` 与 `git diff --check` 全绿才算完成。
2. 改动走特性分支 + PR，不直推 `main`；`.githooks/pre-push` 会拦截直推。
3. 新增或改名技能必须同步 `README.md`、`skills/core/forge/SKILL.md`、`upstream/README.md` 三处目录。
4. 引用一律用相对路径；禁止写入本机绝对路径、用户名、个人邮箱或令牌。公开库的 commit 作者与提交者邮箱必须是 GitHub no-reply。
5. `AGENTS.md` 与 `skills/base/*/SKILL.md` 均保持 `<= 45` 行；超出时删减，不扩额。

## Rule-to-Enforcer Table

| # | 规则 | 确定性检查（`scripts/validate_repo.py` / `.github/workflows/ci.yml`） |
| :--- | :--- | :--- |
| 1 | YAML frontmatter 合法且 `name` 等于目录名 | `check_frontmatter` |
| 2 | base 模型可调用且 `<= 45` 行；core/heavy 用户调用且 `allow_implicit_invocation: false` | `check_invocation` |
| 3 | 文档与技能间相对 Markdown 链接全部可达 | `check_links` |
| 4 | 20 个技能在 `README.md`、`forge/SKILL.md`、`upstream/README.md` 三处齐名 | `check_catalog` |
| 5 | `skills/**` 不含上游专属锁死字段 | `check_neutrality` |
| 6 | 全仓无本机路径、用户名、个人邮箱与令牌 | `check_privacy` |
| 7 | 文档与技能无 AI 套话（`unslop.md` 负例除外） | `check_slop` |
| 8 | `AGENTS.md <= 45` 行且含规则表；`sources.json` Schema 合法 | `check_governance` |
| 9 | 公开库所有 commit 作者与提交者邮箱均为 GitHub no-reply | `check_commit_identity` |

CI 在 `ubuntu-latest` + Python 3.11 上执行同一 `make verify`；PR 事件额外校验英文 Conventional Commit 标题。
