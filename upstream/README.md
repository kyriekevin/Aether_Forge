# Upstream Mirror & Adaptation

`upstream/` 记录外部上游来源与确定性适配规则。`sources.json` 只登记公开 HTTPS 仓库；`manifest.json` 声明迁入、跳过、改名与原则路由；`adapt.lock.json` 记录生成文件的 SHA-256 与权限位；生成物全部提交进 `skills/`，CI 无需上游缓存即可离线校验。

## 文件

| 文件 | 作用 |
| :--- | :--- |
| [sources.json](sources.json) | 上游来源 Schema：`id`、`repo`（HTTPS）、`branch`、`sparse_path`、`description` |
| [manifest.json](manifest.json) | 适配清单：来源、保留/跳过、改名、`drop_paths`、`file_renames`、principle 路由与自动触发断言 |
| [adapt.lock.json](adapt.lock.json) | 生成文件锁：相对路径、模式与内容哈希 |

## 同步与适配

```bash
./scripts/sync-upstream.sh --list      # 离线列出已登记上游
./scripts/sync-upstream.sh --check     # 离线校验 Schema
./scripts/sync-upstream.sh mattpocock  # sparse_path='.' 使用 git sparse-checkout disable 检出完整树
./scripts/adapt_upstreams.py           # 幂等重跑，写入 skills/mattpocock、skills/pstack、原则参考与锁文件
./scripts/adapt_upstreams.py --check   # 有缓存时重生成比对；无缓存时按锁文件离线校验
```

`sparse_path` 为 `.` 的上游会关闭 sparse-checkout 拿到完整树；其他路径仍用 `sparse-checkout set`。适配脚本只依赖 Python 标准库，读取 `upstream/.cache/<id>/`（已 gitignore）与 `manifest.json`，不联网。

## 适配规则

### mattpocock（lossless）

- 无损迁入 `skills/engineering/` 与 `skills/productivity/` 全部正式技能与配套文件（`tests.md`、`mocking.md`、`DEEPENING.md`、`DESIGN-IT-TWICE.md`、`ADR-FORMAT.md`、`GLOSSARY-FORMAT.md`、`HTML-REPORT.md`、`CREDITS.md`、`LOGIC.md`、`UI.md`、`AGENT-BRIEF.md`、`OUT-OF-SCOPE.md`、`SKILL-MECHANICS.md`、`scripts/hitl-loop.template.sh`、`template.sh`、`agents/openai.yaml` 等），保留英文原文。
- 跳过 `ask-matt`（并入 `/forge`）与 `setup-matt-pocock-skills`（强绑定外部 tracker 初始化）。
- 冲突改名：`teach` -> `teach-me`，同步修改 `SKILL.md` name 与 `agents/openai.yaml`。
- 保持原版触发策略：`tdd`、`diagnosing-bugs`、`code-review`、`domain-modeling`、`codebase-design`、`grilling`、`pr`、`prototype`、`research`、`wizard`、`writing-for-agents` 11 个技能保持模型可自动触发；原版 `disable-model-invocation: true` 的技能保持用户调用，并自动规范化 `openai.yaml` 策略与之一致。
- 对正文提到 Skill tool 的技能，在末尾追加跨端兜底：若客户端无 `Skill` 工具，直接读取同级 `../<name>/SKILL.md` 执行。

### pstack（neutralize）

- 保留完整英文正文、全部 `references/`（含 `create-verification-skill/references/feature-map-example/*`）、`poteto-mode` 的 22 套 `playbooks/`、`worker.md` 与真实被引用的 `scripts/worktree-audit.sh`、`show-me-your-work/scripts/log.sh`。
- 跳过非通用/Cursor 专属与重型语料：`automate-me`、`make-bot-ui`、`setup-pstack`、`ketchup-video`、`poteto-help`（并入 `/forge`）、`create-formal-verification-skill`、`maintain-formal-verification-skill`、`statechart`；同时移除仅用于 Cursor/TS 监控 PR 的 `scripts/watch-pr/`、`scripts/bootstrap.ts`、`scripts/package.json`、`scripts/bun.lock`，并把相关 Playbook 改为使用通用 `gh` 命令。
- 24 条 `principle-*` 不平铺为顶层技能，而是原文无损迁移到 `skills/local/forge/references/principles/`，并生成一行一原则的 `INDEX.md` 索引。
- 冲突改名：`tdd` -> `tdd-bugfix`，同步修改 frontmatter name、内部引用与 `openai.yaml`。
- 确定性去 Cursor 耦合：替换 `pstack-models.mdc`、`api2.cursor.sh`、`Bugbot`、`cursor-team-kit`、`claude-opus-5-5*`、`claude-fable-5-2*`、`fable-5-2`、`gemini-4-neon*`、`poteto-agent`、`~/.cursor/skills/`、`.cursor/skills/`、`.cursor/rules/` 等为跨客户端中立表述（当前会话或已配置的子 Agent/强模型角色、项目本地技能目录以当前 harness 为准、不支持项说明并跳过）；`bugbot-triage.md` 改名为 `review-bot-triage.md`。
- 保留原版触发策略（保留技能均为用户显式调用），并自动生成与 `SKILL.md` 严格一致的 `agents/openai.yaml`。

## Provenance Table

### 本地常驻入口（local）

| 技能 | 上游来源 | 适配说明 |
| :--- | :--- | :--- |
| [forge](../skills/local/forge/SKILL.md) | ask-matt + poteto-help + pstack principles | 唯一本地自动触发薄路由 `<= 45` 行；24 条原则原文与 `INDEX.md` 在 `references/principles/`，8 大场景地图与 54 技能速查在 `references/PLAYBOOKS.md` |

### mattpocock（lossless）

| 技能 | 上游来源 | 适配说明 |
| :--- | :--- | :--- |
| [code-review](../skills/mattpocock/code-review/SKILL.md) | engineering/code-review | 原文与配套文件，自动触发 |
| [codebase-design](../skills/mattpocock/codebase-design/SKILL.md) | engineering/codebase-design | 原文 + `DEEPENING.md` / `DESIGN-IT-TWICE.md`，自动触发 |
| [diagnosing-bugs](../skills/mattpocock/diagnosing-bugs/SKILL.md) | engineering/diagnosing-bugs | 原文 + `scripts/hitl-loop.template.sh`，自动触发 |
| [domain-modeling](../skills/mattpocock/domain-modeling/SKILL.md) | engineering/domain-modeling | 原文 + `ADR-FORMAT.md` / `GLOSSARY-FORMAT.md`，自动触发 |
| [grill-me](../skills/mattpocock/grill-me/SKILL.md) | productivity/grill-me | 原文 + Skill tool 跨端兜底，用户调用 |
| [grill-with-docs](../skills/mattpocock/grill-with-docs/SKILL.md) | engineering/grill-with-docs | 原文 + Skill tool 跨端兜底，用户调用 |
| [grilling](../skills/mattpocock/grilling/SKILL.md) | productivity/grilling | 原文，自动触发 |
| [handoff](../skills/mattpocock/handoff/SKILL.md) | productivity/handoff | 原文 + Skill tool 跨端兜底，用户调用 |
| [implement](../skills/mattpocock/implement/SKILL.md) | engineering/implement | 原文 + Skill tool 跨端兜底，用户调用 |
| [implement-spec](../skills/mattpocock/implement-spec/SKILL.md) | engineering/implement-spec | 原文 + Skill tool 跨端兜底，用户调用 |
| [improve-codebase-architecture](../skills/mattpocock/improve-codebase-architecture/SKILL.md) | engineering/improve-codebase-architecture | 原文 + `HTML-REPORT.md` + Skill tool 跨端兜底，用户调用 |
| [pr](../skills/mattpocock/pr/SKILL.md) | engineering/pr | 原文 + `CREDITS.md`，自动触发 |
| [prototype](../skills/mattpocock/prototype/SKILL.md) | engineering/prototype | 原文 + `LOGIC.md` / `UI.md`，自动触发 |
| [research](../skills/mattpocock/research/SKILL.md) | engineering/research | 原文，自动触发 |
| [retro](../skills/mattpocock/retro/SKILL.md) | engineering/retro | 原文 + Skill tool 跨端兜底，用户调用 |
| [tdd](../skills/mattpocock/tdd/SKILL.md) | engineering/tdd | 原文 + `tests.md` / `mocking.md` + Skill tool 跨端兜底，自动触发 |
| [teach-me](../skills/mattpocock/teach-me/SKILL.md) | productivity/teach | 改名 `teach-me` + 3 个格式文件，用户调用 |
| [to-questionnaire](../skills/mattpocock/to-questionnaire/SKILL.md) | productivity/to-questionnaire | 原文，用户调用 |
| [to-spec](../skills/mattpocock/to-spec/SKILL.md) | engineering/to-spec | 原文，用户调用 |
| [to-tickets](../skills/mattpocock/to-tickets/SKILL.md) | engineering/to-tickets | 原文，用户调用 |
| [triage](../skills/mattpocock/triage/SKILL.md) | engineering/triage | 原文 + `AGENT-BRIEF.md` / `OUT-OF-SCOPE.md` + Skill tool 跨端兜底，用户调用 |
| [wait-what](../skills/mattpocock/wait-what/SKILL.md) | productivity/wait-what | 原文，用户调用 |
| [wayfinder](../skills/mattpocock/wayfinder/SKILL.md) | engineering/wayfinder | 原文 + Skill tool 跨端兜底，用户调用 |
| [wizard](../skills/mattpocock/wizard/SKILL.md) | engineering/wizard | 原文 + `template.sh`，自动触发 |
| [writing-for-agents](../skills/mattpocock/writing-for-agents/SKILL.md) | productivity/writing-for-agents | 原文 + `SKILL-MECHANICS.md`，自动触发 |

### pstack（neutralize）

| 技能 | 上游来源 | 适配说明 |
| :--- | :--- | :--- |
| [architect](../skills/pstack/architect/SKILL.md) | pstack/architect | 去耦合正文 + 生成 `openai.yaml` |
| [arena](../skills/pstack/arena/SKILL.md) | pstack/arena | 模型角色中立化 + 生成 `openai.yaml` |
| [benchmark-checklist](../skills/pstack/benchmark-checklist/SKILL.md) | pstack/benchmark-checklist | 原文 + 生成 `openai.yaml` |
| [blast-radius](../skills/pstack/blast-radius/SKILL.md) | pstack/blast-radius | 原文 + 生成 `openai.yaml` |
| [bro](../skills/pstack/bro/SKILL.md) | pstack/bro | 原文 + 生成 `openai.yaml` |
| [correct](../skills/pstack/correct/SKILL.md) | pstack/correct | 原文 + 生成 `openai.yaml` |
| [create-verification-skill](../skills/pstack/create-verification-skill/SKILL.md) | pstack/create-verification-skill | 项目技能目录中立化 + `references/feature-map-example/*` + `openai.yaml` |
| [figure-it-out](../skills/pstack/figure-it-out/SKILL.md) | pstack/figure-it-out | 原文 + 生成 `openai.yaml` |
| [how](../skills/pstack/how/SKILL.md) | pstack/how | 原文 + 生成 `openai.yaml` |
| [in-your-own-words](../skills/pstack/in-your-own-words/SKILL.md) | pstack/in-your-own-words | 原文 + 生成 `openai.yaml` |
| [interrogate](../skills/pstack/interrogate/SKILL.md) | pstack/interrogate | 原文 + 生成 `openai.yaml` |
| [ketchup](../skills/pstack/ketchup/SKILL.md) | pstack/ketchup | 原文 + 生成 `openai.yaml` |
| [maintain-verification-skill](../skills/pstack/maintain-verification-skill/SKILL.md) | pstack/maintain-verification-skill | 项目技能目录中立化 + `openai.yaml` |
| [no-comments](../skills/pstack/no-comments/SKILL.md) | pstack/no-comments | 评审子 Agent 中立化 + `openai.yaml` |
| [no-prose](../skills/pstack/no-prose/SKILL.md) | pstack/no-prose | 规则/技能目录中立化 + `openai.yaml` |
| [poteto-mode](../skills/pstack/poteto-mode/SKILL.md) | pstack/poteto-mode | 22 套 `playbooks/`、`worker.md`、`references/review-bot-triage.md`、`scripts/worktree-audit.sh`，模型/子 Agent/工具中立化；含 pre-PR playbook |
| [recall](../skills/pstack/recall/SKILL.md) | pstack/recall | 转录目录中立化 + `openai.yaml` |
| [reflect](../skills/pstack/reflect/SKILL.md) | pstack/reflect | 技能目录中立化 + `openai.yaml` |
| [reframe](../skills/pstack/reframe/SKILL.md) | pstack/reframe | 原文 + 生成 `openai.yaml` |
| [sharpen](../skills/pstack/sharpen/SKILL.md) | pstack/sharpen | 原文 + 生成 `openai.yaml` |
| [show-me-your-work](../skills/pstack/show-me-your-work/SKILL.md) | pstack/show-me-your-work | 转录目录中立化 + `references/decision-log-template.tsv` + `scripts/log.sh` + `openai.yaml` |
| [swarm](../skills/pstack/swarm/SKILL.md) | pstack/swarm | 模型角色中立化 + `openai.yaml` |
| [tdd-bugfix](../skills/pstack/tdd-bugfix/SKILL.md) | pstack/tdd | 改名 `tdd-bugfix` + 生成 `openai.yaml` |
| [teach](../skills/pstack/teach/SKILL.md) | pstack/teach | 原文 + 生成 `openai.yaml` |
| [technical-writing](../skills/pstack/technical-writing/SKILL.md) | pstack/technical-writing | 原文 + 生成 `openai.yaml` |
| [typescript-best-practices](../skills/pstack/typescript-best-practices/SKILL.md) | pstack/typescript-best-practices | 原文 + `references/patterns.md` + `openai.yaml` |
| [unslop](../skills/pstack/unslop/SKILL.md) | pstack/unslop | 原文 + 生成 `openai.yaml` |
| [why](../skills/pstack/why/SKILL.md) | pstack/why | 原文 + 生成 `openai.yaml` |

### 导入为原则参考（非顶层技能）

24 条 `principle-*` 原文逐字导出到 `skills/local/forge/references/principles/`（`principle-attack-the-premise`、`principle-boundary-discipline`、`principle-build-the-lever`、`principle-encode-lessons-in-structure`、`principle-exhaust-the-design-space`、`principle-experience-first`、`principle-explain-the-number`、`principle-fix-root-causes`、`principle-foundational-thinking`、`principle-guard-the-context-window`、`principle-laziness-protocol`、`principle-make-operations-idempotent`、`principle-migrate-callers-then-delete-legacy-apis`、`principle-minimize-reader-load`、`principle-model-the-domain`、`principle-never-block-on-the-human`、`principle-outcome-oriented-execution`、`principle-prove-it-works`、`principle-redesign-from-first-principles`、`principle-separate-before-serializing-shared-state`、`principle-sequence-verifiable-units`、`principle-subtract-before-you-add`、`principle-test-behavior-not-implementation`、`principle-type-system-discipline`），并生成 `INDEX.md` 一行一原则索引。
