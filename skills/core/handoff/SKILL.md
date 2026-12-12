---
name: handoff
description: 生成跨 harness、跨模型或原型绕行用的交接卡，写到临时目录并打印可粘贴的开场提示。需要换客户端或换模型继续时使用。
disable-model-invocation: true
---

# Handoff — 可移植交接卡

写入 `${TMPDIR:-/tmp}/handoff-<YYYYMMDD-HHMM>-<slug>.md`，**绝不写进仓库工作树**。文件本身要能被另一个客户端冷读，不依赖当前对话。

## 卡片结构

```markdown
# Handoff — <slug>

> Generated at: <ISO 8601 timestamp>
> ⚠️ Drift warning: 磁盘、分支与远端可能已变化。使用前先跑 `git status`、`git log -1`，核对下面每个 SHA 与路径仍然存在，不一致则以真实状态为准。

## Goal / Next Focus
## Context Pointers
## Unrecorded Decisions & Dead Ends
## Suggested Skills
## Secrets Check
```

- **Goal / Next Focus**：目标一段，下一步一个动作。写“接手者第一件事做什么”，不写完整历史。
- **Context Pointers**：只放路径、提交 SHA、issue/PR URL、文档位置。**禁止复制规格或 diff 原文**——指针指向一手来源，复制会制造第二份会腐烂的事实。
- **Unrecorded Decisions & Dead Ends**：对话里定了但没进文件的选择，以及试过并放弃的路径及原因。这是交接卡最有价值的部分，采访当前对话补全。
- **Suggested Skills**：接手后应调用的 2–4 个命令（如 `/grill`、`/to-tickets`、`/review`），各一句为什么。
- **Secrets Check**：发布前逐段扫令牌、cookie、私钥、个人邮箱与本机绝对路径；命中即删或改为环境变量名。

## 原型绕行

需要离开主分支做一次性探索时，在卡片里写清：探索目录（仓库外）、起始 SHA、要回答的问题、回收条件（带回什么结论或补丁）。探索结束若结论有效，回到主分支用正常流程落地。

## 收尾

打印两项：

1. 交接卡绝对路径；
2. 一段可直接粘贴到新客户端的开场提示，包含卡片路径与第一句指令。

完成判据：文件在临时目录、带 ISO 时间戳与漂移警告、只含指针不含正文复制、密钥检查通过、开场提示可直接使用。
