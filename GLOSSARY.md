# GLOSSARY

本仓库的领域词汇，只给定义，不写实现。发现新概念时先在此对齐，再动代码或文档。

## Local Skill

`skills/local/forge/` 下唯一的本地自动触发薄路由，指向原则原文索引与 Playbook 目录，本身不重写上游内容。
_Avoid_: built-in plugin, system prompt。

## Upstream Skill

`skills/mattpocock/` 与 `skills/pstack/` 下由适配脚本生成的顶层技能，原文无损保留，或仅做确定性的跨客户端中立化。
_Avoid_: vendored fork, manual rewrite。

## Adaptation Manifest

`upstream/manifest.json`，声明上游来源、迁入目录、跳过列表、改名、原则导入目标与输出根目录。
_Avoid_: sync config, build script。

## Adaptation Lock

`upstream/adapt.lock.json`，记录全部生成文件的路径、权限与内容哈希，供无缓存环境离线校验漂移。
_Avoid_: checksum cache, snapshot。

## Principle Reference

`skills/local/forge/references/principles/principle-*.md` 下的 24 条上游原则英文原文与 `INDEX.md`，不注册为顶层技能。
_Avoid_: principle plugin, hidden skill。

## Playbook

`skills/pstack/poteto-mode/playbooks/*.md` 的场景化步骤卡，由 `/forge` 与 `PLAYBOOKS.md` 按场景路由。
_Avoid_: workflow macro, recipe template。

## Curated Mount

默认挂载到各 harness 的 12 个顶层技能（5 个自动触发 + 7 个手动调用），其余由 `--enable` / `--disable` / `--all` 持久化控制。
_Avoid_: heavy layer, preset。

## Harness

读取技能目录的编码或伴随客户端，例如 Claude Code、Codex、Cursor、Antigravity/Gemini；安装脚本按已发现目录统一挂载同一套选择。
_Avoid_: IDE preset, platform profile。

## Context Pointer

用路径、提交 SHA 或 URL 指向磁盘上的原始来源，而不是把原文复制进对话或交接便条。
_Avoid_: inline summary, copy-paste excerpt。

## Seam

公共模块接口边界：行为在此被驱动与测试，不必伸手进私有内部。
_Avoid_: internal hook, boundary（后者保留给系统 IO 边界）。

## Upstream Source

声明式登记的外部参考技能仓库，只做只读同步与确定性适配输入。
_Avoid_: vendored dependency。
