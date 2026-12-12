---
name: to-tickets
description: 把规格切成可独立验证的 tracer bullet 垂直票与阻塞 DAG，落盘到 .scratch/。规格已定、准备分多轮实施时使用。
disable-model-invocation: true
---

# To Tickets — 规格到垂直票

## 1. 取材与前置检查

读 `.scratch/<feature-slug>/spec.md`、相关 ticket 与代码。先找**预重构票**：实施前必须先清理的旧结构、死代码或缺失门禁。存在时把它排为第 1 张票，并说明不先做会在哪一步卡住。

## 2. 切 tracer bullet 垂直片

每张票必须满足：

- **端到端贯穿所有相关层**，而不是只改一层；
- **可独立验证**：有自己的可执行检查或真实运行证据；
- **适配 1 个新上下文窗口**：一张票读完规格与票面即可开工，不需要携带上一张票的推理。

票与票之间用 `Blocked by` 建立 DAG。没有前置依赖的票可并行；依赖未关闭的票不得开工。

## 3. 宽机械重构专用序列

只有当改动是大范围、机械、可批量替换时（重命名 API、迁移字段、换序列化格式），按 **Expand -> Batched Migrate -> Contract** 切票：

1. Expand：新旧结构并存，新路径可用；
2. Batched Migrate：按批次迁调用方，每批独立过检；
3. Contract：删除旧路径与旧测试。

普通功能切片不套这个序列，避免为了形式引入过渡兼容代码。

## 4. 先对齐粒度再落盘

落盘前向用户确认两件事：票的粒度（是否某张太肥、该拆）与阻塞边（某张是否其实可以并行）。用户确认后再写文件。

## 5. 落盘格式

默认路径 `.scratch/<feature-slug>/issues/<NN>-<slug>.md`：

```markdown
# <NN> — <Ticket Title>

## What to build
## Blocked by
- <NN-slug> 或 None

Status: ready

## Acceptance criteria
- [ ] 可勾选的、可观测的条件
```

- 确保 `.scratch/` 已在 `$(git rev-parse --git-common-dir)/info/exclude` 中（幂等追加，不改 tracked `.gitignore`）。
- 只有用户明确要求时才写入远程 issue tracker。
- 收尾提示：每张票开始前 `/clear`，让实现只携带该票内容。

完成判据：每张票都是垂直切片、含 `Blocked by` 与可勾选验收项；DAG 无环；`.scratch/` 已排除；用户已确认粒度与依赖。
