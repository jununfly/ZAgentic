---
name: zj-strategic-discuss
description: Run the strategic-discussion method's session resume — project the live checkpoint's scene (topic, open decisions, blocker, resume kind, next action) into context from a JSON artifact. Use when the user says continue/resume a prior strategic discussion, "where was I", or wants the current OKR checkpoint scene; multiple active checkpoints require the Human to designate one.
source: zagentic
---

# zj-strategic-discuss — 战略讨论 session 投影

`okr resume` 是**唯一**把现场送进上下文的固定动作：它读一份 checkpoint JSON，投影出现场快照
（议题名 / 未决项数 / 卡点 / resume 类型 / 建议下一步）。不注入"请先跑状态"的静态提示，
不靠语义猜议题——快照由 `scripts/scene.py` 纯派生读取生成，与产物现场永远一致。

> 方法规范（人读语义权威）在 `docs/prds/strategic-discussion-method.md`（authority-id
> `agreement.strategic-discussion-method`）。本 skill 运行时**不读 docs**；`scripts/method-sot.json`
> 是校验器配置（机读判据），不是方法 SoT。设计见 `docs/designs/zj-strategic-discuss-skill-design.md`。

## 何时用

- 用户说「继续上次讨论 / 接着之前的 OKR / 我在哪了 / resume」，且存在 `status: draft` 的产物。
- 需要一个确定性的现场快照，而不是让 Agent 用语义猜哪个议题、走到哪一步。

## 命令面

仅实现 `okr resume`（诚实边界；`init`/`status`/`diff --since` 尚未实现，不承诺）。

```bash
# $SKILL_ROOT = 本 SKILL.md 所在目录
PY="${PYTHON:-python3}"

# 现场投影（唯一入口）：checkpoints 是 JSON 文件，内容为 checkpoint 对象数组
$PY "$SKILL_ROOT/scripts/cli_resume.py" <checkpoints.json> \
    [--now ISO-8601] [--chosen TOPIC]
```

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
python3 -m unittest discover -s tests -t .    # 30 canary（16 骨层 + 14 resume）
```

canary 锁住：双判据两残缺态、上游未对齐禁推下游、流程层无法签发 decisions、F-12 路由闸门一致、
validator/resume 读配置（注入翻转）、三分支、时钟源=决策日志末条（mtime 触摸无效）、purity。

## 边界

- **不裁决**：签 decisions / 关议程只能由 Human 做（见 `scripts/adjudication.py` 的 witness 门禁）；
  本 skill 的投影与校验都是只读。
- **不重造执行链**：算胜通过后的 Plan 冻结与执行期编排由 zj-to-plan / zj-dp-driven 承接，
  本 skill 只到讨论期的现场投影与判据校验为止。
- **runtime closure**：`scripts/` 只读自身目录的两个 JSON；无网络、无凭据、不读 `docs/`。
