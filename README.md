# Aether Forge

Aether Forge 是面向多客户端（Claude Code、Codex、Cursor、Antigravity/Gemini）的统一技能安装仓库。v2 以土豆姐（poteto）的 pstack 为主线，只把 Matt Pocock 中能补齐关键缺口的 7 个技能嫁接进来，再用确定性脚本从上游无损生成并提交全部技能。

- 上游声明与同步：[upstream/sources.json](upstream/sources.json)、[upstream/README.md](upstream/README.md)
- 适配清单与锁：[upstream/manifest.json](upstream/manifest.json)、[upstream/adapt.lock.json](upstream/adapt.lock.json)
- 安装脚本：[scripts/install.sh](scripts/install.sh)
- 校验门禁：[scripts/validate_repo.py](scripts/validate_repo.py)
- 术语表：[GLOSSARY.md](GLOSSARY.md)

## 算法研发流程 Playbook 全览

按算法研发的常见阶段看 pstack 与 Matt 各自覆盖什么，以及仓库的取舍。

| 研发阶段 | pstack 已有 | Matt 已有 | 决策 |
| :--- | :--- | :--- | :--- |
| 1. 需求澄清 | `poteto-mode`、`poteto-help`、`in-your-own-words`、`sharpen`、`reframe`、访谈与 plan playbooks | `grill-with-docs`、`grill-me`、`grilling`、`to-spec`、`to-tickets` | 以 pstack 为主线，嫁接 `grill-with-docs`、`to-spec`、`to-tickets` |
| 2. 调研 | `how`、`why`、`teach`、`recall`、`ketchup` | `research` | Matt 嫁接 `research`（自动触发）；pstack 保留代码理解与回顾 |
| 3. 设计 | `architect`、`arena`、`interrogate`、`blast-radius` | `domain-modeling`、`codebase-design`、`improve-codebase-architecture` | pstack 为主线，嫁接 `improve-codebase-architecture`；其余 Matt 设计技能按需启用 |
| 4. 原型 | `poteto-mode` 的 Prototype playbook、`architect`、`arena` | `prototype` | pstack 覆盖；Matt `prototype` 可额外启用 |
| 5. 实现 | `poteto-mode` 的 Feature playbook、`tdd-bugfix`、`show-me-your-work` | `implement`、`implement-spec`、`tdd` | pstack 覆盖主流程，嫁接 `tdd` 做新行为的垂直红绿切片；Bug 仍用 `tdd-bugfix` |
| 6. 疑难 Bug 排障 | Bug fix / Investigation playbooks、`tdd-bugfix`、`figure-it-out`、`show-me-your-work` | `diagnosing-bugs`、`triage` | pstack 为主线；Matt `diagnosing-bugs` 可额外启用 |
| 7. 实验 / 评测 / 调优 | `benchmark-checklist`、`arena`、Eval / Hillclimb / Perf issue playbooks | 无直接对应 | pstack 覆盖 |
| 8. 端到端验证 | `create-verification-skill`、`maintain-verification-skill`、`poteto-mode` 的验证步骤 | 无直接对应 | pstack 覆盖；`verify-<app>` 必须跑真实流程并贴原始输出 |
| 9. 审查与合并 | `interrogate`、`blast-radius`、`no-comments`、`no-prose`、Babysit / Shipping / Opening a PR playbooks | `code-review`、`pr` | pstack 为主线，嫁接 `code-review` 做 Spec 与 Standards 双轴审查；`pr` 按需启用 |
| 10. 大工程跨会话 | `figure-it-out`、`show-me-your-work`、`swarm`、Multi-phase plan、Session pickup | `to-spec`、`to-tickets`、`wayfinder`、`handoff` | pstack 为主线，嫁接 `to-spec`、`to-tickets`；`wayfinder`、`handoff` 按需启用 |
| 11. 复盘沉淀 | `reflect`、`correct`、`no-prose`、`show-me-your-work` | `retro` | pstack 覆盖；Matt `retro` 按需启用 |

刻意未迁（decision: skipped）：pstack 的 `automate-me`、`make-bot-ui`、`setup-pstack`、`ketchup-video`、`create-formal-verification-skill`、`maintain-formal-verification-skill`、`statechart`（避免 Cursor 绑定、TLA+ 大语料与菜单膨胀）；Matt 的 `ask-matt`（已被 `/poteto-help` 与 `/poteto-mode` 覆盖）、`setup-matt-pocock-skills`（强绑定外部 tracker 初始化）。pstack 的 24 个 `principle-*` 以独立技能原样保留，但默认不挂载。

## 默认挂载与使用

默认在已发现的 harness 上挂载 11 个技能：

| 技能 | 来源 | 用途 |
| :--- | :--- | :--- |
| `poteto-mode` | pstack | 主入口；按任务匹配 playbook 并编排其余技能 |
| `poteto-help` | pstack | 地图与问答入口；不知道用哪个技能时先看它 |
| `sharpen` | pstack | 把提示词改深而不是改长 |
| `bro` | pstack | 用大白话重讲上一条回复 |
| `create-verification-skill` | pstack | 为项目生成端到端 `verify-<app>` 技能 |
| `maintain-verification-skill` | pstack | 维护 `verify-<app>` 与功能地图 |
| `grill-with-docs` | Matt | 结合仓库文档与领域语言的深度追问 |
| `research` | Matt | 基于一手资料调研并落盘（上游允许模型自动触发） |
| `improve-codebase-architecture` | Matt | 找出可深化的模块边界并生成报告 |
| `to-spec` | Matt | 把已谈定的方向整理成规格 |
| `to-tickets` | Matt | 把规格拆成带阻塞关系的可验证票据 |

日常用法：工程任务先输入 `/poteto-mode` 并写清目标与可验证的完成条件；不确定该用哪个技能时输入 `/poteto-help`。仓库还会在 Claude Code 的 `~/.claude/rules/aether-forge.md` 写入一份不超过 6 行的托管常驻规则：在 git 仓库做工程工作（改代码、排障、实验、提 PR）时先读 `poteto-mode`，快速问答跳过。

```bash
./scripts/install.sh --dry-run          # 预览，不落盘
./scripts/install.sh                    # 默认挂载上述 11 个技能并安装常驻规则
./scripts/install.sh --enable arena     # 追加一个技能并持久化
./scripts/install.sh --disable sharpen  # 停用一个技能并持久化
./scripts/install.sh --all              # 挂载仓库内全部技能（含 principle-*）
./scripts/install.sh --uninstall-rules  # 只移除托管常驻规则
./scripts/install.sh --status
```

安装目标目录：`~/.claude/skills`、`~/.codex/skills`（存在 `~/.codex` 或 profile 为 `work`）、`~/.cursor/skills`（存在时）、`~/.agents/skills`、`~/.gemini/antigravity-cli/skills`（存在或 `work`）、`~/.gemini/antigravity/skills`（存在时）、`~/.gemini/config/skills`（存在时）、`~/.gemini/skills`（存在或 `work`）。`--profile work|studio` 保留兼容，二者挂载相同技能集。安装严格幂等，冲突在写入前预检；自动清理指向本仓库旧 v1 或 PR #1 时期目录的过期软链，并迁移指向 `.persona/skills/ai-principles` 与 `.persona/skills/eng-principles` 的旧软链，绝不触碰第三方技能。Codex、Cursor、Antigravity/Gemini 等没有已验证的常驻规则落点，安装脚本不改它们的用户文件；需要等效行为时手动在客户端全局指令中写一句：`工程任务先读 poteto-mode 技能并遵循它`。

## 技能总目录

默认挂载用 ★ 标出。全部技能由 `scripts/adapt_upstreams.py` 从上游缓存生成并提交。

### pstack（主线）

| 技能 | 说明 |
| :--- | :--- |
| ★ `poteto-mode` | 主流程模式：匹配 playbook、编排子技能并要求真实证据 |
| ★ `poteto-help` | 总览与路由问答；说明技能、playbook 与原则的适用场景 |
| ★ `sharpen` | 四问后重写提示词，只改写不执行任务 |
| ★ `bro` | 用大白话复述最后一条消息 |
| ★ `create-verification-skill` | 生成项目本地 `verify-<app>` 端到端验证技能 |
| ★ `maintain-verification-skill` | 维护 `verify-<app>` 与功能地图，防止验证失真 |
| `architect` | 写代码前先定类型、签名与模块形状，并在实现中持续校验 |
| `arena` | 同一任务并行多候选，取最佳底座并合入其余候选的优点 |
| `benchmark-checklist` | 汇报性能数字前核查测量限制、误差与可重复性 |
| `blast-radius` | 找出一处改动在 diff 之外可能破坏什么，并用真实运行证明安全性 |
| `correct` | 找出 agent 在本仓库反复犯的错并编码成约束 |
| `figure-it-out` | 没有现成 playbook 时设计可审计的大任务执行方案 |
| `how` | 解释代码如何运作、该放在哪一层、归属哪个模块 |
| `in-your-own-words` | 用自己的话复述用户目标与问题，先对齐再动手 |
| `interrogate` | 多模型对抗审查，找盲点、尝试攻破 diff |
| `ketchup` | 用大白话和小图小结本会话自上次回复以来的变化 |
| `no-comments` | 只读评论审查员检查注释噪音，修复并沉淀可编码约束 |
| `no-prose` | 审计面向 agent 的散文，把可执行规则改成代码与检查 |
| `recall` | 从历史会话、实时状态与共享记录重建近期工作上下文 |
| `reflect` | 从当前会话提炼持久教训并落到具体技能修改 |
| `reframe` | 补上领域术语与邻近领域借词，核实出处后重写描述 |
| `show-me-your-work` | 为长任务保留逐条决策记录（内容、原因、证据、结果） |
| `swarm` | 并行分片或竞速 worker，汇总成一份报告 |
| `tdd-bugfix` | 有廉价本地测试时先写失败测试再修 Bug |
| `teach` | 把一块工作讲清楚，让听者真正理解 |
| `technical-writing` | 技术写作规范：Diátaxis、开发者风格、STE 与 Global English |
| `typescript-best-practices` | TypeScript 编码规范 |
| `unslop` | 清理任何写作中的 AI 腔调 |
| `why` | 解释设计原因、回归缘由、事后复盘与数据阈值 |
| `principle-attack-the-premise` | 多个共享同一前提的修复都失败时，先写下并验证前提 |
| `principle-boundary-discipline` | 校验、错误处理与框架适配放在系统边界，内部信任类型 |
| `principle-build-the-lever` | 任何非平凡工作都先造出可重跑的工具或证明脚本 |
| `principle-encode-lessons-in-structure` | 同一提醒写第二次时，把它编码进 lint、脚本或结构 |
| `principle-exhaust-the-design-space` | 没有先例的交互或架构决策先做 2–3 个竞争原型 |
| `principle-experience-first` | 产品、UX 与功能范围取舍时以用户真实体验为先 |
| `principle-explain-the-number` | 测量前与使用任何数字前，先搞清楚限制它的因素 |
| `principle-fix-root-causes` | 排障时追到系统第一次出错的位置并修在那里 |
| `principle-foundational-thinking` | 写逻辑前先想清楚核心类型、数据结构和共享状态 |
| `principle-guard-the-context-window` | 上下文膨胀时把批量读取交给子 agent，主线程保留摘要 |
| `principle-laziness-protocol` | 重构或加抽象前先问能否删除与缩小改动 |
| `principle-make-operations-idempotent` | 命令、生命周期与重试循环要能收敛到同一终态 |
| `principle-migrate-callers-then-delete-legacy-apis` | 迁移调用方与删除旧 API 放在同一波完成 |
| `principle-minimize-reader-load` | 难追踪的代码要数层数、隐藏状态并收窄可变范围 |
| `principle-model-the-domain` | 状态逻辑或重复形状假设应编码成领域结构而非散落分支 |
| `principle-never-block-on-the-human` | 可逆工作直接推进并给结果，不卡在“要不要做”上 |
| `principle-outcome-oriented-execution` | 有明确阶段的迁移与重写要收敛到目标架构 |
| `principle-prove-it-works` | 完成任务后、宣布完成前，对照真实产物验证 |
| `principle-redesign-from-first-principles` | 把新需求当成第一天就存在，重新设计现有结构 |
| `principle-separate-before-serializing-shared-state` | 并发写入共享文件、分支或状态前先消除共享 |
| `principle-sequence-verifiable-units` | 多步工作切成每步都有检查的小单元，按序证明 |
| `principle-subtract-before-you-add` | 新增、重构或重写前先移除死重量 |
| `principle-test-behavior-not-implementation` | 测试断言用户可观察的行为，而不是内部实现 |
| `principle-type-system-discipline` | 用类型让非法状态不可表示，边界处解析外部数据 |

### Matt Pocock（嫁接）

| 技能 | 说明 |
| :--- | :--- |
| ★ `grill-with-docs` | 深度追问计划或设计，同时沉淀 ADR 与术语表 |
| ★ `research` | 基于高可信一手来源调研并把结论写成仓库 Markdown（模型可自动触发） |
| ★ `improve-codebase-architecture` | 扫描可深化模块的机会，生成 HTML 报告后逐项追问 |
| ★ `to-spec` | 把当前对话整理成规格并发布到 issue tracker（无 tracker 时落本地文件） |
| ★ `to-tickets` | 把计划或规格拆成带阻塞边的 tracer-bullet 票据（无 tracker 时落本地文件） |
| `code-review` | 从固定基点起按 Standards 与 Spec 两轴审查改动 |
| `codebase-design` | 深模块设计的共享词汇与取舍框架 |
| `diagnosing-bugs` | 疑难 Bug 与性能回归的诊断循环 |
| `domain-modeling` | 建立并打磨项目领域模型 |
| `grill-me` | 对计划或设计做不放松的追问访谈 |
| `grilling` | 对计划、决策或想法连续追问 |
| `handoff` | 把当前会话压缩成交接文档供另一 agent 接手 |
| `implement` | 按规格或票据实现一项工作 |
| `implement-spec` | 按 `/to-spec` 与 `/to-tickets` 的产物写代码 |
| `pr` | 撰写 PR 描述 |
| `prototype` | 为回答设计问题构建一次性原型 |
| `retro` | 对一次编码会话做复盘 |
| `tdd` | 测试驱动开发（垂直红绿切片） |
| `teach-me` | 在当前工作区内教授新技能或概念 |
| `to-questionnaire` | 把暂时无法回答的决策整理成他人可填写的问卷 |
| `triage` | 按状态机分诊 issue 与外部 PR，补齐可执行简报 |
| `wait-what` | 停下来澄清没听懂的内容 |
| `wayfinder` | 用 issue tracker 上的决策票据地图规划跨会话大工程 |
| `wizard` | 生成交互式 bash 向导，引导人完成只有人能做的步骤 |
| `writing-for-agents` | 为 agent 编写指令文档的写作方法 |

## 开发与校验

```bash
make verify          # 8 项门禁 + adapt --check + 离线单测 + bash -n + git diff --check
make adapt-upstream  # 从 upstream/.cache 重新生成 skills/{mattpocock,pstack} 与锁文件
bash scripts/sync-upstream.sh --all   # 拉取上游到 upstream/.cache
```

`upstream/.cache/` 不入库；CI 离线校验锁文件、生成物哈希与 overlay 输入哈希。改动生成内容时先改 `upstream/manifest.json`、`upstream/overlays/*.md` 或 `scripts/adapt_upstreams.py`，再运行 `make adapt-upstream`，不要手改 `skills/mattpocock/**` 或 `skills/pstack/**`。
