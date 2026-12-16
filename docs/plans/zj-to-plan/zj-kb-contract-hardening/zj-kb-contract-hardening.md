---
doc-kind: plan
authority-id: plan.zj-kb-contract-hardening
status: frozen
created: 2026-12-16
---

# zj-knowledge-bundle 契约收紧（#3–#6）· Work Contract（冻结 Plan）

> 本 Plan 由 `/zj-to-plan` 汇总 2026-12-16 `/zj-grilling` 裁决树生成，Human 已逐项确认
> （Q1–Q10 全 A，标准版本明确为 GB/T 39470-2020 / ISO/PAS 19450:2015），**已冻结**。
> 执行期对验收标准的修正走 `<topic>.mod.jsonl`，不得原地改写本文；执行偏差走
> `<topic>.diff.jsonl`。来源设计树的稳定 ID：`design.knowledge-bundle-skill`。
> 本 Plan 承接已完成的 #1/#2 修复（x-zj-opm.id 校验 + 缓存去 tier/freshness 列，未 commit）。

## Context / Background

- 稳定 ID：`okr-planning.raw-to-bundle` 的下游契约收紧（承 B 路线 closeout 后的审查结论）。
- 现状：公共 skill `skills/productivity/zj-knowledge-bundle/` 已发布，四刀 + B 路线五脚本齐备，
  68 tests 全绿（#1/#2 修复后）；但 2026-12-16 只读审查发现 #3–#6 四处**契约与实现落差**，
  测试全绿掩盖了它们（假绿）。
- 四处落差：#3 freshness 只验格式不算时间；#4 派生渲染与 opm-contract 映射表脱节（stub）；
  #5 verify 被 S1 加料强制 experiment.yaml；#6 V3 可追溯性在安装态必失败（证据不随 skill 发布）。
- 裁决树（本 Plan 的 Why/What 来源）：#3 墙钟 freshness；#4 映射表权威补全渲染；#5 门槛退回 B-route；
  #6 provenance manifest 随 skill 发布；结构边补四类并按 OPL 语义序定向；audit 保持字节比对唯一权威。
- **标准基线**：GB/T 39470-2020《自动化系统与集成 对象过程方法》（等同采用 ISO/PAS 19450:2015，
  Human 2026-12-16 明确 follow，非 ISO 19450:2024）。结构关联按此标准为四类。
- 约束：design §7.2 现写"无剩余开放问题"，推翻裁决须在 §7.1 增补（新裁决 #21 起）；design §1.4
  口径冻结表是单一定义源，改口径先改该表；design §5.2 模板变更须 bump `schema_version` 并重建全部
  派生文本；ADR 0010 落点；skill runtime closure（运行时只读自身 + `--repo-root` 参数）。

## Goals

每个目标可验证，不含"改进/更好"类模糊词：

1. **G1（#3）** `freshness()` 对"2024-01-01 生成 + `stale_after: 30d`"在注入 now=2026-12 时返回
   `not-fresh`；对不可解析值返回 `not-fresh`；对缺/空值返回 `fresh`；`verify` 输出含墙钟判定结果。
2. **G2（#4）** `render_derived()` 对 object 产 `["id"]`、process 产 `("id")`；边按映射表出 label；
   OPD 按 opd_id 出 subgraph；OPL 主语方向正确（`<process> consumes <object>`）；
   opm-contract 的四类结构连接各有 OPL 模板且可被 audit 接受；`audit` 对派生块字节比对能捕获手改。
3. **G3（#5）** 缺 `experiment.yaml` 的 bundle：`verify` exit 0；`provider.load_provider_input` 仍报
   `E_PROVIDER_INPUT`；SKILL.md 四动作表与 design §2.3 口径一致（verify 输入不含 experiment）。
4. **G4（#6）** 干净安装态（无 gitignored signed snapshots）`validate_traceability(strict=True)` 对 seed
   规则通过；篡改任一 `signed_by` 或 sha256 → `E_UNTRACEABLE`；manifest 随 skill 发布、含
   `key+status+signed_by+signed_at+sha256`。

## Non-goals

硬刹车，防止越界：

- 不做 OPM 可视化渲染器（不出图片/PNG），只产出 Mermaid 文本源与 OPL 段落。
- 不改四刀 exit code 码表（design 裁决 #20 保持不变）：0/1/2 语义不动，`audit` 仍是 ERROR 唯一 owner。
- 不改 sqlite 缓存策略（#2 已把 tier/freshness 从缓存列移除，本 Plan 不再触碰缓存 schema）。
- 不随 skill 发布全量 signed snapshots（bundle-contract 明写 "raw snapshots do not ship"）——只发 manifest。
- 不把 `experiment.yaml` 门槛移到 `curate`/`audit`；`audit` 不因缺该文件报错。
- 不引入第二套 audit 派生校验器（不加独立正则解析器）——字节比对 `render_derived` 是唯一权威。
- 不把结构边塞进 `EDGE_DIRECTION` 的 kind 对校验；结构边在 audit 特判为"两端均为 object"。
- 不改公共 bucket 计数（productivity 仍 14），不动三个不可删 golden 夹具。
- 不触碰 design §7.1 已裁决 #1–#20 的结论本身——只增补新裁决，不推翻旧判决（除非口径表 §1.4 明确改并说明推翻条件）。
- 不 commit / 不 push / 不做三副本同步（由 Human 显式触发）。

## Scope / Impacted Files

公共 skill 短生命周期执行 Plan，使用精确路径（closeout 后清理过程材料，无 stale 风险）：

- `skills/productivity/zj-knowledge-bundle/scripts/_core.py` — `freshness()`、`render_derived()`、
  `audit_bundle()` 结构边分支、`tree_digest`（若 schema bump 影响派生重建）。
- `skills/productivity/zj-knowledge-bundle/scripts/verify.py` — 移除 S1 experiment 门槛。
- `skills/productivity/zj-knowledge-bundle/scripts/harness_rules.py` — `validate_traceability` 改读 manifest；
  保留 `seed_rules()`；`SEED_RULES` 的 `source` 字段形态可能调整以带签名锚点。
- `scripts/gen_provenance.py`（仓库根，dev 工具、不随 skill 发布）— 读 gitignored signed snapshots →
  写 `skills/productivity/zj-knowledge-bundle/references/provenance.json`（生成物入 git、随 skill 发布）。
- `skills/productivity/zj-knowledge-bundle/references/provenance.json` — 新增 manifest 成品。
- `skills/productivity/zj-knowledge-bundle/references/opm-contract.md` — OPD→Mermaid 映射（process `()`、
  边 label、subgraph、state note）、四类结构连接 OPL 模板、schema_version bump 说明。
- `skills/productivity/zj-knowledge-bundle/references/bundle-contract.md` — freshness 墙钟语义、
  experiment 声明段改为"provider/e2e 要求，verify 不要求"、manifest 契约段。
- `skills/productivity/zj-knowledge-bundle/SKILL.md` — 四动作表 verify 输入口径、派生渲染说明、manifest 提及。
- `docs/designs/zj-knowledge-bundle/design.md` — §1.4 口径表（freshness、schema_version、派生渲染、
  结构连接）、§7.1 增补裁决 #21 起、§7.2 改写、§8 实现回灌、§6 证据（补 GB/T 39470-2020 标准版本）。
- `skills/productivity/zj-knowledge-bundle/tests/` — 改 `test_experiment_declaration.py`（#5）、
  `test_harness_rules.py`（#6 去掉 skipTest、加篡改用例）、新增 `test_freshness.py`（#3）、
  `test_render_mapping.py`（#4）；`_fixture.py` 可能增 now 注入钩子。
- `docs/README.md` / `docs/ontology/model.json` — 若新增 reference 页（provenance 说明）需登记；
  ontology 派生图重跑（graph.json gitignored）。
- `ZJ-CONTEXT.md` — 若引入新术语（如 provenance manifest / 结构关联四类）补词条。

## Implementation Steps

原子步骤，每步自带验证；分五个切片按依赖排序（#5 → #3 → #6 → #4 → design 治理收口；
#4 最大且依赖 schema bump；切片 5 是 closeout 前置，统一收口裁决与 §8 回灌）。
复核合并记录（2026-12-16 冻结后执行前修订，直接改正文不写 mod log）：R1 删 load_experiment 死代码、
R2 schema bump 语义定案、R3 生成器发布边界、R4/R8 design 治理收口切片、R5 结构边枚举说明、
R6 now 注入口、R7 缓存 meta 同步。

### 切片 1 — #5 门槛退回 B-route

- [ ] S1.1 红测：新建测试断言"缺 experiment.yaml 的 standard bundle → verify exit 0"，实现前 FAIL。
      验证：`cd .../tests && anaconda3 python3 -m unittest test_experiment_declaration` 见红。
- [ ] S1.2 改 `verify.py`：移除 `load_experiment` 调用与 `exp_state != ok → return 2` 分支。
      注（R1 事实修正）：`load_experiment` 全仓仅 verify.py 调用；provider/e2e 用的是 `provider.py`
      独立的 `load_provider_input`（自带 experiment.yaml 校验）。移除 verify 调用后该函数无调用者，
      一并删除 `_core.load_experiment`（不留死代码）。G3 不受影响——provider 侧门槛仍在。
      验证：`verify` 对缺 declaration 的 bundle exit 0，stdout 无 `experiment: missing`；
      grep 确认 `load_experiment` 无残留引用；provider 缺 declaration 仍 E_PROVIDER_INPUT。
- [ ] S1.3 改 `bundle-contract.md` §Experiment declaration 与 `SKILL.md` 四动作表 / design §2.3：
      verify 输入不含 experiment；declaration 仅 provider/e2e 强制。
      验证：grep 契约页无"verify requires the file"字样。
- [ ] S1.4 重写 `test_experiment_declaration.py`：test_01/02 改为断言 verify 不因缺 declaration 失败；
      补一条 provider 侧仍 E_PROVIDER_INPUT 的断言。验证：该测试文件全绿，全套 68+ 全绿。
- [ ] S1.5 design §7.1 增补裁决 #21（verify 门槛归属）+ §7.2 更新。验证：design 页 frontmatter 与裁决表一致。

### 切片 2 — #3 墙钟 freshness

- [ ] S2.1 红测：新建 `test_freshness.py`，注入 now=2026-12，断言 2024 生成 + 30d → `not-fresh`、
      不可解析 → `not-fresh`、缺/空 → `fresh`。实现前 FAIL。
- [ ] S2.2 改 `_core.freshness(fm, now=None)`：`generated.at + parse_duration(stale_after)` vs now；
      now 缺省取系统时钟，测试可注入；保留不可解析→not-fresh、缺/空→fresh。
      验证：S2.1 红测转绿。
- [ ] S2.2b 定 now 注入口（R6）：S2.1 红测直接调 `freshness(fm, now=fixed)` 内部函数——为本切片放宽
      fixture"只驱动 CLI seam"原则（墙钟判定无法靠 CLI 输入确定 now，属合理的测试 seam 例外），
      **不新增 `--now` CLI flag**（避免契约面扩张、不进 SKILL.md 四动作表）。在 `_fixture.py` 或
      `test_freshness.py` 注明该例外理由。验证：测试不依赖真实时钟、无 flaky。
- [ ] S2.3 `verify.py` 输出墙钟判定（当前 freshness 已逐 entry 打印，verify 走 now 缺省=系统时钟）。
      验证：verify 对注入场景之外的普通 bundle 正常输出 fresh/not-fresh，不报错。
- [ ] S2.4 design §1.4 口径表 freshness 行 + §3.4 + §7.1 增补裁决 #22（freshness 墙钟化，
      锚点 generated.at）；bundle-contract freshness 段同步。
      验证：design 口径表与契约页逐字段一致。
- [ ] S2.5 `rebuild_cache` 不重新引入 tier/freshness 列（回归守卫）。验证：test_audit_contract.CacheAuthority 仍绿。

### 切片 3 — #6 provenance manifest

- [ ] S3.1 定 manifest schema：`references/provenance.json` 每条 `{key, status, signed_by, signed_at, sha256}`，
      schema_version 固定；设计文档 §7.1 增补裁决 #23（manifest 随 skill 发布 + Human 签名门禁）。
      发布边界（R3）：manifest 是**构建期一次性生成、入 git、随 skill 发布**的成品；`gen_provenance.py`
      是**仓库侧 dev 工具，不随 skill 发布**——放在仓库根 `scripts/` 下，**不放进 skill 的 scripts/**
      （避免 closure-lint 把读 `../tmp/` 的路径当 skill escape）。运行时 skill 只读 `references/provenance.json`。
- [ ] S3.2 新增仓库根 `scripts/gen_provenance.py`：读
      `tmp/skills-outputs/zj-strategic-discuss/slice3/*_signed.json`，计算每条 decision 的 sha256，
      写 skill 内 `references/provenance.json`（成品提交进 git）。
      验证：生成器可重复运行，产出 byte-equal（canary：改一个 snapshot 值 → sha256 变）；
      `check-skill-runtime-closure.py` 对 skill 0 ERROR/0 WARN（generator 在 skill 外、不触发）。
- [ ] S3.3 改 `harness_rules.validate_traceability`：strict 模式读 manifest（skill 内），校验每条
      `status == resolved` 且 `signed_by` 非空 且 sha256 匹配；缺 manifest → `E_UNTRACEABLE`。
      验证：干净安装态（临时目录无 snapshots）strict 通过；不再 skipTest。
- [ ] S3.4 重写 `test_harness_rules.py`：test_07 去掉 skipTest，改为对 skill 内 manifest 校验；
      补"篡改 signed_by → E_UNTRACEABLE"与"篡改 sha256 → E_UNTRACEABLE"用例。
      验证：test_harness_rules 全绿；全套绿。
- [ ] S3.5 bundle-contract 增 manifest 契约段（权威：本 Plan S3 + design 裁决 #23）。

### 切片 4 — #4 + 结构边（最大）

- [ ] S4.1 红测：新建 `test_render_mapping.py`，断言 object→`["id"]`、process→`("id")`、边 label、
      OPD subgraph、state note、OPL 主语方向、四类结构连接模板。实现前 FAIL。
- [ ] S4.2 改 `_core.render_derived()`：按 opm-contract 映射表补全 Mermaid（节点形状、边 label、
      subgraph keyed by opd_id、state note）与 OPL 句法（主语方向修正 + 四类结构连接句子）。
      验证：S4.1 红测转绿。
- [ ] S4.3 改 `_core.audit_bundle()` 结构边分支：新增四类 type 识别，特判"两端均为 object"，
      不进 `EDGE_DIRECTION` 的 kind 对校验；保留 from_state/to_state 仅 effect 的规则。
      字段登记澄清（R5）：四类结构 type 是**自由字段 `type` 的枚举扩展，非新增持久化字段名**，
      按 §1.4 元规则不进 `persisted_fields` 白名单（白名单仍是 16 字段）；但需同步扩展 `EDGE_TYPES`
      集合（`_core.py:258`）与 opm-contract type 表，不引起白名单漂移 ERROR。
      验证：四类结构边各建一条，audit exit 0 + checked 计数正确；错误方向/端点 audit exit 1；
      test_bundle_contract.test_26（白名单一致性）仍绿。
- [ ] S4.4 opm-contract 映射表落地四类结构连接 OPL 模板（含 `classification-instantiation`：
      `<instance> is an instance of <class>.`），并声明标准基线 GB/T 39470-2020。
      验证：契约页模板与 render_derived 输出逐条一致（字节比对 canary）。
- [ ] S4.5 **schema_version bump 1 → 2**（R2 语义定案）：核实 `render_derived`/`curate` 当前**完全不读**
      schema_version（grep 仅 config 加载与 cache meta 用），故**不引入版本分派逻辑**——保持简单。
      bump 的语义 = 外部 bundle 配置 `.zj-knowledge-bundle.json` 的字段值由 Human 提升（1→2），
      作为"模板契约版本"的**外部标记**；能力协商靠人读契约页，不靠代码分支。执行：提升 fixture
      默认 schema_version=2；curate 重跑所有含 x-zj-opm 的 entry 重建派生文本；缓存 meta 同步
      （`rebuild_index` 把新值写入 meta，R7）。design §7.1 增补裁决说明"schema_version 是外部配置
      标记、非渲染开关"，不动裁决 #11（权威归属不变）。
      验证：bump 后 `verify` 输出 schema_version: 2；派生块重建且 audit 0；缓存 meta schema_version=2；
      test_22 语义适配；grep 确认 render_derived 仍不读 schema_version（无隐式版本分派）。
- [ ] S4.6 audit 强度回归守卫：确认 `audit_bundle` 的派生块校验仍是"== render_derived 输出"字节比对，
      无第二套正则解析器被引入。验证：grep audit 路径无独立 mermaid 解析正则（OPL_LINE_RE 仅用于
      派生块外手改检测，保留）。
- [ ] S4.7 design §1.4 口径表 #4 相关行（派生渲染、schema_version 标记、结构连接）同步 +
      SKILL.md 派生说明同步。§7.1 裁决 #24 与全量治理统一在 S5 收口。
      验证：§1.4 口径表与 opm-contract 逐字段一致。
- [ ] S4.8 端到端：真实外部 git bundle 全链 curate → verify → audit → rebuild_index 全 exit 0；
      手改派生文本 → audit exit 1；curate 还原 → audit 0。
      验证：evidence 记录 checked>0、0 ERROR、byte-equal replay。

### 切片 5 — design 治理收口（R4 + R8）

> 统一收口，避免裁决分散在 S1.5/S2.4/S3.1/S4.7 造成遗漏；本切片是 closeout 的前置条件。

- [ ] S5.1 §7.1 增补裁决核对：确认 #21（verify 门槛归属，S1.5）/ #22（freshness 墙钟，S2.4）/
      #23（manifest + Human 签名门禁，S3.1）/ #24（渲染映射权威 + schema bump + 结构边四类，S4.7）
      四条全部落表，标题"共 20 项"改为"共 24 项"。
      验证：grep §7.1 表格行数 = 24；每条新裁决有依据栏。
- [ ] S5.2 §7.2 改写：当前"无剩余开放问题"表述作废，改为记录本次增补 4 条裁决由何而来（本 Plan 的稳定 ID
      `plan.zj-kb-contract-hardening`）+ 无新增开放问题。同步 design 头部第 13 行那句"。§7.2 无剩余开放问题"。
      验证：design 全文无残留"§7.2 无剩余开放问题"旧表述（含头部）。
- [ ] S5.3 §8 回灌（R8，closeout 前置）：把 #3–#6 的裁决与验收结论回灌 design §8（新增小节或扩 §8.3），
      包含：墙钟 freshness 语义、verify 门槛归属、manifest 发布边界、渲染映射权威 + 四类结构边 + schema bump。
      **§8 回灌完成前不得 closeout 清理本 Plan**（否则语义随 plan 删除而丢失——上一轮 B 路线的教训）。
      验证：§8 覆盖 #3–#6 四项的持久语义；docs-dangling-refs 0 ERROR。
- [ ] S5.4 §6 证据补 GB/T 39470-2020 标准版本引用（Human 明确 follow，替换/并列 ISO/PAS 19450:2015）。
      验证：design §6 与裁决 #18 的版本张力有明确说明（走 Risks 记录的机制）。
- [ ] S5.5 docs 治理全绿：ontology 派生图重跑（`extract.py > graph.json`，validate.py）+ `docs/ontology/tests/`；
      `docs/README.md` 登记新增 reference 页（若 provenance 说明独立成页）。
      验证：ontology tests 全绿、dangling refs 0 ERROR。

## Risks & Edge Cases

- **schema_version bump 的破坏性**：配置权威 1→2 会使旧 bundle 派生块失效，必须全量 curate 重建；
  在 S4.5 之前不要把新 render_derived 接到 curate，否则旧库 audit 大面积 ERROR。
- **标准版本混用风险**：design §7.1 裁决 #18 依据写的是 "ISO 19450:2024 原文"（existence 与 state 正交），
  而本 Plan 明确 follow GB/T 39470-2020（= ISO/PAS 19450:2015）。两者在程序关联（consumption/result/
  effect/agent/instrument/event/condition）上一致，差异集中在结构关联分类。若后续发现某条裁决依据
  与 2015 版冲突，走 mod.jsonl 记录，不静默改裁决。
- **manifest 与 snapshot 的一致性**：生成器读 gitignored snapshots（不在 skill 内），成品 manifest 入 skill；
  若 snapshot 被改而 manifest 未重生 → 校验失败（这是预期的安全行为，不是 bug）。
- **runtime closure**（R3 已澄清）：`gen_provenance.py` 是仓库根 `scripts/` 下的 dev 工具、不随 skill 发布，
  只读 snapshot 写 skill 内 manifest（成品入 git）；它**不得**成为 skill 运行时依赖（运行时只读
  `references/provenance.json`）。generator 放 skill 外，避免 closure-lint 把 `../tmp/` 判为 skill escape。
- **#5 的反向风险**：移除 verify 门槛后，B-route 实验声明可能被人以为不再需要——需在 bundle-contract
  明确"provider/e2e 仍强制"，避免误删 experiment.yaml 导致 B 路线跑不起来。
- **#3 的时间依赖**：墙钟 freshness 使 verify 输出随时间变化；测试必须注入固定 now，禁止依赖真实时钟
  断言（flaky 源）。
- **schema_version 双权威混淆**：provider/e2e 的 `schema_version` 是 `decisions/v1`（框架固定），与本 Plan
  改的 bundle 配置 `schema_version`（OPM 模板版本，config 权威）是两个不同字段，不得混改。

## Verification / Test Plan

C 阶段锚点；`/zj-debrief` 在 C/A 阶段逐条核对证据。机械验证命令统一用 anaconda3 python：

- [ ] **V1（全量契约测试）** `cd skills/productivity/zj-knowledge-bundle/tests && anaconda3/bin/python3 -m unittest discover -s .`
      → 全绿（68 + 新增用例），无 skip（特别是不再有 `skipTest` 隐藏 V3）。
- [ ] **V2（#3 墙钟）** `test_freshness.py` 注入 now 的三态断言全绿；红队脚本确认 2024+30d → not-fresh。
- [ ] **V3（#4 映射）** `test_render_mapping.py` 全绿；四类结构边 audit exit 0；手改派生文本 audit exit 1；
      schema_version=2 输出正确；无第二套 audit 校验器（grep 守卫）。
- [ ] **V4（#5 门槛）** 缺 experiment.yaml → verify exit 0 且 provider E_PROVIDER_INPUT；
      SKILL.md / design §2.3 口径无残留 "verify requires experiment"。
- [ ] **V5（#6 可追溯）** 干净安装态 strict validate 通过；篡改 signed_by / sha256 → E_UNTRACEABLE；
      manifest byte-equal 可重现。
- [ ] **V6（runtime closure）** `anaconda3 python3 scripts/check-skill-runtime-closure.py`
      → 0 ERROR / 0 WARN（新增 manifest 路径、gen 脚本不破坏闭包）。
- [ ] **V7（docs 治理）** `docs/ontology/tests/` 全绿；dangling refs 0 ERROR；design §7.1 裁决 #21–#24
      与 §1.4 口径表逐字段一致；`docs/README.md` 登记新增 reference 页。
- [ ] **V8（端到端）** 真实外部 git bundle：curate → verify → audit → rebuild_index 全 exit 0，
      checked>0；手改派生 → audit 1；curate 还原 → audit 0；删缓存 verify 结果一致。
- [ ] **V9（防假绿）** 所有新红测必须先 FAIL、实现后 GREEN；`checked == 0` 不得判 PASS；
      `ERROR:` 伴随 exit 0 视为假绿（design §5.4 通则）。
- [ ] **V10（closeout 前置，R8）** design §8 已回灌 #3–#6 四项持久语义；§7.1 共 24 项、§7.2 无残留旧表述；
      **确认 §8 回灌完成后**才允许 closeout 清理本 Plan（plan/mod/diff 三文件）。顺序颠倒 = 语义丢失。

`checked == 0` 不得判 PASS；`ERROR:` + exit 0 视为假绿。除 `audit` 外任何刀输出 `ERROR:` 为契约违反。
