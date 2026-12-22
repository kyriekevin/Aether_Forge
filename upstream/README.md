# Upstream Mirror

`upstream/` 登记两个只读上游来源，并用声明式清单与确定性脚本生成仓库内的技能树。生成结果全部提交，CI 在无网络、无 `upstream/.cache/` 的环境下用锁文件校验漂移。

## 登记与同步

编辑 [sources.json](sources.json)，每个来源含 `id`、`repo`、`branch`、`sparse_path`、`description` 五个键。`id` 唯一，`repo` 使用公开 HTTPS URL，`sparse_path` 为 `.` 表示整仓。

```bash
./scripts/sync-upstream.sh --list      # 列出已登记上游
./scripts/sync-upstream.sh --check     # 离线校验 Schema
./scripts/sync-upstream.sh pstack      # 浅拉取到 upstream/.cache/pstack
./scripts/sync-upstream.sh --all       # 拉取全部上游
```

同步脚本对 `sparse_path == "."` 使用 `git sparse-checkout disable` 获得完整树，其余路径仍用 `git sparse-checkout set`，避免 cone 模式漏掉 `skills/` 子目录。缓存 `upstream/.cache/` 已 gitignore，绝不改写 `skills/`。

## 确定性适配

- 清单：[manifest.json](manifest.json) 声明生成根目录、跳过/改名、原则清单、丢弃路径与 overlay 映射。
- 脚本：[../scripts/adapt_upstreams.py](../scripts/adapt_upstreams.py) 只用标准库，幂等可重跑；`--check` 校验生成物与上游缓存/锁文件一致性。
- Overlay：[overlays/](overlays/) 放置极薄的追加段落（`poteto-mode` 的 Matt 嫁接入口、`poteto-help` 的 Matt 技能清单、`to-spec` 与 `to-tickets` 的无 tracker 本地落盘兜底）。overlay 输入哈希写入 [adapt.lock.json](adapt.lock.json)，离线也能发现漂移。
- 生成根目录：`skills/mattpocock/`（无损迁入，保留英文原文、配套文件与上游触发方式）与 `skills/pstack/`（去 Cursor 耦合后保留英文正文、全部 references、22 套 playbooks 与 worker.md）。不存在 `skills/local/`。

### 转换规则摘要

| 上游 | 处理 | 结果 |
| :--- | :--- | :--- |
| mattpocock engineering + productivity | 跳过 `ask-matt`、`setup-matt-pocock-skills`；`teach` → `teach-me`；对含 `Skill tool` 调用的正文追加跨端兜底句 | 25 个技能，11 个保持模型自动触发，其余保持用户调用 |
| pstack skills | 跳过 `automate-me`、`make-bot-ui`、`setup-pstack`、`ketchup-video`、`create-formal-verification-skill`、`maintain-formal-verification-skill`、`statechart`；`tdd` → `tdd-bugfix`；24 个 `principle-*` 原样恢复为独立技能目录；丢弃仅 Cursor/TS 用的 PR 监控脚本 | 53 个技能（29 个常规技能 + 24 个原则技能）；全部保持 `disable-model-invocation: true` |
| pstack 去 Cursor 耦合 | 将 `pstack-models.mdc`、`api2.cursor.sh`、Bugbot、cursor-team-kit、Cursor 模型名、`poteto-agent`、`comment-sicko`、`.cursor/` 路径等替换为跨客户端中立表述；无法解析的相对链接退化为纯文本 | 生成后由门禁 `check_neutrality` 复查 |
| 通用 | 含 `../` 的相对 Markdown 文件补 realpath 兼容脚注；生成 `agents/openai.yaml` 且与 `disable-model-invocation` 严格一致 | 适配器内置断言，`validate_repo.py` 二次校验 |

## 生成技能对照

### pstack（53）

常规技能：`poteto-mode`、`poteto-help`、`architect`、`arena`、`benchmark-checklist`、`blast-radius`、`bro`、`correct`、`create-verification-skill`、`figure-it-out`、`how`、`in-your-own-words`、`interrogate`、`ketchup`、`maintain-verification-skill`、`no-comments`、`no-prose`、`recall`、`reflect`、`reframe`、`sharpen`、`show-me-your-work`、`swarm`、`tdd-bugfix`、`teach`、`technical-writing`、`typescript-best-practices`、`unslop`、`why`。

原则技能（上游原文，默认不挂载）：`principle-attack-the-premise`、`principle-boundary-discipline`、`principle-build-the-lever`、`principle-encode-lessons-in-structure`、`principle-exhaust-the-design-space`、`principle-experience-first`、`principle-explain-the-number`、`principle-fix-root-causes`、`principle-foundational-thinking`、`principle-guard-the-context-window`、`principle-laziness-protocol`、`principle-make-operations-idempotent`、`principle-migrate-callers-then-delete-legacy-apis`、`principle-minimize-reader-load`、`principle-model-the-domain`、`principle-never-block-on-the-human`、`principle-outcome-oriented-execution`、`principle-prove-it-works`、`principle-redesign-from-first-principles`、`principle-separate-before-serializing-shared-state`、`principle-sequence-verifiable-units`、`principle-subtract-before-you-add`、`principle-test-behavior-not-implementation`、`principle-type-system-discipline`。

### mattpocock（25）

`code-review`、`codebase-design`、`diagnosing-bugs`、`domain-modeling`、`grill-me`、`grill-with-docs`、`grilling`、`handoff`、`implement`、`implement-spec`、`improve-codebase-architecture`、`pr`、`prototype`、`research`、`retro`、`tdd`、`teach-me`、`to-questionnaire`、`to-spec`、`to-tickets`、`triage`、`wait-what`、`wayfinder`、`wizard`、`writing-for-agents`。

## 升级流程

1. `./scripts/sync-upstream.sh --all` 更新 `upstream/.cache/`。
2. 如有新增/改名/跳过技能，同步修改 [manifest.json](manifest.json)、[overlays/](overlays/)、[../README.md](../README.md) 本文件对照表与 [../scripts/validate_repo.py](../scripts/validate_repo.py) 的必需技能/触发策略集合。
3. 运行 `make adapt-upstream` 重新生成并更新锁文件。
4. 运行 `make verify` 全绿后提交。
