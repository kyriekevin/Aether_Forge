# Aether Forge

跨编码客户端共享的技能仓库：上游无损同步 mattpocock/skills 与 pstack，经确定性适配脚本去客户端耦合后，以「`/forge` 常驻薄路由 + 24 条原则原文索引 + 8 大场景 Playbook 自动指引 + 精选默认挂载（12 个顶层技能，按需 `--enable` / `--disable` / `--all`）」交付。仓库自带 8 项硬门禁、离线单测与幂等安装脚本。

## 八大场景 Playbook 全览图

| # | 场景 | 主 Playbook（`skills/pstack/poteto-mode/`） | 主力技能 | 产出与判据 |
| :--- | :--- | :--- | :--- | :--- |
| 1 | 模糊想法打磨成规格与票 | [investigation.md](skills/pstack/poteto-mode/playbooks/investigation.md) · [prototype.md](skills/pstack/poteto-mode/playbooks/prototype.md) · [multi-phase-plan.md](skills/pstack/poteto-mode/playbooks/multi-phase-plan.md) | `grill-with-docs`、`grill-me`、`grilling`、`domain-modeling`、`reframe`、`sharpen`、`in-your-own-words`、`to-spec`、`to-tickets`、`wayfinder`、`to-questionnaire`、`research`、`handoff` | 规格、术语表/ADR 与带阻塞边的垂直票 |
| 2 | 标准功能开发 | [feature.md](skills/pstack/poteto-mode/playbooks/feature.md) · [autonomous-run.md](skills/pstack/poteto-mode/playbooks/autonomous-run.md) | `implement`、`implement-spec`、`tdd`、`tdd-bugfix`、`wizard`、`pr`、`writing-for-agents` | 可验证的垂直切片、绿测与可评审 PR |
| 3 | 疑难 Bug 排障 | [bug-fix.md](skills/pstack/poteto-mode/playbooks/bug-fix.md) · [trace-forensics.md](skills/pstack/poteto-mode/playbooks/trace-forensics.md) · [runtime-forensics.md](skills/pstack/poteto-mode/playbooks/runtime-forensics.md) | `diagnosing-bugs`、`why`、`how`、`blast-radius`、`interrogate` | 可复现失败证据、根因与回归测试 |
| 4 | 端到端验证生成与维护 | [visual-parity.md](skills/pstack/poteto-mode/playbooks/visual-parity.md) | `create-verification-skill`、`maintain-verification-skill`、`teach`、`benchmark-checklist`、`blast-radius` | 项目本地 `verify-<app>` 技能、功能地图与可留存证据 |
| 5 | 重构与架构体检 | [refactoring.md](skills/pstack/poteto-mode/playbooks/refactoring.md) · [worktree-cleanup.md](skills/pstack/poteto-mode/playbooks/worktree-cleanup.md) | `improve-codebase-architecture`、`codebase-design`、`architect`、`domain-modeling`、`correct`、`no-prose`、`unslop`、`technical-writing` | 行为保持的小步重构与删除测试架构报告 |
| 6 | 性能/实验/评测调优 | [perf-issue.md](skills/pstack/poteto-mode/playbooks/perf-issue.md) · [hillclimb.md](skills/pstack/poteto-mode/playbooks/hillclimb.md) · [eval.md](skills/pstack/poteto-mode/playbooks/eval.md) | `benchmark-checklist`、`arena`、`swarm`、`interrogate`、`show-me-your-work`、`figure-it-out` | 可复核的基线/后测数字、盲评与可重复实验 |
| 7 | 代码审查与对抗挑战 | [opening-a-pr.md](skills/pstack/poteto-mode/playbooks/opening-a-pr.md) · [shipping.md](skills/pstack/poteto-mode/playbooks/shipping.md) · [babysit.md](skills/pstack/poteto-mode/playbooks/babysit.md) | `code-review`、`pr`、`no-comments`、`interrogate`、`arena`、`swarm`、`blast-radius`、`correct`、`unslop`、`technical-writing` | 双轴审查结论、可快速评审的 PR 与独立验证裁决 |
| 8 | 控场救偏与复盘沉淀 | [pause-safely.md](skills/pstack/poteto-mode/playbooks/pause-safely.md) · [session-pickup.md](skills/pstack/poteto-mode/playbooks/session-pickup.md) · [autopilot-full.md](skills/pstack/poteto-mode/playbooks/autopilot-full.md) · [autopilot-stack.md](skills/pstack/poteto-mode/playbooks/autopilot-stack.md) · [authoring-a-skill.md](skills/pstack/poteto-mode/playbooks/authoring-a-skill.md) | `poteto-mode`、`bro`、`wait-what`、`ketchup`、`recall`、`reflect`、`retro`、`show-me-your-work`、`teach-me` | 止损交接、上下文恢复、决策日志与技能/门禁沉淀 |

`/forge` 常驻路由内置同一张地图与硬门禁：非琐碎任务先查 [principles/INDEX.md](skills/local/forge/references/principles/INDEX.md)；手上有 `verify-<app>` 且改动核心逻辑时必须先跑并贴原始输出，自己写的局部单测不能单独作为证据；同一问题连续 2 次修复失败就停手回到根因；未贴命令输出前不得宣称 TDD 完成或测试全绿。完整中文速查见 [PLAYBOOKS.md](skills/local/forge/references/PLAYBOOKS.md)。

## 架构

- **`skills/local/forge/`**：唯一本地常驻自动触发技能，`SKILL.md <= 45` 行纯路由，指向 `references/principles/` 下 24 条 pstack 原则英文原文与 `INDEX.md` 一行一原则索引；`references/PLAYBOOKS.md` 保存 8 大场景地图与全量技能中文速查。
- **`skills/mattpocock/`**：无损迁入 mattpocock/skills 的 25 个正式技能与全部配套文件，保留英文原文与原版触发策略（11 个高频技能可自动触发），仅对 `teach` 改名 `teach-me`，并在引用 Skill tool 的技能末尾补齐跨端兜底。
- **`skills/pstack/`**：由 `scripts/adapt_upstreams.py` 参照 pstack 的 harness 映射批量生成 28 个技能，保留完整英文正文、`create-verification-skill/references/feature-map-example/*`、`poteto-mode` 的 22 套 `playbooks/` 与 `worker.md`；确定性清理 Cursor 耦合后统一为跨客户端中立表述并生成 `agents/openai.yaml`；`tdd` 改名 `tdd-bugfix`。
- **`upstream/`**：`sources.json` 声明公开 HTTPS 上游，`manifest.json` 声明迁入/跳过/改名/原则导入规则，`adapt.lock.json` 记录生成文件哈希；生成物全部提交，CI 无缓存也可离线校验。

## 安装与迁移

```bash
# 默认只挂载 12 个精选顶层技能到每个已发现 harness
./scripts/install.sh --profile work
./scripts/install.sh --profile studio

# 按需启用 / 停用 / 全量挂载（持久化且幂等）
./scripts/install.sh --enable arena
./scripts/install.sh --disable arena
./scripts/install.sh --all

# 只预览、不落盘
./scripts/install.sh --profile work --dry-run

# 查看状态、同步上游、确定性适配、全量自检
./scripts/install.sh --status
make sync-upstream
make adapt-upstream
make verify
```

默认 12 个顶层技能：

- **自动触发（5）**：`forge`、`tdd`、`diagnosing-bugs`、`code-review`、`grilling`
- **手动 `/` 调用（7）**：`poteto-mode`、`grill-me`、`grill-with-docs`、`sharpen`、`bro`、`create-verification-skill`、`maintain-verification-skill`

`--enable <name>`、`--disable <name>`、`--all` 会写入状态目录（默认仓库根，`AETHER_FORGE_STATE_DIR` 可覆盖）的 `.enabled-skills` / `.disabled-skills` / `.all-skills`，后续运行持续生效且幂等；`--profile work|studio` 保留向后兼容，两者都会在所有已发现 harness 上挂载同一套选择。目标目录覆盖：`~/.claude/skills`、`~/.codex/skills`（存在 `~/.codex` 或 `work`）、`~/.cursor/skills`（存在 `~/.cursor`）、`~/.agents/skills`、`~/.gemini/antigravity-cli/skills`（存在或 `work`）、`~/.gemini/antigravity/skills`、`~/.gemini/config/skills`、`~/.gemini/skills`（存在或 `work`；中间两者按存在探测）。

安装脚本严格幂等，preflight 冲突检测在落盘前执行，`--dry-run` 零写入；自动清理指向本仓库 v1 `skills/base|core|heavy/*` 与已移除的 `*/.persona/skills/{ai,eng}-principles` 的过期软链，绝不触碰第三方技能（如 `ego-browser`、`agy-subagent`、`chronicle`、`.system`）。

## 上游同步与适配

```bash
./scripts/sync-upstream.sh --list      # 离线列出已登记上游
./scripts/sync-upstream.sh --check     # 离线校验 sources.json
./scripts/sync-upstream.sh mattpocock  # sparse_path='.' 会关闭 sparse-checkout 检出完整树
./scripts/adapt_upstreams.py           # 确定性生成技能树、原则原文索引与锁文件
./scripts/adapt_upstreams.py --check   # 有缓存比对生成物；无缓存按锁文件离线校验
```

`scripts/adapt_upstreams.py` 幂等可重跑，仅依赖 Python 标准库；`--check` 在 GitHub CI 无上游缓存时校验锁哈希与提交文件一致。适配规则与跳过清单见 [upstream/manifest.json](upstream/manifest.json) 与 [upstream/README.md](upstream/README.md)。

## 全量技能中文速查（54）

### 本地常驻入口（1）

| 技能 | 一句话 |
| :--- | :--- |
| [forge](skills/local/forge/SKILL.md) | 本地唯一常驻自动触发路由：原则索引、poteto-mode Playbook 与分阶段技能指引。 |

### mattpocock 无损上游（25）

| 技能 | 一句话 |
| :--- | :--- |
| [code-review](skills/mattpocock/code-review/SKILL.md) | 按 Standards 与 Spec 双轴并行审查分支、PR 或工作区改动。 |
| [codebase-design](skills/mattpocock/codebase-design/SKILL.md) | 深模块设计词汇：module、interface、depth、seam、adapter、leverage、locality。 |
| [diagnosing-bugs](skills/mattpocock/diagnosing-bugs/SKILL.md) | 难 Bug 与性能回归诊断循环，先搭紧反馈回路再修复。 |
| [domain-modeling](skills/mattpocock/domain-modeling/SKILL.md) | 打磨领域术语，维护 GLOSSARY.md 与 ADR。 |
| [grill-me](skills/mattpocock/grill-me/SKILL.md) | 无状态强压访谈，逐轮打磨计划或设计。 |
| [grill-with-docs](skills/mattpocock/grill-with-docs/SKILL.md) | 带文档产出的访谈，边问边沉淀 ADR 与术语表。 |
| [grilling](skills/mattpocock/grilling/SKILL.md) | 逐轮提问原语，对任何计划、决定或想法做压力测试。 |
| [handoff](skills/mattpocock/handoff/SKILL.md) | 把当前会话压缩成交接文档给下一会话。 |
| [implement](skills/mattpocock/implement/SKILL.md) | 按规格或票实现，内部驱动 tdd 与 code-review。 |
| [implement-spec](skills/mattpocock/implement-spec/SKILL.md) | 读取规格与票图，并行实现子 Agent 落地到集成分支。 |
| [improve-codebase-architecture](skills/mattpocock/improve-codebase-architecture/SKILL.md) | 扫描深模块机会，输出 HTML 报告并访谈选定候选。 |
| [pr](skills/mattpocock/pr/SKILL.md) | 写出可快速评审的 PR 正文与前后证据。 |
| [prototype](skills/mattpocock/prototype/SKILL.md) | 写一次性原型回答状态模型或 UI 设计问题。 |
| [research](skills/mattpocock/research/SKILL.md) | 针对高可信一手资料调研并落盘引用报告。 |
| [retro](skills/mattpocock/retro/SKILL.md) | 对编码会话复盘，改进 Agent 环境而不只改代码。 |
| [tdd](skills/mattpocock/tdd/SKILL.md) | 红-绿-重构的测试驱动开发循环，模型可自动触发。 |
| [teach-me](skills/mattpocock/teach-me/SKILL.md) | 多会话教学工作区，生成课程、参考资料与学习记录（原 teach 改名）。 |
| [to-questionnaire](skills/mattpocock/to-questionnaire/SKILL.md) | 把无法自答的决策整理成给他人填写的问卷。 |
| [to-spec](skills/mattpocock/to-spec/SKILL.md) | 把当前对话无二次访谈地合成为规格并发布到 tracker。 |
| [to-tickets](skills/mattpocock/to-tickets/SKILL.md) | 把规格或计划拆成带阻塞边的 tracer-bullet 票。 |
| [triage](skills/mattpocock/triage/SKILL.md) | 把外部 issue/PR 推进分诊角色并产出 Agent-ready 简报。 |
| [wait-what](skills/mattpocock/wait-what/SKILL.md) | 上一段没讲明白时换种说法重讲。 |
| [wayfinder](skills/mattpocock/wayfinder/SKILL.md) | 为超大工作量建立共享决策票地图并逐张解结。 |
| [wizard](skills/mattpocock/wizard/SKILL.md) | 生成交互式 bash 向导，引导人完成只有人能做的步骤。 |
| [writing-for-agents](skills/mattpocock/writing-for-agents/SKILL.md) | 编写 Agent 消费的文档、技能与 AGENTS.md 的标准。 |

### pstack 去耦合适配（28）

| 技能 | 一句话 |
| :--- | :--- |
| [architect](skills/pstack/architect/SKILL.md) | 动手前勾画类型、签名与模块结构并保持评审在环。 |
| [arena](skills/pstack/arena/SKILL.md) | 并行产出多个候选，选基线并嫁接落选者长处。 |
| [benchmark-checklist](skills/pstack/benchmark-checklist/SKILL.md) | 汇报或依据性能数字前核查测量有效性。 |
| [blast-radius](skills/pstack/blast-radius/SKILL.md) | 穿透 diff 与真实运行证据评估变更影响面。 |
| [bro](skills/pstack/bro/SKILL.md) | 把上一段话用无黑话的大白话重讲。 |
| [correct](skills/pstack/correct/SKILL.md) | 找出 Agent 反复犯的错并固化为架构、类型、lint 或测试。 |
| [create-verification-skill](skills/pstack/create-verification-skill/SKILL.md) | 生成项目本地 `verify-<app>` 端到端驱动与证据技能。 |
| [figure-it-out](skills/pstack/figure-it-out/SKILL.md) | 无现成 Playbook 时设计可审计的大型任务方案。 |
| [how](skills/pstack/how/SKILL.md) | 讲清代码如何工作，以及新代码应该放在哪里。 |
| [in-your-own-words](skills/pstack/in-your-own-words/SKILL.md) | 复述你理解的目标与问题，先对齐再行动。 |
| [interrogate](skills/pstack/interrogate/SKILL.md) | 多模型对抗评审，找盲点与可击破假设。 |
| [ketchup](skills/pstack/ketchup/SKILL.md) | 用大白话与小图同步本会话进展和待决事项。 |
| [maintain-verification-skill](skills/pstack/maintain-verification-skill/SKILL.md) | 定期同步 `verify-<app>` 技能与功能地图。 |
| [no-comments](skills/pstack/no-comments/SKILL.md) | 派独立评审清理无效注释并修复已采纳发现。 |
| [no-prose](skills/pstack/no-prose/SKILL.md) | 审计面向 Agent 的散乱文字，能变成代码、类型、lint 或测试的删掉原文。 |
| [poteto-mode](skills/pstack/poteto-mode/SKILL.md) | 高严谨度工作风格总控：Playbook 路由、子 Agent 与验证纪律。 |
| [recall](skills/pstack/recall/SKILL.md) | 从聊天记录、实时状态与共享记录重建最近工作上下文。 |
| [reflect](skills/pstack/reflect/SKILL.md) | 从当前对话挖掘长期经验并落到具体技能修订。 |
| [reframe](skills/pstack/reframe/SKILL.md) | 用行业精确术语和邻近学科借词重写模糊需求，需核实出处。 |
| [sharpen](skills/pstack/sharpen/SKILL.md) | 让任务做深不做大，并重写提示词。 |
| [show-me-your-work](skills/pstack/show-me-your-work/SKILL.md) | 用 TSV 决策日志记录长任务并交叉审计。 |
| [swarm](skills/pstack/swarm/SKILL.md) | 扇出多个并行 worker 汇总成一份报告。 |
| [tdd-bugfix](skills/pstack/tdd-bugfix/SKILL.md) | 有廉价测试路径的 Bug 修复先写失败回归测试（原 tdd 改名）。 |
| [teach](skills/pstack/teach/SKILL.md) | 并行 how/why 后平实讲懂一段代码或工作。 |
| [technical-writing](skills/pstack/technical-writing/SKILL.md) | 技术写作标准：Diátaxis、开发者风格与指令规则。 |
| [typescript-best-practices](skills/pstack/typescript-best-practices/SKILL.md) | TypeScript 编写与评审最佳实践。 |
| [unslop](skills/pstack/unslop/SKILL.md) | 去除文本中的 AI 腔与套路表达。 |
| [why](skills/pstack/why/SKILL.md) | 解释代码为何如此、数据阈值来源与设计权衡。 |

技能与上游对应关系见 [upstream/README.md](upstream/README.md)；术语定义见 [GLOSSARY.md](GLOSSARY.md)；Agent 工作纪律见 [AGENTS.md](AGENTS.md)。

## 治理与自检

`make verify` 串联 8 项门禁、全部离线单测、适配漂移检查、Shell 语法检查与 `git diff --check`：

1. YAML frontmatter 合法（支持多行 description）且 `name == 目录名`
2. 触发策略一致：`SKILL.md` 的 `disable-model-invocation` 与 `agents/openai.yaml` 的 `policy.allow_implicit_invocation` 严格一致，且 11 个 mattpocock 自动触发技能与 `forge` 保持可自动触发；本地 `forge/SKILL.md <= 45` 行，不允许 `ai-principles` / `eng-principles` 顶层技能
3. 相对 Markdown 链接完整（迁移后的原则原文保持原链接语义）
4. 目录三处一致（`README.md` / `skills/local/forge/references/PLAYBOOKS.md` / `upstream/README.md`）
5. 客户端中立（`skills/**` 无 Cursor 模型名、路径、工具锁与上游专属锁死字段）
6. 零隐私（无本机绝对路径、用户名、主机名、个人邮箱或令牌）
7. 反 AI 套话（中文自写文档检查中文黑名单，其余仅查精确英文黑名单词，不误伤上游原文）
8. 治理健壮（`AGENTS.md <= 45` 行 + 规则表、`sources.json` / `manifest.json` / `adapt.lock.json` Schema）

规则与执行器的逐条映射见 [AGENTS.md](AGENTS.md)。改动通过特性分支与 PR 合入，`.githooks/pre-push` 拦截直推 `main`。

## 许可

MIT，见 [LICENSE](LICENSE)。
