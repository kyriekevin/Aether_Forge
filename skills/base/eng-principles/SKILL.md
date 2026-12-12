---
name: eng-principles
description: 代码架构、类型边界、幂等并发、行为测试与对抗评审原则（pstack）。写代码、重构、自动化脚本或审 PR 时启用。
---

# 开发工程与评审原则

## 使用纪律

1. **只引真正改变决策的原则**：仅当某条原则实际改变了本次类型设计、架构分界、测试写法、脚本结构或评审结论时，点名并写明改变了什么。
2. **按需点读**：只读命中的 `references/*.md`；通用协作、破局思路、数据七问与去 AI 套话见 [ai-principles](../ai-principles/SKILL.md)。

## 15 条原则路由

| 领域 | 原则 | 触发信号 | 参考叶子 |
| :--- | :--- | :--- | :--- |
| 架构与类型 | **Foundational Thinking** | 写逻辑前定核心数据结构、主导路径与脚手架次序 | [architecture-and-types.md](references/architecture-and-types.md) |
| 架构与类型 | **Redesign from First Principles** | 接新需求时拒绝胶水补丁，按“第一天就存在”重设计 | [architecture-and-types.md](references/architecture-and-types.md) |
| 架构与类型 | **Laziness Protocol** | 评估 diff 规模、删过度抽象、收口单一决策源 | [architecture-and-types.md](references/architecture-and-types.md) |
| 架构与类型 | **Model the Domain** | 用状态机、注册表或判别联合替代散落 `if/else` 与同步布尔 | [architecture-and-types.md](references/architecture-and-types.md) |
| 架构与类型 | **Boundary Discipline** | 仅在系统 IO 边界解析校验，内部纯函数零冗余防御 | [architecture-and-types.md](references/architecture-and-types.md) |
| 架构与类型 | **Type System Discipline** | 品牌语义原语、Schema 派生类型、让非法状态不可表达 | [architecture-and-types.md](references/architecture-and-types.md) |
| 架构与类型 | **Migrate Callers Then Delete Legacy APIs** | 内部接口改版，同波迁完调用方并立即删旧 API 与旧测 | [architecture-and-types.md](references/architecture-and-types.md) |
| 架构与类型 | **Outcome-Oriented Execution** | 计划重写向终态收敛，不写一次性过渡兼容债 | [architecture-and-types.md](references/architecture-and-types.md) |
| 领域与深模块 | **Ubiquitous Language** | 新概念命名、`GLOSSARY.md` 更新、是否写 ADR | [domain-and-deep-modules.md](references/domain-and-deep-modules.md) |
| 领域与深模块 | **Deep Modules & Deletion Test** | 设计 seam、删除浅透传包装、判断适配器是否真实 | [domain-and-deep-modules.md](references/domain-and-deep-modules.md) |
| 领域与深模块 | **Comment & Suppression Hygiene** | 写注释、清理注释尸体、遇到 `@ts-ignore` 或 `# noqa` | [domain-and-deep-modules.md](references/domain-and-deep-modules.md) |
| 并发与验证 | **Separate Before Serializing Shared State** | 多执行体写同文件、同键、同状态目录前先拆独立空间 | [concurrency-and-testing.md](references/concurrency-and-testing.md) |
| 并发与验证 | **Make Operations Idempotent** | 同步脚本、迁移、恢复任务需要按现态差值收敛 | [concurrency-and-testing.md](references/concurrency-and-testing.md) |
| 并发与验证 | **Sequence Work into Verifiable Units** | 多步改造与提交编排需要步步闭环、先红后绿 | [concurrency-and-testing.md](references/concurrency-and-testing.md) |
| 并发与验证 | **Test Behavior at Agreed Seams** | 写测试、审测试、补回归，需防同义反复与假 Mock | [concurrency-and-testing.md](references/concurrency-and-testing.md) |

完成判据：每处改动都能指出它守住的 seam、被删掉的旧路径，以及证明行为的可执行检查。
