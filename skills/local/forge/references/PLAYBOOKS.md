# Playbooks & 全量技能速查

本页是 `/forge` 的第二阶段目录：8 大场景 → 对应 Playbook 与技能，以及仓库全部 54 个技能的一句话中文索引。原则原文索引见 [principles/INDEX.md](principles/INDEX.md)；运行时用 `SKILL.md` 的真实路径拼出 `../../pstack/<x>/SKILL.md` 与 `../../mattpocock/<x>/SKILL.md` 来读取上游技能。

All relative paths in this skill are relative to this file's real location: resolve symlinks first (realpath/readlink -f) before following `../`.

## 八大场景 Playbook 全览图

| # | 场景 | 主 Playbook（`../../../pstack/poteto-mode/`） | 主力技能 | 产出与判据 |
| :--- | :--- | :--- | :--- | :--- |
| 1 | 模糊想法打磨成规格与票 | [investigation.md](../../../pstack/poteto-mode/playbooks/investigation.md) · [prototype.md](../../../pstack/poteto-mode/playbooks/prototype.md) · [multi-phase-plan.md](../../../pstack/poteto-mode/playbooks/multi-phase-plan.md) | `grill-with-docs`、`grill-me`、`grilling`、`domain-modeling`、`reframe`、`sharpen`、`in-your-own-words`、`to-spec`、`to-tickets`、`wayfinder`、`to-questionnaire`、`research`、`handoff` | 规格、术语表/ADR 与带阻塞边的垂直票 |
| 2 | 标准功能开发 | [feature.md](../../../pstack/poteto-mode/playbooks/feature.md) · [autonomous-run.md](../../../pstack/poteto-mode/playbooks/autonomous-run.md) | `implement`、`implement-spec`、`tdd`、`tdd-bugfix`、`wizard`、`pr`、`writing-for-agents` | 可验证的垂直切片、绿测与可评审 PR |
| 3 | 疑难 Bug 排障 | [bug-fix.md](../../../pstack/poteto-mode/playbooks/bug-fix.md) · [trace-forensics.md](../../../pstack/poteto-mode/playbooks/trace-forensics.md) · [runtime-forensics.md](../../../pstack/poteto-mode/playbooks/runtime-forensics.md) | `diagnosing-bugs`、`why`、`how`、`blast-radius`、`interrogate` | 可复现失败证据、根因与回归测试 |
| 4 | 端到端验证生成与维护 | [visual-parity.md](../../../pstack/poteto-mode/playbooks/visual-parity.md) | `create-verification-skill`、`maintain-verification-skill`、`teach`、`benchmark-checklist`、`blast-radius` | 项目本地 `verify-<app>` 技能、功能地图与可留存证据 |
| 5 | 重构与架构体检 | [refactoring.md](../../../pstack/poteto-mode/playbooks/refactoring.md) · [worktree-cleanup.md](../../../pstack/poteto-mode/playbooks/worktree-cleanup.md) | `improve-codebase-architecture`、`codebase-design`、`architect`、`domain-modeling`、`correct`、`no-prose`、`unslop`、`technical-writing` | 行为保持的小步重构与删除测试架构报告 |
| 6 | 性能/实验/评测调优 | [perf-issue.md](../../../pstack/poteto-mode/playbooks/perf-issue.md) · [hillclimb.md](../../../pstack/poteto-mode/playbooks/hillclimb.md) · [eval.md](../../../pstack/poteto-mode/playbooks/eval.md) | `benchmark-checklist`、`arena`、`swarm`、`interrogate`、`show-me-your-work`、`figure-it-out` | 可复核的基线/后测数字、盲评与可重复实验 |
| 7 | 代码审查与对抗挑战 | [opening-a-pr.md](../../../pstack/poteto-mode/playbooks/opening-a-pr.md) · [shipping.md](../../../pstack/poteto-mode/playbooks/shipping.md) · [babysit.md](../../../pstack/poteto-mode/playbooks/babysit.md) | `code-review`、`pr`、`no-comments`、`interrogate`、`arena`、`swarm`、`blast-radius`、`correct`、`unslop`、`technical-writing` | 双轴审查结论、可快速评审的 PR 与独立验证裁决 |
| 8 | 控场救偏与复盘沉淀 | [pause-safely.md](../../../pstack/poteto-mode/playbooks/pause-safely.md) · [session-pickup.md](../../../pstack/poteto-mode/playbooks/session-pickup.md) · [autopilot-full.md](../../../pstack/poteto-mode/playbooks/autopilot-full.md) · [autopilot-stack.md](../../../pstack/poteto-mode/playbooks/autopilot-stack.md) · [authoring-a-skill.md](../../../pstack/poteto-mode/playbooks/authoring-a-skill.md) | `poteto-mode`、`bro`、`wait-what`、`ketchup`、`recall`、`reflect`、`retro`、`show-me-your-work`、`teach-me` | 止损交接、上下文恢复、决策日志与技能/门禁沉淀 |

## 全量技能中文速查（54）

### 本地常驻入口（1）

| 技能 | 一句话 |
| :--- | :--- |
| [forge](../SKILL.md) | 本地唯一常驻自动触发路由：原则索引、poteto-mode Playbook 与分阶段技能指引。 |

### mattpocock 无损上游（25）

| 技能 | 一句话 |
| :--- | :--- |
| [code-review](../../../mattpocock/code-review/SKILL.md) | 按 Standards 与 Spec 双轴并行审查分支、PR 或工作区改动。 |
| [codebase-design](../../../mattpocock/codebase-design/SKILL.md) | 深模块设计词汇：module、interface、depth、seam、adapter、leverage、locality。 |
| [diagnosing-bugs](../../../mattpocock/diagnosing-bugs/SKILL.md) | 难 Bug 与性能回归诊断循环，先搭紧反馈回路再修复。 |
| [domain-modeling](../../../mattpocock/domain-modeling/SKILL.md) | 打磨领域术语，维护 GLOSSARY.md 与 ADR。 |
| [grill-me](../../../mattpocock/grill-me/SKILL.md) | 无状态强压访谈，逐轮打磨计划或设计。 |
| [grill-with-docs](../../../mattpocock/grill-with-docs/SKILL.md) | 带文档产出的访谈，边问边沉淀 ADR 与术语表。 |
| [grilling](../../../mattpocock/grilling/SKILL.md) | 逐轮提问原语，对任何计划、决定或想法做压力测试。 |
| [handoff](../../../mattpocock/handoff/SKILL.md) | 把当前会话压缩成交接文档给下一会话。 |
| [implement](../../../mattpocock/implement/SKILL.md) | 按规格或票实现，内部驱动 tdd 与 code-review。 |
| [implement-spec](../../../mattpocock/implement-spec/SKILL.md) | 读取规格与票图，并行实现子 Agent 落地到集成分支。 |
| [improve-codebase-architecture](../../../mattpocock/improve-codebase-architecture/SKILL.md) | 扫描深模块机会，输出 HTML 报告并访谈选定候选。 |
| [pr](../../../mattpocock/pr/SKILL.md) | 写出可快速评审的 PR 正文与前后证据。 |
| [prototype](../../../mattpocock/prototype/SKILL.md) | 写一次性原型回答状态模型或 UI 设计问题。 |
| [research](../../../mattpocock/research/SKILL.md) | 针对高可信一手资料调研并落盘引用报告。 |
| [retro](../../../mattpocock/retro/SKILL.md) | 对编码会话复盘，改进 Agent 环境而不只改代码。 |
| [tdd](../../../mattpocock/tdd/SKILL.md) | 红-绿-重构的测试驱动开发循环，模型可自动触发。 |
| [teach-me](../../../mattpocock/teach-me/SKILL.md) | 多会话教学工作区，生成课程、参考资料与学习记录（原 teach 改名）。 |
| [to-questionnaire](../../../mattpocock/to-questionnaire/SKILL.md) | 把无法自答的决策整理成给他人填写的问卷。 |
| [to-spec](../../../mattpocock/to-spec/SKILL.md) | 把当前对话无二次访谈地合成为规格并发布到 tracker。 |
| [to-tickets](../../../mattpocock/to-tickets/SKILL.md) | 把规格或计划拆成带阻塞边的 tracer-bullet 票。 |
| [triage](../../../mattpocock/triage/SKILL.md) | 把外部 issue/PR 推进分诊角色并产出 Agent-ready 简报。 |
| [wait-what](../../../mattpocock/wait-what/SKILL.md) | 上一段没讲明白时换种说法重讲。 |
| [wayfinder](../../../mattpocock/wayfinder/SKILL.md) | 为超大工作量建立共享决策票地图并逐张解结。 |
| [wizard](../../../mattpocock/wizard/SKILL.md) | 生成交互式 bash 向导，引导人完成只有人能做的步骤。 |
| [writing-for-agents](../../../mattpocock/writing-for-agents/SKILL.md) | 编写 Agent 消费的文档、技能与 AGENTS.md 的标准。 |

### pstack 去耦合适配（28）

| 技能 | 一句话 |
| :--- | :--- |
| [architect](../../../pstack/architect/SKILL.md) | 动手前勾画类型、签名与模块结构并保持评审在环。 |
| [arena](../../../pstack/arena/SKILL.md) | 并行产出多个候选，选基线并嫁接落选者长处。 |
| [benchmark-checklist](../../../pstack/benchmark-checklist/SKILL.md) | 汇报或依据性能数字前核查测量有效性。 |
| [blast-radius](../../../pstack/blast-radius/SKILL.md) | 穿透 diff 与真实运行证据评估变更影响面。 |
| [bro](../../../pstack/bro/SKILL.md) | 把上一段话用无黑话的大白话重讲。 |
| [correct](../../../pstack/correct/SKILL.md) | 找出 Agent 反复犯的错并固化为架构、类型、lint 或测试。 |
| [create-verification-skill](../../../pstack/create-verification-skill/SKILL.md) | 生成项目本地 `verify-<app>` 端到端驱动与证据技能。 |
| [figure-it-out](../../../pstack/figure-it-out/SKILL.md) | 无现成 Playbook 时设计可审计的大型任务方案。 |
| [how](../../../pstack/how/SKILL.md) | 讲清代码如何工作，以及新代码应该放在哪里。 |
| [in-your-own-words](../../../pstack/in-your-own-words/SKILL.md) | 复述你理解的目标与问题，先对齐再行动。 |
| [interrogate](../../../pstack/interrogate/SKILL.md) | 多模型对抗评审，找盲点与可击破假设。 |
| [ketchup](../../../pstack/ketchup/SKILL.md) | 用大白话与小图同步本会话进展和待决事项。 |
| [maintain-verification-skill](../../../pstack/maintain-verification-skill/SKILL.md) | 定期同步 `verify-<app>` 技能与功能地图。 |
| [no-comments](../../../pstack/no-comments/SKILL.md) | 派独立评审清理无效注释并修复已采纳发现。 |
| [no-prose](../../../pstack/no-prose/SKILL.md) | 审计面向 Agent 的散乱文字，能变成代码、类型、lint 或测试的删掉原文。 |
| [poteto-mode](../../../pstack/poteto-mode/SKILL.md) | 高严谨度工作风格总控：Playbook 路由、子 Agent 与验证纪律。 |
| [recall](../../../pstack/recall/SKILL.md) | 从聊天记录、实时状态与共享记录重建最近工作上下文。 |
| [reflect](../../../pstack/reflect/SKILL.md) | 从当前对话挖掘长期经验并落到具体技能修订。 |
| [reframe](../../../pstack/reframe/SKILL.md) | 用行业精确术语和邻近学科借词重写模糊需求，需核实出处。 |
| [sharpen](../../../pstack/sharpen/SKILL.md) | 让任务做深不做大，并重写提示词。 |
| [show-me-your-work](../../../pstack/show-me-your-work/SKILL.md) | 用 TSV 决策日志记录长任务并交叉审计。 |
| [swarm](../../../pstack/swarm/SKILL.md) | 扇出多个并行 worker 汇总成一份报告。 |
| [tdd-bugfix](../../../pstack/tdd-bugfix/SKILL.md) | 有廉价测试路径的 Bug 修复先写失败回归测试（原 tdd 改名）。 |
| [teach](../../../pstack/teach/SKILL.md) | 并行 how/why 后平实讲懂一段代码或工作。 |
| [technical-writing](../../../pstack/technical-writing/SKILL.md) | 技术写作标准：Diátaxis、开发者风格与指令规则。 |
| [typescript-best-practices](../../../pstack/typescript-best-practices/SKILL.md) | TypeScript 编写与评审最佳实践。 |
| [unslop](../../../pstack/unslop/SKILL.md) | 去除文本中的 AI 腔与套路表达。 |
| [why](../../../pstack/why/SKILL.md) | 解释代码为何如此、数据阈值来源与设计权衡。 |

## 默认挂载与按需启用

默认只把 12 个顶层技能挂载到每个已发现 harness：自动触发的 `forge`、`tdd`、`diagnosing-bugs`、`code-review`、`grilling`，以及手动 `/` 调用的 `poteto-mode`、`grill-me`、`grill-with-docs`、`sharpen`、`bro`、`create-verification-skill`、`maintain-verification-skill`。其余技能由 `./scripts/install.sh --enable <name>` 按需启用，`--disable <name>` 停用，`--all` 挂载全部 54 个顶层技能。
