# GLOSSARY

本仓库的领域词汇，只给定义，不写实现。发现新概念时先在此对齐，再动代码或文档。

## Upstream Source

声明式登记的外部参考技能仓库，只做只读比对与生成输入。
_Avoid_: vendored dependency。

## Generated Skill

由确定性适配流程从上游生成并提交进仓库的技能目录，不手工改写生成物。
_Avoid_: fork, patched copy。

## Overlay

附加在生成技能正文末尾的极薄声明式补充段，用来说明跨上游的少量嫁接规则。
_Avoid_: patch, local override。

## Default Mount

安装脚本默认软链到已发现客户端的 11 个技能集合；`/poteto-mode` 是主入口，`/poteto-help` 是地图入口。
_Avoid_: curated pack, lite mode。

## Principle Skill

pstack 的 `principle-*` 独立技能，保留上游原文与用户调用方式，默认不挂载，避免撑开斜杠菜单。
_Avoid_: reference note, prompt fragment。

## Always-On Rule

安装到支持常驻规则目录的客户端上的托管短规则，提醒工程任务先读主技能。
_Avoid_: system prompt, global plugin。

## Context Pointer

用路径、提交 SHA 或 URL 指向磁盘上的原始来源，而不是把原文复制进对话或交接便条。
_Avoid_: inline summary, copy-paste excerpt。

## Seam

公共模块接口边界：行为在此被驱动与测试，不必伸手进私有内部。
_Avoid_: internal hook, boundary（后者保留给系统 IO 边界）。

## Decision Tree Frontier

尚未关闭的设计决策中，前置选择已经落定、可以在一轮访谈里集中推进的那个子集。
_Avoid_: full questionnaire。
