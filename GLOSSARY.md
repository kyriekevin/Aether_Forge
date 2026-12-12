# GLOSSARY

本仓库的领域词汇，只给定义，不写实现。发现新概念时先在此对齐，再动代码或文档。

## Base Skill

常驻挂载、模型可自动调用的薄原则路由（`<= 45` 行），只指向按需阅读的参考叶子，不展开长篇规则。
_Avoid_: global prompt, system rules。

## Core Skill

每日使用、由用户显式调用的工作流命令（`disable-model-invocation: true`），默认挂载到活跃 harness。
_Avoid_: plugin command, workflow macro。

## Heavy Skill

低频或高仪式感的用户显式调用命令，默认不挂载，直到通过 `.enabled-heavy` 启用或被按需点读。
_Avoid_: optional plugin, archive skill。

## Profile

具名的 harness 挂载配置（`work` 与 `studio`），决定哪些技能层链接进编码 harness 与伴随 harness 目录。
_Avoid_: environment preset。

## Context Pointer

用路径、提交 SHA 或 URL 指向磁盘上的原始来源，而不是把原文复制进对话或交接便条。
_Avoid_: inline summary, copy-paste excerpt。

## Seam

公共模块接口边界：行为在此被驱动与测试，不必伸手进私有内部。
_Avoid_: internal hook, boundary（后者保留给系统 IO 边界）。

## Decision Tree Frontier

尚未关闭的设计决策中，前置选择已经落定、可以在一轮访谈里集中推进的那个子集。
_Avoid_: full questionnaire。

## Upstream Source

在 `upstream/sources.json` 中声明式登记的外部参考技能仓库，只做只读比对。
_Avoid_: vendored dependency。
