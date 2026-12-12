# Upstream Mirror

`upstream/` 只记录「本地技能来自哪些外部参考仓库」，用来在升级前做只读比对；它不是一个会自动覆盖本地改动的 vendoring 目录。

## 登记新上游

编辑 [sources.json](sources.json)，追加一个对象，五个键缺一不可：

```json
{
  "id": "short-id",
  "repo": "https://example.com/skills.git",
  "branch": "main",
  "sparse_path": "path/inside/repo",
  "description": "one-line provenance note"
}
```

`id` 唯一，`repo` 必须是可 clone 的 Git URL，`sparse_path` 为 `.` 表示整仓。本地 fork 同样按此登记，只需把 `repo` 指向 fork。

## 只读同步

```bash
./scripts/sync-upstream.sh --list      # 列出已登记上游
./scripts/sync-upstream.sh --check     # 离线校验 Schema
./scripts/sync-upstream.sh pstack      # 浅拉取到 upstream/.cache/pstack，打印 HEAD 与最近提交
```

脚本只写入 `upstream/.cache/`（已 gitignore），**绝不改写** `skills/`。比对后的人工取舍由维护者完成：吸收一条原则，就在本地技能里写出适配后的版本，并更新下表。

## Provenance Table

| 技能 | 层 | 上游来源 | 本地适配 |
| :--- | :--- | :--- | :--- |
| ai-principles | base | pstack principles + mattpocock writing-for-agents | 14 条原则薄路由；新增 Primary Source Phase Hygiene 与 Positive Leading Words；`<= 45` 行 |
| eng-principles | base | pstack principles + mattpocock domain-modeling / code-review | 15 条原则薄路由；新增 Deep Modules & Deletion Test、Comment & Suppression Hygiene |
| forge | core | pstack poteto-help + mattpocock workflow | 80/20 任务分流、阶段边界决策树与 18 个技能总表 |
| reframe | core | pstack reframe | 8–12 个术语必须附可核实出处；未核实直接删 |
| grill | core | mattpocock grill-with-docs + pstack in-your-own-words | 无剧透复述开场、决策树前沿逐轮提问、内联领域建模 |
| to-spec | core | mattpocock to-spec | 本地 `.scratch/` 落盘 + `<git-common-dir>/info/exclude` 幂等追加 |
| to-tickets | core | mattpocock to-tickets | tracer bullet 垂直切片 + 阻塞 DAG + 本地 issues 目录 |
| tdd | core | mattpocock tdd + pstack test-behavior-not-implementation | 红灯到绿灯单切片；四种 AI 测试反模式禁令；高风险夹具逃生口 |
| bro | core | pstack bro + mattpocock wait-what | 三节固定结构：所在步骤 / 大白话重讲 / 待拍板 |
| handoff | core | mattpocock handoff | 写入临时目录而非工作树；Context Pointer 制；密钥脱敏 |
| review | core | mattpocock code-review + pstack comment-sicko | Spec 轴与标准轴双隔离子 Agent，禁止跨轴合并重排 |
| retro | core | mattpocock retro + pstack correct / reflect | 六个月过滤门 + 七维环境审计 + 四级防呆阶梯 |
| sharpen | heavy | pstack sharpen | 四问后重写提示词，只执行改写不执行任务 |
| architect | heavy | pstack architect + mattpocock Design-It-Twice | 双草图 + 单状态主人 / 单标准路径 / 最小调用面 |
| verify-skill | heavy | pstack create-verification-skill / maintain-verification-skill | 项目本地 `verify-<app>` 生成与维护，证据必须活过清理 |
| teach | heavy | pstack teach / how / why | how 与 why 只读并行；三张递进 Mermaid 每次只加一个部件 |
| blast-radius | heavy | pstack blast-radius / interrogate | 五级证据阶梯 + 可选多模型对抗模式 |
| improve-arch | heavy | mattpocock improve-codebase-architecture | 删除测试与 locality/seam 分析，输出临时目录 HTML 报告 |
| no-prose | heavy | pstack no-prose + mattpocock writing-for-agents | 字节清单、门禁化可执行断言、三臂盲评协议 |
| sync-doc | heavy | pstack technical-writing / unslop | 只从已验证 diff 与真实运行证据合成，指标附七问元数据 |
