# AGENTS.md

仓库导航与工作纪律。术语先读 [GLOSSARY.md](GLOSSARY.md)；上游与适配规则见 [upstream/README.md](upstream/README.md) 与 [upstream/manifest.json](upstream/manifest.json)；自检入口见 [Makefile](Makefile) 与 `scripts/validate_repo.py`。

## 工作纪律

1. 任何改动收尾前运行 `make verify`，8 项门禁、离线单测、适配漂移检查、`bash -n` 与 `git diff --check` 全绿才算完成。
2. 改动走特性分支 + PR，不直推 `main`；`.githooks/pre-push` 会拦截直推。
3. 新增或改名技能必须同步 `README.md`、`skills/local/forge/references/PLAYBOOKS.md`、`upstream/README.md` 三处目录，并保持全局技能名唯一。
4. 引用一律用相对路径；禁止写入本机绝对路径、用户名、个人邮箱或令牌。公开库的 commit 作者与提交者邮箱必须是 GitHub no-reply。
5. `AGENTS.md` 与 `skills/local/forge/SKILL.md` 保持 `<= 45` 行；上游迁入正文不设行数上限；不得恢复 `ai-principles` / `eng-principles` 顶层技能。
6. `skills/mattpocock`、`skills/pstack` 与 `skills/local/forge/references/principles` 由 `scripts/adapt_upstreams.py` 按 `upstream/manifest.json` 生成，不手工编辑；改动规则后重跑并提交锁文件。
7. 安装脚本默认只挂载 12 个精选顶层技能；`--enable` / `--disable` / `--all` 必须持久化、幂等，并清理 v1 过期软链、保护第三方技能。

## Rule-to-Enforcer Table

| # | 规则 | 确定性检查（`scripts/validate_repo.py` / `.github/workflows/ci.yml`） |
| :--- | :--- | :--- |
| 1 | YAML frontmatter 合法（支持多行 description）且 `name` 等于目录名 | `check_frontmatter` |
| 2 | 触发策略一致：`disable-model-invocation` 与 `openai.yaml` 的 `allow_implicit_invocation` 严格一致；11 个 mattpocock 高频技能与 `forge` 保持自动触发；`forge <= 45` 行 | `check_invocation` |
| 3 | 文档与技能间相对 Markdown 链接全部可达（迁移原则保留原链接语义） | `check_links` |
| 4 | 全量技能名在 `README.md`、`skills/local/forge/references/PLAYBOOKS.md`、`upstream/README.md` 三处齐名且全局唯一 | `check_catalog` |
| 5 | `skills/**` 无 Cursor 模型名、路径、工具锁与上游专属锁死字段 | `check_neutrality` |
| 6 | 全仓无本机路径、用户名、主机名、个人邮箱与令牌 | `check_privacy` |
| 7 | 中文自写文档无 AI 套话；上游英文仅查精确黑名单词（`unslop` 除外） | `check_slop` |
| 8 | `AGENTS.md <= 45` 行且含规则表；`sources.json` / `manifest.json` / `adapt.lock.json` Schema 合法 | `check_governance` |
| 9 | 公开库所有 commit 作者与提交者邮箱均为 GitHub no-reply | `check_commit_identity` |

CI 在 `ubuntu-latest` + Python 3.11 上执行同一 `make verify`；PR 事件额外校验英文 Conventional Commit 标题。
