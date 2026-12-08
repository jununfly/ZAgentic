# T1 只读提案 · Source map 漂移修复 + CI 接入

> 状态：**三项裁决全部执行**：裁决 1（A 类 3 处改页落地）、裁决 2（B 类 8 处归 T7、不改页）、
> 裁决 3（CI step 已挂 `closure-lint` job 末尾）。
> ✅ **红灯已解（2026-12-08 T7）**：`ticket:8` 收口 architecture 与 metrics 两侧 `INLINE_PATH_RE`，
> B 类 8 处误报清零；新 step 实跑 76 项 exit 0（原 74 + 新增 2 项形态回归），缺陷态红→修复后绿双向验证成立。
> 关联 carrier：T1 的 `ticket:3`（修复提案，已完成）+ `ticket:4`（CI 方案，已完成）；
> `ticket:8`（T7 解析收口，已完成）+ F8 finding 已处置；执行票 `ticket:10` 已解除阻塞，可执行。
> 事实基础：2026-12-08 实跑 `VALIDATOR.source_paths()` 于本仓 `docs/**/*.md`，
> 改页前 `checked=167, unresolved=11`；改页后 `checked=167, unresolved=8`（B 类原样保留）。

## 判定口径

Source map 条目的解析基准是**页面所在目录**（#67 定下的 `base=page.parent`），不是仓库根。
11 处失败按根因分两类，处置方不同——这是本提案相对原诊断报告（笼统「11 处全改页」）的修正：

- **A 类（3 处）· 页写法错**：条目写成了仓库根相对路径，目标文件真实存在；改成页相对路径即可。
  属 T1，走 ontology L2 link-repair 提案流程。
- **B 类（8 处）· 检测器过宽**：`INLINE_PATH_RE` 把 Source map 段落里**描述性反引号符号**
  （目录名、源文件名、函数名、authority-id）当成路径去解析，目标当然不存在。
  属 T7 解析收口，**不应改页**——改页会把合法的描述文字改成链接，反而破坏文档语义。

## A 类 · 3 处改页（已按裁决 1 落地）

> 下表的「旧写法 / 新写法」均为**被改页面所在目录基准**下的相对路径，不是本提案页基准；
> 用文字描述而非可点击路径，避免过程区 prose 路径与 ontology 治理面混淆。

| # | 页面 | 旧写法（仓库根相对，失效） | 新写法（页相对，已落地） |
|---|---|---|---|
| A1 | `develop-guides-baseline-entry.md` | 两级工程技能下的 `SKILL.md`（仓库根相对） | 上溯两级到工程技能 `SKILL.md` |
| A2 | `develop-guides-baseline-entry.md` | 设计页的仓库根相对形式 | 上溯一级到设计页 |
| A3 | `human-coding-with-ai-best-practices-screening-criteria.md` | 研究技能的目录形式（仓库根相对） | 上溯三级到该技能的 `SKILL.md` |

三处目标均已实测存在（`EXISTS`），落地后实跑验证：`unresolved` 从 11 降到 8，
A 类三项清零、B 类八项原样保留等 T7——与提案预测一致。
A3 从「目录」改指 `SKILL.md`：validator 的 `target.exists()` 对目录也放行，
但 Source map 语义是「具体权威出处」，指文件更准确。

## B 类 · 8 处归 T7（裁决 2 已确认：不改页）

> 2026-12-08 裁决 2：B 类 8 处确认归 T7 解析收口，T1 不动这些页面。
> 处置方 = `ticket:8`（T7 解析收口）；T1 执行票 `ticket:10` 只负责 A 类 3 处已落地部分的收口留痕。
> 判定：这 8 处是 `INLINE_PATH_RE` 把描述性 inline code 误当路径，改页会把合法描述文字变成链接，
> 属检测器缺陷，不是文档缺陷。

| # | 页面 | 被误抓的符号 | 符号真实性质 |
|---|---|---|---|
| B1 | `docs/designs/engineering-best-practice/zj-repo-init-skill-design.md` | `.scratch/` | 描述 adapter 的目录布局术语 |
| B2 | 同上 | `domain.md` | 描述「源文件名」的 inline code |
| B3 | 同上 | `domain-docs.md` | 描述「写入目标仓库时的文件名」 |
| B4 | `docs/designs/zj-dp-driven-skill-design.md` | `build_node_ir` | 函数名 |
| B5 | 同上 | `build_rollup` | 函数名 |
| B6 | 同上 | `ratified_drift` | 函数名 |
| B7 | `docs/evidences/human-coding-with-ai-best-practices-evidence.md` | `design.human-coding-with-ai-best-practices` | authority-id |
| B8 | 同上 | `design.human-coding-with-ai-screening-criteria` | authority-id |

**T7 收口建议**（供 T7 阶段决策，不在本提案执行）：

1. `INLINE_PATH_RE` 要求候选串至少含一个 `/` 或以 `./` `../` 开头，且末段带已知文件扩展名
   （`.md` / `.py` / `.sh` / `.yml` / `.json` / `.yaml`）；纯符号名（含 `.` 的 authority-id、
   无扩展名的函数名）不再进入路径解析。
2. 或者：Source map 段落只解析 markdown link，inline code 一律不当路径——
   但这会漏掉现有合法的 inline 路径条目（如 A 类三处），需先统计 inline 路径占比再定。
3. 与 metrics 侧第二份解析实现（F8）一同收口为单一实现，架构侧为 owner，
   metrics 改 best-effort 消费者；此项受 T7 决策项「是否接受跨 skill import」约束，未答。

## CI 接入提案（ticket:4）

**目标**：让 `test_this_repository_source_maps_are_actually_resolved` 在 CI 真正跑，杜绝假绿。

**现状**（实测）：4 个 workflow 均不跑 architecture skill 内 `tests/`（74 项）；
`skill-closure-lint.yml` 的 `closure-lint` job 无条件触发（`on: push / pull_request` 无 paths），
且是 main branch protection 的 required context（实测 `["ui-contract","closure-lint"]`），
是唯一满足「required + 无 paths 过滤」条件的挂载点。

**已执行方案（裁决 3）**：在 `closure-lint` job 末尾加一步：

```yaml
      - name: Verify architecture source-map targets resolve
        run: python3 -m unittest discover -s skills/codebase-docs/zj-docs-architecture/tests -p 'test_validator.py' -v
```

理由：
- 该 job 已 `pip install -r requirements.txt`，测试是纯 stdlib，无新增依赖；
- 挂在既有 required context 上，**不需要改 branch protection**（避免 required 名单漂移）；
- 只挂 `test_validator.py`（含目标测试）而非整目录，切片小、失败定位快。

**备选方案**：新建独立 job `source-map-contract` + 加入 required contexts。
代价：需同步改 branch protection，且新 required job 若带 paths 过滤会造成无关 PR BLOCKED
（#211/#212 的坑），必须无过滤无条件触发。

**双向验证**（防假绿）：
1. ✅ 缺陷态红（已实测）：接入后本地实跑该命令 `Ran 74 tests ... FAILED (failures=1)`，
   **真实 exit code = 1**（注意管道 `| tail` 会吞掉退出码，必须用裸命令取码）；
   失败项正是 `test_this_repository_source_maps_are_actually_resolved`，B 类 8 处全部列出。
2. ✅ 修复后绿（已验证）：T7 收口 `INLINE_PATH_RE` 后，该 step 实跑 76 项 exit 0——解锁条件已满足。
3. `checked > 0` 断言不能被跳过（测试内已有 `assertGreater`），防止零命中假绿。

**红灯期间的影响**：`closure-lint` 是 required context，红灯期间所有 PR 会被 BLOCKED。
当前无 open PR（`gh pr list --state open` 为空），故无即时阻塞；但这是**已知且有意的红灯**，
不是假绿，也不是意外——reviewer 在 workflow 注释里能看到解锁条件。若需立即恢复绿，
唯一路径是 T7 收口 B 类，不是把 step 移除或改成 `|| true`。

**顺序约束变更记录**：原提案建议「等漂移修完再接 CI」。裁决 3 的明确指令是先挂，
故按指令执行，接受红灯窗口（见上方影响说明）。恢复绿的唯一路径 = T7 收口 B 类。

## 风险与未决

| 项 | 风险 | 处置 |
|---|---|---|
| A 类改页走 ontology L2 | 属 docs 治理动作，需 Human 显式请求启动（guardrail G7） | ✅ 裁决 1 已给显式授权，3 处已改；ontology 4/4 + dangling 0 ERROR 复核通过 |
| B 类归 T7 | 若 T7 决定「只做 fixture 对齐、不共享代码」，误报仍在 | ✅ 裁决 2 确认归 T7、不改页；收口方案仍由 T7 决策项定 |
| CI 接入顺序 | 先接 CI 后修漂移 → required check 红、全仓 PR 阻塞 | ✅ 裁决 3 先挂、红灯窗口已如实记录；T7 收口后已转绿（76 项 exit 0） |
| required context 变更 | 备选方案改 protection 易触发 #211 类假绿 | 推荐方案不改 protection |

## 下一步

- ✅ **裁决 1（已执行）**：A 类 3 处改页，`unresolved` 11→8。
- ✅ **裁决 2（已确认）**：B 类 8 处归 T7、不改页；处置方 `ticket:8`。
- ✅ **裁决 3（已执行）**：CI step 挂 `closure-lint` job 末尾；真实 exit 1 已实测（缺陷态红）。
- ✅ **解锁 CI（T7 已执行）**：architecture 与 metrics 两侧 `INLINE_PATH_RE` 收口为「含 `/` + 末段非空」路径形态，
  `/` 前缀与 section 深度同步对齐；B 类 8 处清零，该 step 实跑 76 项 exit 0。决策按「fixture 对齐、不共享代码」
  落地——metrics 保持零跨 skill import，靠形态回归测试锁住两边一致。
- T1 提案票 `ticket:3`/`ticket:4` 已完成；`ticket:8`（T7）已完成；`ticket:10` 已解除阻塞、待执行。
