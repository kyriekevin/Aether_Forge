---
name: improve-arch
description: 用删除测试与 seam/locality 分析盘点架构，产出可视图报告与首选建议。感觉代码越改越绕、想找结构性改进时使用。
disable-model-invocation: true
---

# Improve Arch — 架构改进图报告

## 1. 用热点定范围（YAGNI）

读最近 `git log --oneline -30` 与变更频率，挑 1–3 个真实热点模块。没有近期改动、也没有具体痛点的模块不碰；不为“以后可能”做架构改造。

读 `GLOSSARY.md` 与 `docs/adr/`，确保报告使用仓库既有领域词，不另造术语。

## 2. 派独立探索者

派一个全新的只读子 Agent，给它文件范围与下面两把尺子，不给你的结论：

- **Deletion Test**：删掉这个模块/函数后，调用方把逻辑原地展开是否总行数不变、概念不变？是则它是浅透传，候选删除。
- **Locality / Seam**：改一个行为要读多少文件？公共 seam 是否过浅、过多？调用方的 leverage 是否被包装层吃掉？

要求它返回：候选清单（位置、现状、删除或合并后的形状、影响面）。

## 3. 生成 HTML 报告

写 `${TMPDIR:-/tmp}/architecture-review-<timestamp>.html`，单文件自包含：

- Tailwind CDN + Mermaid CDN；
- **before / after 卡片**：每个候选一组，左边现状结构图，右边改进后结构图；
- 徽章：影响面大小、改动成本、证据等级；
- 顶部 **Top Recommendation**：一句推荐 + 为什么现在做；
- 每张卡片写清删除测试结论与 seam 变化。

图中节点用真实模块名，数据来自代码，不虚构。

## 4. 交付

- 交互环境自动在浏览器打开；否则打印路径。
- 逐条列出候选，请用户选一个。
- 用户选中后提议 `/grill`：把该候选当成需求，走决策树前沿确认边界，再进入实施。

完成判据：报告文件存在且可打开；每个候选有 before/after 图与删除测试证据；已给出唯一 Top Recommendation 并邀请选择。
