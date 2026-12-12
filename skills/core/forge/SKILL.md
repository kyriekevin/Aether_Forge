---
name: forge
description: 任务分流与阶段边界定位。非琐碎任务先经 /forge 判断走捷径还是完整三阶段，再决定 Continue / clear / handoff / subagent / compact。
disable-model-invocation: true
---

# Forge — Router & Phase-Boundary Compass

`/forge` 只做两件事：给任务选路径，给当前阶段选边界动作。不要在路由阶段写代码。

跨层引用前先解析本技能目录的物理路径（挂载软链指向目录，不是 `SKILL.md` 文件）：

```bash
SKILL_DIR="$(cd -P "$(dirname "<本技能 SKILL.md 的实际路径>")" && pwd -P)"
```

仓库内即为 `$SKILL_DIR/../../base/<name>/SKILL.md`；扁平挂载目录下同一层可读 `$SKILL_DIR/../<name>/SKILL.md`。

## 1. 80/20 任务分流

- **80% 小且清晰的任务**：跳过规划文档，直接按工程原则 `skills/base/eng-principles/SKILL.md`（上段解析后为 `$SKILL_DIR/../../base/eng-principles/SKILL.md`；必要时加 `ai-principles`）+ `/tdd` + `/review` 走完。典型信号：单文件或少数文件、验收口述即可、无跨模块决策。
- **20% 复杂或陌生的任务**：走完整三阶段。
  - **Stage 1 需求设计**：`/reframe` -> `/grill` -> `/to-spec` -> `/to-tickets`。
  - **Stage 2 计划实施**：`/tdd`，卡住或跑偏时 `/bro`，跨会话或跨模型时 `/handoff`。
  - **Stage 3 复盘审核与同步**：`/review` -> `/retro`。

分流判据：改动是否触及核心数据结构、公共 seam、跨层契约或不可逆外部动作。任一为是，进 20%。拿不准时先 `/grill` 而不是先写代码。

## 2. 阶段边界决策树（5 步）

1. **Continue**：同一阶段、一手推理仍在当前窗口内、上下文未满——继续，不打断。
2. **/clear**：进入一个独立 tracer bullet 票，且当前票所需规格与约束已经写进文件——清空后重读该票，不携带上一票的推理残留。
3. **/handoff**：需要换 harness、换模型、换机器，或要绕路做原型——写交接卡到临时目录，带指针与未记录决策。
4. **Subagent**：需要大范围读、长日志、批量搜索或独立审查——派只读子 Agent 返回指针与摘要，主窗口不吞原始载荷。
5. **targeted /compact**：阶段已结束、只需保留结论与指针，且没有更干净的边界动作——定向压缩，并接受摘要是有损二手来源。

禁止顺序：先 compact 再继续一手推理；这会让后续判断建立在摘要上。

## 3. Core 技能总表（10）

| 命令 | 用途 |
| :--- | :--- |
| [forge](SKILL.md) | 本路由器：分流与阶段边界 |
| [reframe](../reframe/SKILL.md) | 把模糊需求对齐到行业精确术语 |
| [grill](../grill/SKILL.md) | 按决策树前沿逐轮提问，内联领域建模 |
| [to-spec](../to-spec/SKILL.md) | 将已对齐的对话合成为规格 |
| [to-tickets](../to-tickets/SKILL.md) | 切垂直 tracer bullet 票与阻塞 DAG |
| [tdd](../tdd/SKILL.md) | 先红后绿的单切片垂直循环 |
| [bro](../bro/SKILL.md) | 跑偏或堆黑话时的三节大白话刹车 |
| [handoff](../handoff/SKILL.md) | 跨 harness / 跨模型交接卡 |
| [review](../review/SKILL.md) | Spec 轴与标准轴并行审查 |
| [retro](../retro/SKILL.md) | 会话复盘与四级防呆加固 |

## 4. Heavy 技能总表（8，默认不挂载）

| 命令 | 用途 |
| :--- | :--- |
| [sharpen](../../heavy/sharpen/SKILL.md) | 需求做深不做大，重写提示词 |
| [architect](../../heavy/architect/SKILL.md) | 双草图选型与单状态主人 |
| [verify-skill](../../heavy/verify-skill/SKILL.md) | 生成或维护项目级验证技能 |
| [teach](../../heavy/teach/SKILL.md) | 并行 how/why 后平实讲解 |
| [blast-radius](../../heavy/blast-radius/SKILL.md) | 穿透 grep 的影响面证据阶梯 |
| [improve-arch](../../heavy/improve-arch/SKILL.md) | 删除测试驱动的架构报告 |
| [no-prose](../../heavy/no-prose/SKILL.md) | 面向 Agent 文档的减法与门禁化 |
| [sync-doc](../../heavy/sync-doc/SKILL.md) | 从已验证证据写外部同步文档 |

下表链接按仓库相对路径书写；扁平挂载目录下改用 `$SKILL_DIR/../<name>/SKILL.md`（两者都先按下一节解析 `$SKILL_DIR`）。

## 5. 动态定位 heavy

heavy 未挂载时按真实目录点读。**不要对 `SKILL.md` 直接 `readlink`**：安装脚本软链的是技能父目录，`readlink SKILL.md` 会返回 1。先解析目录物理路径：

```bash
SKILL_DIR="$(cd -P "$(dirname "<本技能 SKILL.md 的实际路径>")" && pwd -P)"
```

再访问 `$SKILL_DIR/../../heavy/<name>/SKILL.md`（仓库内即 `skills/heavy/<name>/SKILL.md`，例如 `skills/heavy/architect/SKILL.md`）。需要长期出现在 `/` 菜单时，在仓库根目录运行 `./scripts/install.sh --enable <name>`。

完成判据：输出一句路径选择（80% 或 20% 及理由）与一个边界动作（Continue / clear / handoff / subagent / compact），不开始实现。
