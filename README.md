# Aether Forge

一套跨编码客户端共享的技能仓库：把「通用协作原则 / 工程原则」做成常驻薄路由，把日常命令做成用户显式调用的短技能，把低频重武器按需启用。仓库自带 8 项硬门禁、离线单测与幂等安装脚本，可作为公开模板发布。

## 架构

- **Layer A — `skills/base/`**：2 个模型自动调用的薄原则路由（`ai-principles`、`eng-principles`），每个 `SKILL.md <= 45` 行，只负责按触发信号路由到 `references/*.md`。
- **Layer B1 — `skills/core/`**：`/forge` 路由器 + 9 个每日用户显式调用的斜杠技能，共 10 个；全部 `disable-model-invocation: true`，默认挂载到活跃 harness。
- **Layer B2 — `skills/heavy/`**：8 个低频重武器，默认不挂载以保持 `/` 菜单聚焦；通过 `.enabled-heavy` 或 `./scripts/install.sh --enable <name>` 启用，也可由 `/forge` 用相对路径按需点读。
- **`upstream/`**：声明式上游镜像（`sources.json`），只做只读比对，不自动覆盖本地改动。

技能与上游的对应关系见 [upstream/README.md](upstream/README.md)；术语定义见 [GLOSSARY.md](GLOSSARY.md)；Agent 工作纪律见 [AGENTS.md](AGENTS.md)。

## 快速开始

```bash
# Work MacBook：所有编码 harness 拿全量套件
./scripts/install.sh --profile work

# Mac Studio：编码 harness 拿全量；移动伴随端保持极简（仅 ai-principles）
./scripts/install.sh --profile studio

# 启用 / 停用重武器
./scripts/install.sh --enable <name>
./scripts/install.sh --disable <name>

# 查看状态、同步上游、跑全量自检
./scripts/install.sh --status
make sync-upstream
make verify
```

安装脚本严格幂等：先读现态再 diff，只补差值；`--dry-run` 只打印 `LINK / OK / MIGRATE / PRUNE / WOULD WRITE`，不落任何改动。第三方技能（如 `ego-browser`、`agy-subagent`）永不触碰。

`studio` 模式目录分工：`.claude` 与 `.codex` 挂载 base + core + 已启用 heavy 的全套；`.agents` 与 `.gemini/*` 仅挂 `ai-principles`，保持移动伴随端极简，也避免暂不识别 `disable-model-invocation` 的 Gemini CLI 误触发用户命令。

## 完整目录（20 个技能）

### Base Principles（常驻原则路由）

| 技能 | 来源 | 触发条件 |
| :--- | :--- | :--- |
| [ai-principles](skills/base/ai-principles/SKILL.md) | pstack | 多步协作、反复失败破局、指标归因或方案取舍时 |
| [eng-principles](skills/base/eng-principles/SKILL.md) | pstack | 写代码、重构、自动化脚本或审 PR 时 |

### Router（`/forge`）

| 技能 | 来源 | 触发条件 |
| :--- | :--- | :--- |
| [forge](skills/core/forge/SKILL.md) | hybrid | 任何任务先做 80/20 分流，或需要判断阶段边界时 |

### Stage 1: 需求设计

| 技能 | 来源 | 触发条件 |
| :--- | :--- | :--- |
| [reframe](skills/core/reframe/SKILL.md) | pstack | 需求描述模糊、需要行业精确术语与邻近学科借镜时 |
| [grill](skills/core/grill/SKILL.md) | hybrid | 需求已成形但关键决策未定，需要逐轮访谈收敛时 |
| [to-spec](skills/core/to-spec/SKILL.md) | mattpocock | 对话已对齐，需要零二次访谈地落成规格时 |
| [to-tickets](skills/core/to-tickets/SKILL.md) | mattpocock | 规格已定，需要切垂直票与阻塞关系时 |

### Stage 2: 计划实施

| 技能 | 来源 | 触发条件 |
| :--- | :--- | :--- |
| [tdd](skills/core/tdd/SKILL.md) | hybrid | 需要先红后绿的单切片垂直循环时 |
| [bro](skills/core/bro/SKILL.md) | hybrid | Agent 跑偏、堆黑话或用户要求「说人话」时 |
| [handoff](skills/core/handoff/SKILL.md) | mattpocock | 跨 harness、跨模型或原型绕行需要交接卡时 |
| [sharpen](skills/heavy/sharpen/SKILL.md) | pstack | 任务需要做深不做大、重写提示词时 |
| [architect](skills/heavy/architect/SKILL.md) | hybrid | 跨模块改动动手前需要双草图选型时 |
| [verify-skill](skills/heavy/verify-skill/SKILL.md) | pstack | 仓库缺少脚本化驱动真实应用的验证技能时 |

### Stage 3: 复盘审核与同步

| 技能 | 来源 | 触发条件 |
| :--- | :--- | :--- |
| [review](skills/core/review/SKILL.md) | hybrid | 合入前需要 Spec 轴与标准轴并行审查时 |
| [retro](skills/core/retro/SKILL.md) | hybrid | 长会话或阶段性工作结束需要复盘沉淀时 |
| [teach](skills/heavy/teach/SKILL.md) | pstack | 需要真正讲懂一段代码或改动的来龙去脉时 |
| [blast-radius](skills/heavy/blast-radius/SKILL.md) | pstack | 小 diff 的影响面需要穿透 grep 实证时 |
| [improve-arch](skills/heavy/improve-arch/SKILL.md) | mattpocock | 需要以删除测试盘点架构并给可视图报告时 |
| [no-prose](skills/heavy/no-prose/SKILL.md) | hybrid | 面向 Agent 的文档臃肿、需要减法与门禁化时 |
| [sync-doc](skills/heavy/sync-doc/SKILL.md) | pstack | 开发后需要向外部渠道同步经核实的文档时 |

## 治理与自检

`make verify` 串联 8 项门禁、全部离线单测、Shell 语法检查与 `git diff --check`：

1. YAML frontmatter 合法且 `name == 目录名`
2. 调用纪律（base 模型可调用且 `<= 45` 行；core/heavy 用户调用 + Codex 策略关闭隐式调用）
3. 相对 Markdown 链接完整
4. 目录三处一致（`README.md` / `skills/core/forge/SKILL.md` / `upstream/README.md`）
5. 客户端中立（`skills/**` 无上游耦合锁）
6. 零隐私（无本机绝对路径、用户名、个人邮箱或令牌）
7. 反 AI 套话（排除 `unslop.md` 负例）
8. 治理健壮（`AGENTS.md <= 45` 行 + `sources.json` Schema）

规则与执行器的逐条映射见 [AGENTS.md](AGENTS.md)。改动通过特性分支与 PR 合入，`.githooks/pre-push` 拦截直推 `main`。

## 许可

MIT，见 [LICENSE](LICENSE)。
