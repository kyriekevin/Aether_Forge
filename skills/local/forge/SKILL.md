---
name: forge
description: 本地唯一常驻自动触发路由：非琐碎任务先查原则索引，大目标转 poteto-mode 与 Playbook，按阶段分流 grilling / diagnosing-bugs / tdd / code-review。
---

# Forge — 常驻路由

非琐碎任务先读 [principles/INDEX.md](references/principles/INDEX.md)，按需点读同目录 `principle-*.md` 原文；多步大目标转 **poteto-mode** 并按其匹配的 Playbook 执行。全量中文技能与 8 大场景地图见 [PLAYBOOKS.md](references/PLAYBOOKS.md)。

## 第二阶段技能定位

先把本文件真实路径解析出来（本技能以软链挂载，不要直接 `readlink SKILL.md`）：

```bash
FORGE_SKILL="$(python3 -c 'import os,sys; print(os.path.realpath(sys.argv[1]))' "<挂载目录>/forge/SKILL.md")"
FORGE_DIR="$(dirname "$FORGE_SKILL")"
# 同级上游技能：$FORGE_DIR/../../pstack/<x>/SKILL.md 与 $FORGE_DIR/../../mattpocock/<x>/SKILL.md
```

按 `$FORGE_DIR/references/PLAYBOOKS.md` 里的路径读取；命中后先读对应 `SKILL.md` 再执行。

All relative paths in this skill are relative to this file's real location: resolve symlinks first (realpath/readlink -f) before following `../`.

## 按阶段路由（一阶段一主技能，不混用）

- 需求不清 → `grilling`（或落地仓库时 `grill-with-docs` / `grill-me`）。
- 修 Bug → `diagnosing-bugs` 复现并定位根因，再按 `tdd-bugfix` 规则修复：先在真实入口写失败回归测试。
- 新行为 → `tdd`，按垂直切片红-绿迭代。
- 提 PR 前 → `code-review`；只有设计本身有争议时才加 `interrogate`。
- `poteto-mode` 激活时，其 Playbook 优先于 matt 技能。

## 硬门禁

- 仓库已有 `verify-<app>` 技能且改动核心逻辑时，必须先跑它并在回复里粘贴原始输出才算完成；自己写的局部单测不能单独作为通过证据。
- 同一问题连续 2 次修复失败，停止打补丁，回到根因重新诊断。
- 未贴出命令输出前，禁止宣称 TDD 完成或测试全绿。

完成判据：给出阶段路由与所读技能路径，遵守硬门禁后才宣告完成。
