---
name: review
description: 对当前分支 diff 做 Spec 轴与 Standards/注释洁癖轴的双隔离子 Agent 审查，两轴并排输出不合并。合入前或收到“review 一下”时使用。
disable-model-invocation: true
---

# Review — 双轴并行审查

## 1. 先固定审查对象

- 取 base：用户指定 > `origin/main` > `main`；确认 base 存在。
- 收集 `git diff --merge-base <base>`、untracked 文件与 `git log <base>..HEAD` 的提交列表。
- diff 为空（含 untracked）时停止，报告“没有可审查的改动”，不虚构范围。

## 2. 定位规格与标准

- **规格**：依次找 `.scratch/*/spec.md`、当前 ticket、`#issue`、用户给的路径。找到就读；找不到时**跳过 Spec 轴**并在输出注明，不猜测需求。
- **仓库标准**：读 `AGENTS.md`、`CODING_STANDARDS.md`、`CONTRIBUTING.md`、`GLOSSARY.md` 中实际存在的文件。

## 3. 并行两轴（各自独立只读子 Agent）

两个子 Agent 都只读、互相不可见，禁止共享结论或先入为主。

### Spec & Behavior Axis

- 规格中的需求是否全部落地？有无漏项、扩范围、行为不符？
- 测试是否同义反复（用生产公式算期望值）、Mock 是否漂移、是否只测私有实现？
- 每条发现给出 `file:line` 与规格条目对应关系。

### Standards, Smells & Comment Hygiene Axis

- **硬性标准违背**：仓库明文规定的写法、结构、命令。
- **12 条 Fowler 坏味道启发式**（只作判断项，仓库标准优先，lint 已强制的跳过）：Mysterious Name、Duplicated Code、Long Function、Long Parameter List、Shared Mutable Data、Divergent Change、Shotgun Surgery、Feature Envy、Data Clumps、Primitive Obsession、Repeated Switches、Speculative Generality。
- **Comment Sicko 审计**：复述代码的旁白、分节横幅、注释掉的代码尸体、为自家代码开脱的长注释；`@ts-ignore` / `eslint-disable` / `# noqa` 是否掩盖真 Bug。只允许 5 类注释：许可证、已核实的外部怪癖、格式化 pragma、公共 API 契约、Issue/RFC 链接。

## 4. 输出契约

严格两栏并排，**禁止跨轴合并、排序或互相加权**：

```markdown
## Spec 轴
<findings or "无规格，跳过">

## Standards & 注释洁癖轴
<findings>
```

每条发现写：位置、问题、证据、建议改法。无发现时明确写“无发现”，零问题也是合法结论。

完成判据：审查对象与 base 已写明；两轴由独立只读子 Agent 完成；输出保持两栏；每条发现带位置与证据。
