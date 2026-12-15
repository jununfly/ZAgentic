---
name: zj-strategic-discuss
description: Run the strategic-discussion method's session resume — project the live checkpoint's scene (topic, open decisions, blocker, resume kind, next action) into context from a JSON artifact. Use when the user says continue/resume a prior strategic discussion, "where was I", or wants the current OKR checkpoint scene; multiple active checkpoints require the Human to designate one.
source: zagentic
---

# zj-strategic-discuss — 战略讨论 session 投影

`okr resume` 是**唯一**把现场送进上下文的固定动作：它读一份 checkpoint JSON，投影出现场快照
（议题名 / 未决项数 / 卡点 / resume 类型 / 建议下一步）。不注入"请先跑状态"的静态提示，
不靠语义猜议题——快照由 `scripts/scene.py` 纯派生读取生成，与产物现场永远一致。

> 方法规范（人读语义权威）在 `docs/agreements/strategic-discussion-method.md`（authority-id
> `agreement.strategic-discussion-method`）。本 skill 运行时**不读 docs**；`scripts/method-sot.json`
> 是校验器配置（机读判据），不是方法 SoT。设计见 `docs/designs/zj-strategic-discuss-skill-design.md`。

## 何时用

- 用户说「继续上次讨论 / 接着之前的 OKR / 我在哪了 / resume」，且存在 `status: draft` 的产物。
- 需要一个确定性的现场快照，而不是让 Agent 用语义猜哪个议题、走到哪一步。

## 命令面

已实现三个固定入口：`okr resume`（现场投影）、`okr handoff`（执行衔接）、
`okr calibrate`（算胜校准回路）。诚实边界：`init`/`status`/`diff --since` 尚未实现，不承诺。

```bash
# $SKILL_ROOT = 本 SKILL.md 所在目录
PY="${PYTHON:-python3}"

# 现场投影：checkpoints 是 JSON 文件，内容为 checkpoint 对象数组
$PY "$SKILL_ROOT/scripts/cli_resume.py" <checkpoints.json> \
    [--now ISO-8601] [--chosen TOPIC]

# 执行衔接：从 G6 签署快照生成 zj-to-plan 的 draft Plan 骨架三文件
$PY "$SKILL_ROOT/scripts/cli_handoff.py" <signed.json> \
    --topic <slug> --out docs/plans/zj-to-plan/<slug>/ [--created YYYY-MM-DD] [--force]

# 算胜校准回路（clean-room 借鉴 zj-dp-driven §9.1 形状，运行时零耦合）
$PY "$SKILL_ROOT/scripts/cli_calibration.py" record <run.events.jsonl> \
    --type verdict --topic <slug> --verdict kept|split|regrouped [--now ISO-8601]
$PY "$SKILL_ROOT/scripts/cli_calibration.py" report <run.events.jsonl> \
    [--export-out <export.json>]
$PY "$SKILL_ROOT/scripts/cli_calibration.py" rollup <export1.json> <export2.json> ...
```

### `okr calibrate` — 算胜预判 vs 实际对账的跨 run 知识复利

PDCA 后把「算胜预判 vs 实际执行偏差」落逐 run 事件 sidecar，积累后让五事判据从拍脑袋
变有据可依（ADR 0017 / 设计页 F-5 Amendment）。铁律：

- **机制只算 readiness，永不写阈值**：`report` / `rollup` 只报 pooled 分布与逐档达档条件
  （A≥2 distinct / B≥3 且分母≥10 / C≥1 且零违规），不自行判定判据松紧。
- **`calibrated=true` 仅当 Human 签过 Target**：数据达档但 Target 未批准仍为 `false`；
  批准表初始为空是合法状态。ratified 值落 skill 自带 `references/suan-sheng-calibration.md`
  （git-tracked、随包发布），与 `calibration.py` 常量由 `ratified_drift` 锁同一 PR 移动。
- **两层存储**：逐 run 原始落 `<project>/tmp/skills-outputs/zj-strategic-discuss/calibration/<topic>/`
  （gitignored 过程区）；跨 run 只有 ratified 页存活。匿名 export 剥身份、fingerprint 去重，
  **无网络、不传输**（§5.4）。
- **clean-room**：不调用 dp-driven CLI、不共用 carrier/schema、不接受 optimizer；
  错误类型、schema 串、工具名全部自研。`scripts/calibration-config.json` 声明「度量什么」
  （metric 集合可配置），机制骨架固定且被 canary 钉死——不硬编码 metric。

### `okr handoff` — 算胜通过 → Plan 骨架

- **前置硬门禁**：signed 快照须有 `closure.all_agendas` 含 `G1-G6`、`decisions_signed_total`
  为正、快照内 decisions 全 `resolved`；不过 → `exit 2` + `E_HANDOFF_NOT_PASSED`（stderr）。
  `decisions_signed_total` 是**全程累计**签发数，不等于当前快照 decisions map 的大小。
- **落盘**：`<topic>.md`（七段、`status: draft`）+ 两个空 append-only 日志
  （`.mod.jsonl` / `.diff.jsonl`）到 `--out`。已存在文件默认跳过（幂等），`--force` 才覆盖。
- **字段**：`Context/Goals/Non-goals/Scope/Verification` 五段从 `handoff_contract` 忠实搬运；
  `Implementation Steps`/`Risks & Edge Cases` 两段留 TODO 占位——执行细节由下游 zj-to-plan 在
  Human 确认后填，本 skill 不预填、不冻结。
- **冻结权在下游**：产物恒为 `draft`；Human 在 zj-to-plan 逐行确认后才改 `frozen`。本 skill 不冻结。
- `topic` 须小写连字符命名（`E_TOPIC_INVALID`）；所有值读自 `handoff-config.json`，可注入翻转。

- `--now`：注入时钟（ISO-8601）；省略用当前 UTC。时钟源是 `decisions_log` **末条**时间，
  不是文件 mtime、不是可删快照。超出 `resume-config.json` 阈值 → `cross_day`（需 `diff --since`
  对账），阈值内 → `interrupted`（只投影）。
- `--chosen`：多活跃 checkpoint 时 Human 指认的议题名。缺它 → `exit 2`、不投影、不自动选。

### 三分支（由 scene.py 确定性判定）

| 活跃 checkpoint（`status: draft`） | 行为 |
|---|---|
| 恰 1 个 | 直接锁定并投影现场 |
| 多个 | 只枚举候选事实（议题名 / 最后活动 / 未决项数 / 卡点），须 `--chosen` 指认 |
| 0 个 | 明确报 `no_active_checkpoint`，不猜、不投影 |

## checkpoint JSON 形状

数组，每项（键名与脚本约定一致）：

```json
{
  "topic": "议题名",
  "status": "draft",
  "decisions": {"P1-a": false, "P1-b": true},
  "decisions_log": [{"at": "2026-12-15T10:00:00+00:00", "key": "P1-a", "verdict": "accepted"}],
  "current_agenda": "G2",
  "blocker": "P1"
}
```

`resume-config.json` 里的阈值 / status token / 分支码 / next_action 可由测试注入翻转，
证明代码读配置而非硬编码；生产不应改它。

## 校验

```bash
cd "$SKILL_ROOT"
python3 -m unittest discover -s tests -t .    # 74 canary（16 骨层 + 14 resume + 18 handoff + 21 校准 + 5 CLI）
```

canary 锁住：双判据两残缺态、上游未对齐禁推下游、流程层无法签发 decisions、F-12 路由闸门一致、
validator/resume/handoff 读配置（注入翻转）、三分支、时钟源=决策日志末条（mtime 触摸无效）、purity；
handoff：closure 门禁红/绿、累计 count≠快照 map size、5 段映射+2 段占位、draft 非 frozen、
topic 命名、三文件布局、幂等/force、CLI exit code；校准（21+5）：clean-room 零 import dp-driven、
专属 schema/错误码、sidecar roundtrip 与坏行 loud、payload 夹带阈值不得提升为 Target、
匿名 export 剥身份+deterministic fingerprint、fingerprint 去重、pooled 加计数不平均百分比、
缺 datum≠0、B 档 distinct×分母双条件、rollup 永不写阈值、calibrated 仅当 ratified、
ratified_drift 一致性、两层存储落位、CLI record/report/export/rollup 与 exit code。

## 边界

- **不裁决**：签 decisions / 关议程只能由 Human 做（见 `scripts/adjudication.py` 的 witness 门禁）；
  本 skill 的投影与校验都是只读。
- **不重造执行链**：`okr handoff` 只产出 draft Plan 骨架（五段搬运 + 两段占位），冻结权与
  执行期编排由 zj-to-plan / zj-dp-driven 承接；本 skill 不冻结、不预填执行细节、不建 carrier。
- **runtime closure**：`scripts/` 只读自身目录的 JSON（method-sot / resume-config / handoff-config /
  calibration-config）与调用方显式传入的文件（signed JSON / 事件 sidecar / 匿名 export）；
  无网络、无凭据、不读 `docs/`、不读 zj-dp-driven。校准逐 run 原始落过程区（gitignored），
   ratified 判据落 skill 自带参考页（git-tracked、运行时只读），二者不混放（ADR 0010）。
