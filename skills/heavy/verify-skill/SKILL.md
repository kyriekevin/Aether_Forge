---
name: verify-skill
description: 为仓库生成或维护项目本地的 verify-<app> 技能，脚本化驱动真实应用并留存证据。仓库缺少可重复的端到端验证方式时使用。
disable-model-invocation: true
---

# Verify Skill — 生成与维护项目验证技能

两个模式：`init` 生成，`maintain` 维护。目标读者是冷启动的 Agent，不是人。

## init

### 1. 采访仓库，不采访用户

从代码与文档回答，只有无法观察时才问用户：

- **Surface**：用户真正触碰什么——Web UI、CLI/TUI、桌面应用、API、库？多入口时选主入口。
- **Run**：本地启动命令（package script、Makefile、README quickstart）、端口、环境变量、种子数据、鉴权。
- **Drive**：怎么程序化交互——优先仓库已有的是 Playwright/Cypress spec、expect 脚本、PTY 辅助、可 curl 的端点，再考虑通用方案。
- **Observe**：证据形态——截图、终端 transcript、响应体、日志、退出码、数据库状态。
- **Isolate**：两个实例能否并存（端口、数据目录、profile）？不能就写进技能：拒绝双开共享实例。

仓库当前起不来时先修好或精确报告，再生成技能；对着坏底座写出的步骤会教错。

### 2. 生成技能

在项目选定的 harness 技能目录写 `verify-<app>/SKILL.md`，frontmatter 的 `name: verify-<app>` 与 `description` 写清应用、入口与何时使用。正文六节：

- **Launch**：精确启动命令、就绪信号（日志行、提示符）、从空数据目录到可用的迁移与种子步骤、teardown。
- **Doctor**：一条只读检查，回答“这个实例值得驱动吗”——进程、版本、端口归属、鉴权。
- **Drive**：真实选择器或命令，优先稳定句柄（ARIA label、data 属性、提示符、路由），不用坐标。
- **Evidence**：截什么、放哪里；必须走真实用户路径，捕获动作与结果状态，并核对副作用（文件、行、消息）。
- **Cleanup**：只杀自己启动的进程，不按进程名杀；清理实例与 scratch，**证据必须活过清理**。
- **Helpers**：随技能发布的脚本必须可执行，调用方式写在正文。

### 3. 种子功能地图

写 `features/README.md` 索引 + 3–5 张功能卡。每卡四节：`Sub-features`、`How to get to it (user POV)`、`Driving it with <harness>`、`Gotchas`。种子数据缺前置条件时让旅程失败并写进 Gotchas，绝不削弱旅程求通过。

### 4. 交付前实跑一遍

Launch -> Doctor -> Drive 一个功能 -> 取证据 -> Cleanup，然后确认证据仍在指定位置。清理吃掉证据即判失败。没跑过的生成结果只是草稿。

## maintain

1. **来源波**：每个功能派一个只读子 Agent，核对功能卡与实际代码/路由/命令。
2. **串行实时复核**：主控者按索引逐功能实跑，持有三条不变量：证据存在、路径可驱动、副作用正确。
3. **严格三分诊断**：每处偏差只归入 **doc drift**（文档过期）、**harness gap**（驱动能力缺失）或 **product regression**（产品回归），不混写。
4. **报告**：逐功能给 `clean / changed / blocked`；`changed` 附更新后的卡，`blocked` 附阻塞证据。

完成判据：init 有可执行技能文件、功能地图与一次完整实跑及幸存证据；maintain 每个功能都有三态结论与证据。
