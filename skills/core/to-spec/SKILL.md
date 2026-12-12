---
name: to-spec
description: 把已对齐的对话合成为本地规格文件，零二次访谈。grill 结束或需求已明确、准备进入实施前使用。
disable-model-invocation: true
---

# To Spec — 对话到规格

## 1. 取材，不重做需求访谈

只读现有对话、`GLOSSARY.md`、`docs/adr/` 与仓库代码。**不重做多轮需求访谈**：缺口能从文件推断就推断并标注假设；只有会改变规格走向且文件无法回答的问题才允许问一句。

## 2. 写正文前的一次 seam 确认

列出计划测试的公共 seam，按“最高、最少”排序，理想是 1 个。每个 seam 写：从哪里驱动、断言什么可观测结果、为什么它比下一个候选更高。写正文前只做这一次测试 seam 单步确认；seam 没定，规格不写。

## 3. 规格结构

```markdown
# <Feature Name>

## Problem Statement
## Solution
## User Stories
## Implementation Decisions
## Testing Decisions
## Out of Scope
```

- **Problem Statement**：谁在什么场景遇到什么、现在怎么应付、为什么不够。
- **Solution**：一段目标终态；不写步骤流水账。
- **User Stories**：`As a <角色>, I want <行为>, so that <结果>`，每条可验收。
- **Implementation Decisions**：写决策与理由；省略易腐烂的文件路径与代码片段，只保留决策密集的原型 schema、类型形状或状态机。适用时引用 GLOSSARY 术语。
- **Testing Decisions**：seam 列表、每个 seam 的行为断言、测什么不测什么。
- **Out of Scope**：明确不做的相邻能力，防止实施时扩范围。

正文过一遍去 AI 腔清单。相对本技能**目录**的物理路径（`cd -P "$(dirname "<SKILL.md 实际路径>")" && pwd -P`）为 `../../base/ai-principles/references/unslop.md`；扁平挂载目录下可直接读 `../ai-principles/references/unslop.md`。保留全部数字、限制与取舍。

## 4. 本地落盘（默认）

- 路径：`.scratch/<feature-slug>/spec.md`，slug 用短横线小写英文。
- 幂等追加忽略规则，**不改 tracked `.gitignore`，不弄脏 `git status`**：

```bash
exc="$(git rev-parse --git-common-dir)/info/exclude"
mkdir -p "$(dirname "$exc")"
grep -qxF '.scratch/' "$exc" 2>/dev/null || printf '.scratch/\n' >> "$exc"
```

- 写完打印路径与一句摘要。只有用户明确要求时才发布到 GitHub/GitLab issue 或 PR。

完成判据：规格文件已落盘；seam 已确认；GitHub 未发布；`git status --short` 不因 `.scratch/` 变脏。
