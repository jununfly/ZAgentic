# zj-dp-driven 残留扫描（一次性·只读·未接入 skill）

桶×面计数（ship = SKILL.md + references；context = 设计页）：

| 文件 | burn | promote | relocate |
|---|--:|--:|--:|
| SKILL.md | 4 | 0 | 5 |
| dp_driven-calibration.md | 0 | 0 | 1 |
| dp_driven-cli.md | 12 | 1 | 8 |
| dp_driven-closeout.md | 12 | 0 | 6 |
| dp_driven-data-model.md | 10 | 0 | 3 |
| dp_driven-metrics.md | 3 | 0 | 2 |
| dp_driven-optimizer.md | 2 | 0 | 2 |
| dp_driven-ttl.md | 1 | 0 | 3 |
| dp_driven-viz.md | 7 | 0 | 9 |
| zj-dp-driven-skill-design.md | 56 | 5 | 46 |
| **TOTAL** | **107** | **6** | **85** |

## ① 出货面全部命中（最高优先：装到用户设备的文件）  (91 条)

| 文件:行 | 类 | 命中 | 内容 |
|---|---|---|---|
| SKILL.md:36 | pr_issue_ref | `#352` | **#352 open-item carry**: `closeout fork --to` copies the OPEN layer-2 state into a same-directory |
| SKILL.md:45 | pr_issue_ref | `#341` | (design §9.1, #341). What stays open is the Human act: ratifying Target values into |
| SKILL.md:122 | pr_issue_ref | `#348` | later reviewer has a trail beyond mere marker existence (#348). **Open-item carry (#352):** |
| SKILL.md:136 | test_anchor | `test_dp_driven_optimize` | `test_dp_driven_optimize.py::test_suggest_is_pure_readonly`, `test_dp_driven_viz.py:: |
| SKILL.md:137 | test_anchor | `test_dp_driven_viz_html` | test_render_is_pure_readonly`, and `test_dp_driven_viz_html.py::test_render_html_is_pure_readonly`. |
| SKILL.md:142 | test_anchor | `test_dp_driven_metrics` | and its absence must never change the graph. Locked by `test_dp_driven_metrics.py:: |
| SKILL.md:197 | pr_issue_ref | `#352` | # 步 1.5 (#352, optional): open finding/ticket still on the carrier → hand them to a successor |
| SKILL.md:226 | test_anchor | `test_dp_driven_cli` | > this is a *usage mode*, not that lock. See `tests/test_dp_driven_cli.py::SoloMode` for the executable spec. |
| SKILL.md:233 | test_anchor | `test_dp_driven_model` | a load→mutate→save cycle. See `tests/test_dp_driven_model.py` for each invariant's executable spec. |
| dp_driven-calibration.md:35 | test_anchor | `test_dp_driven_rollup` | `tests/test_dp_driven_rollup.py`) compares the JSON block below against the code constants. |
| dp_driven-cli.md:18 | file_anchor | `dp_driven_model.py:94` | \| `init DB --destination TEXT` \| §4.0 step 1 \| `dp_driven_model.py:94` `DpDriven.init` \| |
| dp_driven-cli.md:43 | build_phase | `Phase-4d` | \| `orchestrate DB --agent A [--execute] [--name T] [--threshold F] [--max-size N] [--now EPOCH] [--lease-seconds N \\| --no-lease]` \| §4.2 routing；`--e |
| dp_driven-cli.md:44 | build_phase | `Phase-4d` | \| `viz DB [--out PATH] [--format mermaid\\|html] [--assets cdn\\|inline] [--js-path P] [--now EPOCH]` \| §6 R1–R6 + R7 (read-only)；`--now` 对**两种格式**同样生效（ |
| dp_driven-cli.md:45 | file_anchor | `dp_driven_metrics.py:273` | \| `metrics record DB --type {token,…} [--value N] [--agent A] [--kind K] [--ref-id I]` \| §9-1 外部事实 / 修补 \| `dp_driven_metrics.py:273` `append_event` \| |
| dp_driven-cli.md:46 | file_anchor | `dp_driven_metrics.py:386` | \| `metrics annotate DB plan <id> --verdict {kept\\|split\\|regrouped} [--agent A]` \| §9-3 Human 判定 \| `dp_driven_metrics.py:386` `verdicts` \| |
| dp_driven-cli.md:47 | file_anchor | `dp_driven_metrics.py:396` | \| `metrics report DB [--out PATH] [--no-audit]` \| §9 汇总（read-only） \| `dp_driven_metrics.py:396` `report` · `:486` `render_report_md` \| |
| dp_driven-cli.md:48 | file_anchor | `dp_driven_metrics.py:327` | \| `metrics reflow-check DB` \| §9-4 双记账审计（不一致 → exit 2） \| `dp_driven_metrics.py:327` `reflow_check` \| |
| dp_driven-cli.md:49 | file_anchor | `dp_driven_metrics.py:544` | \| `metrics export DB --anonymous --out PATH` \| §9-6 脱敏聚合导出（唯一出口；无网络，人肉带出） \| `dp_driven_metrics.py:544` `build_anonymous_export` \| |
| dp_driven-cli.md:50 | file_anchor | `dp_driven_metrics.py:161` | \| `metrics rollup EXPORT [EXPORT…] [--out PATH]` \| §9.1 ④ owner 侧汇集：pooled 计数 + 三档 readiness，**从不写阈值**；坏输入 → `E_ROLLUP_INPUT` \| `dp_driven_metrics.py: |
| dp_driven-cli.md:52 | pr_issue_ref | `#352` | \| `closeout fork DB --to SUCCESSOR` \| #352 步 2.5（可选）：把 open finding/ticket 搬进同目录后继库（唯一复制点），写 `<stem>.successor.json` receipt 并密封 successor；对已存在 succes |
| dp_driven-cli.md:53 | pr_issue_ref | `#352` | \| `closeout check DB [--marker PATH] [--receipt PATH]` \| §5.2 步 2 门 + #352 carry gate（open 项必须有 receipt 承接） \| `:649` `closeout_verify_governed` · `clo |
| dp_driven-cli.md:56 | pr_issue_ref | `#352` | `init` 额外支持 `--from SUCCESSOR`（#352）：打开 sealed 后继库、设 destination、校验 provenance（`carry_from` / 反向 `carry_id_map`）——**不复制、不解封**（D6：fork 是唯一复制点，全程只有两个库文件 |
| dp_driven-cli.md:87 | pr_issue_ref | `#352` | \| `E_OPEN_ITEMS_UNCARRIED` \| open 项存在但无有效 receipt / receipt 部分覆盖 / `carried_open` 含幽灵 id（#352 carry gate，check 与 delete 共用） \| |
| dp_driven-cli.md:88 | history_leak | `旧库` | \| `E_OPEN_ITEMS_ADDED_AFTER_FORK` \| delete 时旧库出现 fork 快照外的新 open id；恢复动作 = 确认 sealed 后重新 fork，不得手改 receipt \| |
| dp_driven-cli.md:106 | build_phase | `Phase-4c` | ## Event logging (§9, Phase-4c) |
| dp_driven-cli.md:125 | test_anchor | `test_dp_driven_metrics` | `test_dp_driven_metrics.py::test_events_inert_to_state`. Schema, metric arithmetic and the |
| dp_driven-cli.md:130 | build_phase | `Phase-3a` | - **§3.6 F3 optimizer + scorer** — landed (Phase-3a) as `dp_driven_optimize.suggest` |
| dp_driven-cli.md:133 | build_phase | `Phase-4a` | - **§4.4 claim TTL / heartbeat** — landed (Phase-4a): heartbeat lease + derived `expired`, |
| dp_driven-cli.md:135 | build_phase | `Phase-3c` | - **§6 visualization** — landed (Phase-3c) as `viz` (stdlib Mermaid); **R7 interactive |
| dp_driven-cli.md:136 | build_phase | `Phase-4b` | HTML card landed (Phase-4b)** as `viz --format html` (embeds the same Mermaid text + a |
| dp_driven-cli.md:140 | build_phase | `Phase-4c` | - **§9 metrics** — measurement methods landed (Phase-4c): sidecar `events.jsonl` + |
| dp_driven-closeout.md:5 | file_anchor | `dp_driven_model.py:568` | `dp_driven_model.py:568` `closeout_export_summary`, `:649` `closeout_verify_governed`, |
| dp_driven-closeout.md:20 | pr_issue_ref | `#352` | → 步 1.5（可选，#352）: 若有 open finding/ticket → closeout fork 搬进后继库 |
| dp_driven-closeout.md:40 | build_phase | `Phase-4c` | # 步 1b — metrics snapshot (§9 numbers join the same corpus; Phase-4c decision 5: separate file) |
| dp_driven-closeout.md:52 | pr_issue_ref | `#352` | ## Open-item carry (#352 — fork-on-closeout) |
| dp_driven-closeout.md:55 | pr_issue_ref | `#352` | closeout sequence, so before #352 the carrier could be legally deleted while live state was still |
| dp_driven-closeout.md:102 | pr_issue_ref | `#352` | exist. Runs closed before #352 are not retroactively repaired — their open items live only in the |
| dp_driven-closeout.md:123 | pr_issue_ref | `#348` | exit codes. It is an *after-the-fact* provenance handle (§5.2 #348 ②) so a later reviewer does not |
| dp_driven-closeout.md:123 | reviewer_voice | `after-the-fact` | exit codes. It is an *after-the-fact* provenance handle (§5.2 #348 ②) so a later reviewer does not |
| dp_driven-closeout.md:144 | test_anchor | `test_dp_driven_closeout` | `test_dp_driven_closeout.py::GovernedCorpusAudit`, incl. the non-raising cases). The gate stays |
| dp_driven-closeout.md:154 | test_anchor | `test_dp_driven_closeout` | `test_dp_driven_closeout.py::GovernedProvenanceAudit`). Surfaced by `closeout check` (field |
| dp_driven-closeout.md:156 | pr_issue_ref | `#348` | without it. This is the mechanical answer to #348 ② — the existence gate stays |
| dp_driven-closeout.md:156 | reviewer_voice | `mechanical answer` | without it. This is the mechanical answer to #348 ② — the existence gate stays |
| dp_driven-closeout.md:163 | pr_issue_ref | `#348` | The md corpus handed off at step 2 has exactly three legitimate endings (#348 ①). Each maps to the |
| dp_driven-closeout.md:193 | test_anchor | `test_dp_driven_metrics` | `test_dp_driven_metrics.py::MetricsCloseout.test_closeout_delete_removes_event_log`) |
| dp_driven-closeout.md:199 | test_anchor | `test_dp_driven_wiring` | `test_dp_driven_wiring.py::CloseoutMarker`). |
| dp_driven-closeout.md:202 | test_anchor | `test_dp_driven_closeout` | `test_dp_driven_closeout.py:CloseoutDelete.test_md_corpus_survives_delete` and by the |
| dp_driven-closeout.md:228 | build_phase | `Phase-4c` | as a sibling file (Phase-4c decision 5), so the summary's §10 anchors stay put and each report |
| dp_driven-closeout.md:236 | pr_issue_ref | `#352` | - the consumed marker and the `<stem>.successor.json` receipt are gone too (#352: the receipt |
| dp_driven-data-model.md:25 | pr_issue_ref | `#352` | \| `carry_from` \| #352 fork: basename of the source db this successor descends from (written at fork time) \| |
| dp_driven-data-model.md:26 | pr_issue_ref | `#352` | \| `carry_id_map` \| #352 fork: **reverse** map `{finding: {successor_id: source_id}, ticket: …}` — the receipt holds the forward map; both halves are w |
| dp_driven-data-model.md:27 | pr_issue_ref | `#352` | \| `carry_sealed` \| #352 D7: `true` from fork until the source's `closeout delete` succeeds (then flipped to `false` on the same success path). Values  |
| dp_driven-data-model.md:157 | build_phase | `Phase-2` | Phase-2 adds (claims / settlement / closeout): |
| dp_driven-data-model.md:164 | build_phase | `Phase-2` | ## Phase-2 / Phase-3 carrier additions |
| dp_driven-data-model.md:166 | file_anchor | `dp_driven_carrier.py:115` | ### `claim` — two-layer claim (§4.4), `dp_driven_carrier.py:115` |
| dp_driven-data-model.md:174 | build_phase | `Phase-4a` | \| `last_seen_at` \| INTEGER\\|NULL \| Phase-4a: epoch seconds, refreshed by `claim`/`renew` (lease clock) \| |
| dp_driven-data-model.md:175 | build_phase | `Phase-4a` | \| `lease_seconds` \| INTEGER\\|NULL \| Phase-4a: lease length; `NULL` = never expires (`--no-lease`) \| |
| dp_driven-data-model.md:208 | build_phase | `Phase-3b` | ### derivation columns — §3.5 form-②③ / §7 Q1 扩展 (Phase-3b) |
| dp_driven-data-model.md:210 | file_anchor | `dp_driven_carrier.py:79` | `finding` 表与 `task` 表各加 `derived_from_finding INTEGER`（`dp_driven_carrier.py:79` / `:63`）， |
| dp_driven-data-model.md:214 | file_anchor | `dp_driven_optimize.py:64` | （`dp_driven_optimize.py:64`）把这两类溯源计入内聚邻接（向后安全：旧数据不置该列 → 邻接不变）。 |
| dp_driven-data-model.md:217 | build_phase | `Phase-3b` | ## Out of Phase-3b scope (deferred by the design) |
| dp_driven-data-model.md:222 | build_phase | `Phase-3b` | (Phase-3b memo; both have since landed in the Phase-4 series, and calibration now flows through |
| dp_driven-metrics.md:9 | build_phase | `Phase-4c` | lands". Only the first is in scope for Phase-4c; the second is not code at all — it arrives |
| dp_driven-metrics.md:34 | build_phase | `Phase-3c` | * It follows the precedent Phase-3c/4b set: `.mmd` / `.html` siblings in the same zone. |
| dp_driven-metrics.md:160 | test_anchor | `test_dp_driven_metrics` | `test_dp_driven_metrics.py::AnonymousExport` (identifier-strip, count-reduction, determinism, |
| dp_driven-metrics.md:166 | pr_issue_ref | `#340` | design §9.1, intake issue #340). Read-only over external files — no carrier, no lock, no |
| dp_driven-metrics.md:182 | test_anchor | `test_dp_driven_rollup` | The closed A/B/C partition of the five metric keys is pinned by `test_dp_driven_rollup.py`. |
| dp_driven-optimizer.md:15 | test_anchor | `test_dp_driven_optimize` | of truth (violates §3.1). Locked by `test_dp_driven_optimize.py::test_suggest_is_pure_readonly`. |
| dp_driven-optimizer.md:22 | build_phase | `Phase-3a` | §8 named `effort / 关联密度 / 切割面 / 解锁度 / 未标时长` as candidate factors. Phase-3a |
| dp_driven-optimizer.md:93 | test_anchor | `test_dp_driven_wiring` | `test_dp_driven_wiring.SettleDelegation.test_settle_step_items_equal_live_pool`). |
| dp_driven-optimizer.md:95 | build_phase | `Phase-4d-fix` | **Lease wiring (Phase-4d-fix)**: a `new_plan` created by `execute` claims the plan for `--agent` |
| dp_driven-ttl.md:5 | build_phase | `Phase-4a` | `[未决]`: "heartbeat？固定 TTL？"). Phase-4a fixes the strategy as **heartbeat / lease**. |
| dp_driven-ttl.md:27 | test_anchor | `test_dp_driven_ttl` | `test_dp_driven_ttl.py::test_expired_still_derived_not_stored` and |
| dp_driven-ttl.md:39 | test_anchor | `test_dp_driven_ttl` | `test_dp_driven_ttl.py::test_epoch_none_never_evaluates_expiry` and |
| dp_driven-ttl.md:41 | test_anchor | `test_dp_driven_wiring` | `test_dp_driven_wiring.py::StatusGate` / `OrchestrateLease` / `VizClock`. |
| dp_driven-viz.md:27 | build_phase | `Phase-4b` | # R7 interactive HTML viewer (Phase-4b) |
| dp_driven-viz.md:32 | pr_issue_ref | `#351` | # imports cannot resolve under a Blob URL; read_mermaid_js rejects it early, #351): |
| dp_driven-viz.md:39 | test_anchor | `test_dp_driven_viz` | `test_dp_driven_viz.py::test_render_is_pure_readonly`, `test_dp_driven_viz_cli.py:: |
| dp_driven-viz.md:40 | test_anchor | `test_dp_driven_viz_html` | test_viz_cli_readonly`, and for the HTML surface `test_dp_driven_viz_html.py:: |
| dp_driven-viz.md:65 | pr_issue_ref | `#351` | graph on `(` (issue #351; locked by `test_edge_labels_paren_free`). |
| dp_driven-viz.md:88 | build_phase | `Phase-4b` | ## R7 interactive HTML viewer (Phase-4b, was `[未决]`) |
| dp_driven-viz.md:105 | pr_issue_ref | `#351` | downsampled raster and blur text, issue #351) |
| dp_driven-viz.md:110 | test_anchor | `test_html_mermaid_body_matches_render` | never disagree (locked by `test_html_mermaid_body_matches_render` and, for expiry, by |
| dp_driven-viz.md:111 | test_anchor | `test_dp_driven_wiring` | `test_dp_driven_wiring.py::VizClock.test_mermaid_and_html_agree_on_expired_plan`). |
| dp_driven-viz.md:121 | build_phase | `Phase-4d` | is `plan_inflight` or `plan_paused` — in **both** formats, since Phase-4d feeds `epoch` into |
| dp_driven-viz.md:132 | test_anchor | `test_html_escape_node_name` | (`test_html_escape_node_name`). |
| dp_driven-viz.md:133 | pr_issue_ref | `#320` | - **v11 id 适配 (issue #320)**: Mermaid v11 dropped `data-id` and prefixes node ids with |
| dp_driven-viz.md:137 | test_anchor | `test_html_backfills_data_id_on_render` | the load-bearing hit. Structure locked by `test_html_backfills_data_id_on_render` / |
| dp_driven-viz.md:138 | test_anchor | `test_html_awaits_run_before_backfill` | `test_html_awaits_run_before_backfill`; the browser end-to-end hit is verified by a |
| dp_driven-viz.md:146 | test_anchor | `test_html_includes_pan_zoom_chrome` | mode is unchanged. Structure locked by `test_html_includes_pan_zoom_chrome` / |
| dp_driven-viz.md:147 | test_anchor | `test_html_click_inspect_gated_on_hand_mo` | `test_html_click_inspect_gated_on_hand_mode`; browser behaviour via the same one-time |

## ② 须晋升（带理由的护栏 → 迁 decision_log/ADR，绝不只删）  (6 条)

| 文件:行 | 类 | 命中 | 内容 |
|---|---|---|---|
| dp_driven-cli.md:88 | history_leak | `旧库` | \| `E_OPEN_ITEMS_ADDED_AFTER_FORK` \| delete 时旧库出现 fork 快照外的新 open id；恢复动作 = 确认 sealed 后重新 fork，不得手改 receipt \| |
| zj-dp-driven-skill-design.md:355 | reviewer_voice | `绝不重算` | > marker 存在 + governed_at`）不变；dp-driven 绝不重算/核验 hash（避免与 ontology hash 规则耦合，守 §5.4 边界）。 |
| zj-dp-driven-skill-design.md:357 | reviewer_voice | `另案处理` | > proposal 数据面、与 runtime closure 冲突，另案处理。 |
| zj-dp-driven-skill-design.md:359 | history_leak | `旧 pair` | ### 5.3 权威边界（继承的硬纪律，不复述旧 pair） |
| zj-dp-driven-skill-design.md:442 | rejected_alt | `曾摆出` | >   曾摆出的 (a) 补 `renew` 事件 + 时长分位进脱敏产物被**否决**：同时破 export 的「无时钟/确定性」与 |
| zj-dp-driven-skill-design.md:449 | reviewer_voice | `复用既有产物` | >   `dp_driven-calibration.md` 的 decision_log（复用既有产物，不新造）。代价（已认）：300s 没有 |

## ③ 设计页构建账本/演化痕迹（可烧）  (56 条)

| 文件:行 | 类 | 命中 | 内容 |
|---|---|---|---|
| zj-dp-driven-skill-design.md:10 | build_phase | `Phase-1` | > **本页性质：基准设计页（Phase-1/2/3a/3b/3c/4a 已落地）。** `zj-dp-driven` 的 §2 载体 schema、§3 全部 |
| zj-dp-driven-skill-design.md:11 | pr_issue_ref | `PR #306` | > `[定稿]` 不变式随 PR #306 落地；§4.0 init / §4.4 两层 claim（含单写者）/ §4.5 结算轮 / §5.2 两段式 |
| zj-dp-driven-skill-design.md:11 | landing_acct | `随 PR #306 落地` | > `[定稿]` 不变式随 PR #306 落地；§4.0 init / §4.4 两层 claim（含单写者）/ §4.5 结算轮 / §5.2 两段式 |
| zj-dp-driven-skill-design.md:12 | build_phase | `Phase-2` | > 收摊随 Phase-2 PR 落地；§3.6 F3 编排 optimizer + §4.2 内聚算分器随 Phase-3a PR 落地（种子-扩展贪心， |
| zj-dp-driven-skill-design.md:12 | landing_acct | `随 Phase-2 PR 落地` | > 收摊随 Phase-2 PR 落地；§3.6 F3 编排 optimizer + §4.2 内聚算分器随 Phase-3a PR 落地（种子-扩展贪心， |
| zj-dp-driven-skill-design.md:13 | build_phase | `Phase-3b` | > 4 因子，`effort` 因无单位定义剔除）；§3.5 形态②③ 溯源（finding→新 finding / 新 task）随 Phase-3b PR |
| zj-dp-driven-skill-design.md:14 | build_phase | `Phase-3c` | > 落地（`finding/task.derived_from_finding` 单父列，镜像 Q1(a)）；§6 可视化 R1-R6 随 Phase-3c PR 落地 |
| zj-dp-driven-skill-design.md:14 | landing_acct | `随 Phase-3c PR 落地` | > 落地（`finding/task.derived_from_finding` 单父列，镜像 Q1(a)）；§6 可视化 R1-R6 随 Phase-3c PR 落地 |
| zj-dp-driven-skill-design.md:16 | build_phase | `Phase-4a` | > Phase-4a PR 落地（`last_seen_at/lease_seconds` 列，`expired` 读时派生、绝不存储，§8 "heartbeat? 固定 TTL?" → heartbeat 租约）；§6 **R7 交互式 HTML 卡片** 随 Phase-4b PR #313 落 |
| zj-dp-driven-skill-design.md:16 | pr_issue_ref | `PR #313` | > Phase-4a PR 落地（`last_seen_at/lease_seconds` 列，`expired` 读时派生、绝不存储，§8 "heartbeat? 固定 TTL?" → heartbeat 租约）；§6 **R7 交互式 HTML 卡片** 随 Phase-4b PR #313 落 |
| zj-dp-driven-skill-design.md:16 | landing_acct | `落点见 §` | > Phase-4a PR 落地（`last_seen_at/lease_seconds` 列，`expired` 读时派生、绝不存储，§8 "heartbeat? 固定 TTL?" → heartbeat 租约）；§6 **R7 交互式 HTML 卡片** 随 Phase-4b PR #313 落 |
| zj-dp-driven-skill-design.md:19 | history_leak | `旧 pair` | > 不引用 `zj-wayfinder` / `zj-roadmap-driven` 的实现细节；旧 pair 只作 Human 卡壳时翻检的**参考资料**， |
| zj-dp-driven-skill-design.md:31 | history_leak | `旧 pair` | **差异化判据**（相对任何"任务树/路线图"工具，也是**基准本身**立得住的硬标准——不靠与旧 pair 对比挣得合法性）： |
| zj-dp-driven-skill-design.md:162 | pr_issue_ref | `#326` | > - **durable 归宿**：护栏内容天然持久，`closeout_export_summary`（§5.2）**单列一节**列出护栏型及其 scoped md、标注"须提升为 durable 决策记录（ADR / 架构页）"——衔接 §5.3「只有 md durable」，构成"carri |
| zj-dp-driven-skill-design.md:163 | history_leak | `旧库` | > - **schema（无迁移）**：carrier `finding` 表增列 `kind TEXT NOT NULL DEFAULT 'observation'`，仅加进 `CREATE TABLE`。carrier 是「执行完即删」的过程态（§5.3），**不支持跨版本旧库续跑**，故不做  |
| zj-dp-driven-skill-design.md:183 | build_phase | `Phase-3a` | - **[定稿·已实现 F3｜值函数 V 的角色重定义]**（Phase-3a 落地，见 §10）旧框架问"V 选下一个 plan / ticket"； |
| zj-dp-driven-skill-design.md:183 | rejected_alt | `旧框架` | - **[定稿·已实现 F3｜值函数 V 的角色重定义]**（Phase-3a 落地，见 §10）旧框架问"V 选下一个 plan / ticket"； |
| zj-dp-driven-skill-design.md:184 | rejected_alt | `不成立` | §4 编排调度模型下这个问法不成立——plans 由 optimizer 按需创建/热插、多 plan 可并行、plan 内次序由 blocks |
| zj-dp-driven-skill-design.md:186 | build_phase | `Phase-3a` | 排序。Phase-3a 采用**种子-扩展贪心**（`dp_driven_optimize.py`），内聚 = 连通性，算分因子取 §8 候选中的 |
| zj-dp-driven-skill-design.md:233 | build_phase | `Phase-3a` | > **Phase-3a 实装**：`dp_driven_optimize.suggest`（种子-扩展贪心，内聚 = 连通性）；模型只读输入 helper |
| zj-dp-driven-skill-design.md:259 | build_phase | `Phase-4a` | \| **plan-level claim** \| 一个 agent 持有一个 plan \| 防两个 agent 同时对同一个 plan 做**重编排**（re-optimize 其结构） \| plan 终态 / 主动释放（优先级抢占时） / agent 会话结束 / **超时释放**（`[定稿·已实 |
| zj-dp-driven-skill-design.md:260 | build_phase | `Phase-4a` | \| **ticket-level claim** \| 一个 agent 持有一张 ticket \| 防两个 agent 重复执行同一张 ticket \| ticket 到终态 / agent 释放 / **超时释放**（`[定稿·已实现]` Phase-4a，Phase-4d-fix 起 `tick |
| zj-dp-driven-skill-design.md:271 | pr_issue_ref | `#327` | > 与图语义正交）。`--solo`（#327 P2）只是**参数糖**：在调 model 前翻译成既有默认（claim→`--no-lease` 钉死租约、 |
| zj-dp-driven-skill-design.md:278 | reviewer_voice | `本项**不动` | > wrong-owner＝抛 `E_CLAIM_NOT_OWNER`。本项**不动 `bool` 返回、不动抛出**，只把「判别」落成显式业务码：只读 |
| zj-dp-driven-skill-design.md:348 | pr_issue_ref | `#348` | > **[定稿·已实现 · 修订]** **corpus 三种终态契约 + marker 治理抓手（#348）**：收口语料只有三种正当结局 |
| zj-dp-driven-skill-design.md:356 | pr_issue_ref | `#336` | > **不实现 `closeout extract`**：#336 的 `UNGOVERNED_CORPUS` 已机械化「无人认领」缺口，`extract` 要新增跨 skill |
| zj-dp-driven-skill-design.md:373 | build_phase | `Phase-3c` | > **[定稿·已实现（左区 + R1-R6 + R7 右区）]** 一张视图，分两区（左区随 Phase-3c、右区随 Phase-4b 落地）： |
| zj-dp-driven-skill-design.md:373 | landing_acct | `随 Phase-4b 落地` | > **[定稿·已实现（左区 + R1-R6 + R7 右区）]** 一张视图，分两区（左区随 Phase-3c、右区随 Phase-4b 落地）： |
| zj-dp-driven-skill-design.md:384 | history_leak | `旧 pair` | >   理由：零依赖、输出可 grep 成失败测试、GitHub/VSCode 直接渲染，且**不向旧 pair 的 viz/ 形状靠拢**。 |
| zj-dp-driven-skill-design.md:386 | build_phase | `Phase-4b` | > - **[定稿·已实现 R7]** 右区"点击→卡片"随 Phase-4b 落地：**单文件 HTML viewer** |
| zj-dp-driven-skill-design.md:386 | landing_acct | `随 Phase-4b 落地` | > - **[定稿·已实现 R7]** 右区"点击→卡片"随 Phase-4b 落地：**单文件 HTML viewer** |
| zj-dp-driven-skill-design.md:388 | build_phase | `Phase-4d` | >   图体 = 直接内嵌 `dp_driven_viz.py` `render:109` 的 Mermaid 文本（无第二套布局真相；Phase-4d 起 |
| zj-dp-driven-skill-design.md:394 | history_leak | `旧 pair` | >   `--assets inline --js-path` 可完全离线自包含；不向旧 pair 的 `viz/` vendor-布局引擎形状靠拢。契约细节见 |
| zj-dp-driven-skill-design.md:396 | pr_issue_ref | `#320` | >   **v11 适配（issue #320）**：Mermaid v11 不再给节点写 `data-id`、id 形如 |
| zj-dp-driven-skill-design.md:411 | build_phase | `Phase-3b` | 的溯源，Phase-3b 以同构单列落地：`finding.derived_from_finding`（`dp_driven_carrier.py:79`）、`task.derived_from_finding` |
| zj-dp-driven-skill-design.md:418 | reviewer_voice | `不新造` | Human 一键确认；**不新造 stale 机制**——长期未标注的 plan 自然保持 `未完成`，沿 §3.2 派生链阻塞其下游 task—— |
| zj-dp-driven-skill-design.md:425 | build_phase | `Phase-3a` | > - ~~**编排 optimizer 的算分器实现**（§3.6 F3）~~ → **Phase-3a 已实现**：种子-扩展贪心， |
| zj-dp-driven-skill-design.md:425 | struck_evo | `~~` | > - ~~**编排 optimizer 的算分器实现**（§3.6 F3）~~ → **Phase-3a 已实现**：种子-扩展贪心， |
| zj-dp-driven-skill-design.md:429 | struck_evo | `~~` | > - ~~**claim 超时释放 / TTL 机制**（§4.4）：agent 异常退出后如何判定"已死"而非"在思考"——heartbeat？固定 TTL？~~ |
| zj-dp-driven-skill-design.md:430 | build_phase | `Phase-4a` | >   → **Phase-4a 已实现（heartbeat 租约）**：`claim` 存 `last_seen_at`(epoch) + `lease_seconds`； |
| zj-dp-driven-skill-design.md:435 | build_phase | `Phase-4d-fix` | >   **Phase-4d-fix 补上接线**：时钟原先只到 `claim/renew/claims list`，两个 `status` 写命令与 |
| zj-dp-driven-skill-design.md:437 | reviewer_voice | `正是本节` | >   干脆永久悬挂（正是本节"已死 vs 在思考"要解决的问题）。现 `task status`/`ticket status`/ |
| zj-dp-driven-skill-design.md:447 | build_phase | `Phase-4d` | >   太长 ⇒ 挂起（Phase-4d 已修崩溃悬挂）。调法 = per-destination `--lease-seconds`；**仓库默认只在 |
| zj-dp-driven-skill-design.md:453 | struck_evo | `~~` | > - ~~**可视化实现契约**：渲染后端、状态标注粒度、orphan findings 的排版细节~~ → |
| zj-dp-driven-skill-design.md:454 | build_phase | `Phase-3c` | >   **Phase-3c 已实现**：后端 = stdlib Mermaid 文本（不向 pair 的 viz/ 靠拢）；状态标注 = classDef |
| zj-dp-driven-skill-design.md:456 | build_phase | `Phase-4b` | >   `dp_driven_viz.py` + `dp_driven-viz.md`。**R7 交互式 HTML 卡片已随 Phase-4b 落地**（`dp_driven_viz_html.py` |
| zj-dp-driven-skill-design.md:456 | landing_acct | `随 Phase-4b 落地` | >   `dp_driven_viz.py` + `dp_driven-viz.md`。**R7 交互式 HTML 卡片已随 Phase-4b 落地**（`dp_driven_viz_html.py` |
| zj-dp-driven-skill-design.md:461 | history_leak | `旧 pair` | > - **`zj-composer` 与 dp-driven 的关系**：暂不评估、留待独立讨论（旧 pair 的构建期角色与处置已在 |
| zj-dp-driven-skill-design.md:467 | build_phase | `Phase-4c` | > Phase-4c 落地**（sidecar 事件日志 + `metrics report/reflow-check`，`dp_driven_metrics.py:396` `report`）， |
| zj-dp-driven-skill-design.md:482 | build_phase | `Phase-4c` | > **实装对应（Phase-4c，方法侧已落地）**： |
| zj-dp-driven-skill-design.md:497 | pr_issue_ref | `#326` | > （`build_anonymous_export`，#326 P2）产出**脱敏聚合 + `calibration_targets`**，消费方可人肉带出交 owner |
| zj-dp-driven-skill-design.md:518 | pr_issue_ref | `#326` | \| ① 发射 \| `metrics export --anonymous`（`build_anonymous_export`，#326 P2） \| 消费者侧 \| `--anonymous` 必填，**不提供**非匿名导出这条路（不给出漏的把手） \| |
| zj-dp-driven-skill-design.md:585 | build_phase | `Phase-4e` | **实现落点（Phase-4e，`[定稿·已实现]`）**：`build_rollup(exports)` 纯函数 + `ratified_drift` |
| zj-dp-driven-skill-design.md:587 | build_phase | `Phase-4c` | v1 批准表为空 ⇒ `report()` 行为与 Phase-4c 完全一致）；`report()` 五处 `calibrated` 改为按 |
| zj-dp-driven-skill-design.md:590 | pr_issue_ref | `#341` | 占位措辞已随 #341 决策过期）；CLI `metrics rollup EXPORT...`（`cmd_metrics_rollup` + |
| zj-dp-driven-skill-design.md:731 | history_leak | `旧 pair` | inline 由调用方自备文件，避免向旧 pair 的 `viz/` 形状靠拢。 |

## ④ 设计页正文锚点（迁移到 §10）  (46 条)

| 文件:行 | 类 | 命中 | 内容 |
|---|---|---|---|
| zj-dp-driven-skill-design.md:61 | file_anchor | `dp_driven_carrier.py:59` | > **[定稿·已实现]** 字段级 schema 已落地（`dp_driven_carrier.py:59` `_SCHEMA`，各表见 §10）；实体语义与关系如下。状态列一律 |
| zj-dp-driven-skill-design.md:68 | file_anchor | `dp_driven_carrier.py:79` | \| **finding** \| **层二 memoized 子问题状态节点** \| 原子化、彼此不耦合的观察/发现（结论 / 灵感 / 新问题 / 新细节 / 遗漏细节皆可是）；**不预设已成结论或已可执行**（详见 §3.5）；新发现即追加；关联 scoped md 存放其内容与处置记录（[定稿· |
| zj-dp-driven-skill-design.md:69 | file_anchor | `dp_driven_carrier.py:94` | \| **ticket** \| **层二原子动作状态节点** \| 绑定 github/gitlab issue 或本地 md；`json-string` 内 kv 记录；ticket↔ticket 有**父子关系 + 依赖关系**；`derived_from_finding`（见 §7 Q1）；关联  |
| zj-dp-driven-skill-design.md:113 | file_anchor | `dp_driven_model.py:389` | > **[定稿·已实现]** task.status 由 1:1 的 task-plan 投影（"派生"性质 `[定稿]`，规则已落 `dp_driven_model.py:389` `task_view`，锁测试 `test_dp_driven_model.py:46`）： |
| zj-dp-driven-skill-design.md:113 | test_anchor | `锁测试` | > **[定稿·已实现]** task.status 由 1:1 的 task-plan 投影（"派生"性质 `[定稿]`，规则已落 `dp_driven_model.py:389` `task_view`，锁测试 `test_dp_driven_model.py:46`）： |
| zj-dp-driven-skill-design.md:234 | file_anchor | `dp_driven_model.py:870` | > `dp_driven_model.py:870` `in_flight_plans`；CLI `suggest` / `orchestrate --execute`。逐条锚点见 §10。 |
| zj-dp-driven-skill-design.md:280 | test_anchor | `test_dp_driven_cli_contract` | > `not_owner`，CLI `release` 输出与事件行携带 `reason`。`claim_release_reason` 是**只读**成员（`test_dp_driven_cli_contract.py` |
| zj-dp-driven-skill-design.md:281 | test_anchor | `test_dp_driven_claim` | > 归入 `READ_OR_NO_LOCK`），与 `release` 的一致性由 `test_dp_driven_claim.py::ReleaseOutcomeDiscrimination` 的 |
| zj-dp-driven-skill-design.md:282 | test_anchor | `全矩阵漂移锁` | > **全矩阵漂移锁**守死（含此前无测的 no-claim→`False` 幂等锁），非靠注释。§4.4「两层 claim 独立」不受影响。 |
| zj-dp-driven-skill-design.md:292 | test_anchor | `锁测试` | > `epoch` 判定）。`covers` 旗标存于 claim 行（非 ticket 行）；plan 层 claim 携带 `covers` 为 no-op。锁测试 |
| zj-dp-driven-skill-design.md:293 | test_anchor | `test_dp_driven_claim` | > `test_dp_driven_claim.py::ContainerClaim`（持有者可写 / 他人被挡 / 自身 claim 抢先 / 未开 covers 不覆盖 / 过期失效 / 嵌套子树 / |
| zj-dp-driven-skill-design.md:294 | test_anchor | `test_dp_driven_carrier` | > plan 层 no-op），`covers` 往返持久化锁在 `test_dp_driven_carrier.py::test_claim_round_trip`。 |
| zj-dp-driven-skill-design.md:305 | file_anchor | `dp_driven_model.py:544` | > **[定稿·已实现] 实现唯一性**：结算轮只有 `dp_driven_model.py:544` `settlement_run` 一处实现。`settlement run` |
| zj-dp-driven-skill-design.md:308 | file_anchor | `test_dp_driven_wiring.py:288` | > `new_plan` 与 `settle` 之一、且 hotplug 步先被应用——由 `test_dp_driven_wiring.py:288` 锁死。 |
| zj-dp-driven-skill-design.md:308 | test_anchor | `test_dp_driven_wiring` | > `new_plan` 与 `settle` 之一、且 hotplug 步先被应用——由 `test_dp_driven_wiring.py:288` 锁死。 |
| zj-dp-driven-skill-design.md:353 | file_anchor | `dp_driven_model.py:964` | > （ontology 报告路径/URL/hash），经只读 `dp_driven_model.py:964` `closeout_audit_provenance` 以 `closeout check` |
| zj-dp-driven-skill-design.md:385 | test_anchor | `test_dp_driven_viz` | >   R1-R6 契约 + classDef 见 `dp_driven-viz.md`；纯只读、确定性（`test_dp_driven_viz.py`）。 |
| zj-dp-driven-skill-design.md:390 | file_anchor | `test_dp_driven_viz_html.py:58` | >   `build_node_ir:320` 的生成时快照（key 与 Mermaid 节点 id 逐一对齐，锁测试 `test_dp_driven_viz_html.py:58`）。 |
| zj-dp-driven-skill-design.md:390 | test_anchor | `锁测试` | >   `build_node_ir:320` 的生成时快照（key 与 Mermaid 节点 id 逐一对齐，锁测试 `test_dp_driven_viz_html.py:58`）。 |
| zj-dp-driven-skill-design.md:393 | file_anchor | `test_dp_driven_viz_html.py:121` | >   **零回写**：IR/HTML 是视图快照，从不落库（`test_dp_driven_viz_html.py:121`）。Mermaid JS 默认走官方 CDN， |
| zj-dp-driven-skill-design.md:393 | test_anchor | `test_dp_driven_viz_html` | >   **零回写**：IR/HTML 是视图快照，从不落库（`test_dp_driven_viz_html.py:121`）。Mermaid JS 默认走官方 CDN， |
| zj-dp-driven-skill-design.md:399 | test_anchor | `结构锁` | >   结构锁 `test_dp_driven_viz_html.py::test_html_backfills_data_id_on_render`，浏览器端到端由一次性 |
| zj-dp-driven-skill-design.md:404 | test_anchor | `结构锁` | >   卡片），默认仍是选择模式（点击→卡片不变）。结构锁 `test_html_includes_pan_zoom_chrome` / |
| zj-dp-driven-skill-design.md:405 | test_anchor | `test_html_click_inspect_gated_on_hand_mo` | >   `test_html_click_inspect_gated_on_hand_mode`；浏览器端到端同样走一次性 headless 探针。 |
| zj-dp-driven-skill-design.md:409 | file_anchor | `dp_driven_carrier.py:94` | - **Q1（`finding→ticket` 物化边表达）→ (a)**：`[定稿·已实现]` ticket 增列 `derived_from_finding: int \| null`（`dp_driven_carrier.py:94`，锁测试 `test_dp_driven_carrier.py |
| zj-dp-driven-skill-design.md:409 | test_anchor | `锁测试` | - **Q1（`finding→ticket` 物化边表达）→ (a)**：`[定稿·已实现]` ticket 增列 `derived_from_finding: int \| null`（`dp_driven_carrier.py:94`，锁测试 `test_dp_driven_carrier.py |
| zj-dp-driven-skill-design.md:411 | file_anchor | `dp_driven_carrier.py:79` | 的溯源，Phase-3b 以同构单列落地：`finding.derived_from_finding`（`dp_driven_carrier.py:79`）、`task.derived_from_finding` |
| zj-dp-driven-skill-design.md:412 | file_anchor | `dp_driven_carrier.py:64` | （`dp_driven_carrier.py:64`），镜像 Q1(a) 的单父列选择（薄表、单父、1→n 天然满足）；锁测试 `test_dp_driven_derivation.py`， |
| zj-dp-driven-skill-design.md:412 | test_anchor | `锁测试` | （`dp_driven_carrier.py:64`），镜像 Q1(a) 的单父列选择（薄表、单父、1→n 天然满足）；锁测试 `test_dp_driven_derivation.py`， |
| zj-dp-driven-skill-design.md:434 | test_anchor | `test_dp_driven_ttl` | >   claim 视为 free 可被他人接管。`lease_seconds=None`(`--no-lease`) ⇒ 永不过期。见 §10 + `test_dp_driven_ttl.py`。 |
| zj-dp-driven-skill-design.md:438 | file_anchor | `test_dp_driven_wiring.py:58` | >   `orchestrate`/`viz` 统一走 `_epoch`，`test_dp_driven_wiring.py:58,108` 成对锁死（过期放行 + 未过期仍挡）。 |
| zj-dp-driven-skill-design.md:438 | test_anchor | `test_dp_driven_wiring` | >   `orchestrate`/`viz` 统一走 `_epoch`，`test_dp_driven_wiring.py:58,108` 成对锁死（过期放行 + 未过期仍挡）。 |
| zj-dp-driven-skill-design.md:467 | file_anchor | `dp_driven_metrics.py:396` | > Phase-4c 落地**（sidecar 事件日志 + `metrics report/reflow-check`，`dp_driven_metrics.py:396` `report`）， |
| zj-dp-driven-skill-design.md:488 | file_anchor | `dp_driven_metrics.py:327` | >   等价可测形式 = **双记账审计** `dp_driven_metrics.py:327` `reflow_check` —— 独立从边集重推 §3.2 项级规则， |
| zj-dp-driven-skill-design.md:489 | test_anchor | `锁测试` | >   与 `node_view` 比对不一致数（审计范围限项级；§3.6 F2 商图由既有锁测试覆盖，二次实现易造假阳） |
| zj-dp-driven-skill-design.md:493 | test_anchor | `test_dp_driven_metrics` | > `test_dp_driven_metrics.py::test_events_inert_to_state` 锁死）。详见 §10 + `dp_driven-metrics.md`。 |
| zj-dp-driven-skill-design.md:573 | file_anchor | `test_dp_driven_metrics.py:263` | 「5 指标键名集」pin 的同族纪律，`test_dp_driven_metrics.py:263`）。 |
| zj-dp-driven-skill-design.md:573 | test_anchor | `test_dp_driven_metrics` | 「5 指标键名集」pin 的同族纪律，`test_dp_driven_metrics.py:263`）。 |
| zj-dp-driven-skill-design.md:586 | file_anchor | `dp_driven_metrics.py:161` | 比较器（`dp_driven_metrics.py:161` / `:108`）+ 档位与构建期拷贝常量（`dp_driven_metrics.py:75-83`， |
| zj-dp-driven-skill-design.md:588 | file_anchor | `dp_driven_metrics.py:425` | `CALIBRATION_RATIFIED` 取值（`dp_driven_metrics.py:425,437,444,453,460`）、`calibration.state` |
| zj-dp-driven-skill-design.md:589 | file_anchor | `dp_driven_metrics.py:468` | 由 KEY 派生（`dp_driven_metrics.py:468`）；`_NOT_CALIBRATED` 文案改写（`dp_driven_metrics.py:66`， |
| zj-dp-driven-skill-design.md:592 | test_anchor | `test_dp_driven_rollup` | `dp-driven-calibration-ratified/v1` JSON 块为比较器解析目标）+ `test_dp_driven_rollup.py` |
| zj-dp-driven-skill-design.md:596 | file_anchor | `test_dp_driven_metrics.py:266` | 既有锁 **`test_dp_driven_metrics.py:266`（`calibration.state == "uncalibrated"`）在 |
| zj-dp-driven-skill-design.md:596 | test_anchor | `test_dp_driven_metrics` | 既有锁 **`test_dp_driven_metrics.py:266`（`calibration.state == "uncalibrated"`）在 |
| zj-dp-driven-skill-design.md:598 | file_anchor | `test_dp_driven_metrics.py:53` | 显式改写。`test_dp_driven_metrics.py:53,111,178,224` 锚零漂移（新测试全部追加式）。 |
| zj-dp-driven-skill-design.md:598 | test_anchor | `test_dp_driven_metrics` | 显式改写。`test_dp_driven_metrics.py:53,111,178,224` 锚零漂移（新测试全部追加式）。 |

> 判别口径：`被否决/旧pair/本项不动…` 类在 ±2 行窗口内出现理由词（破…锁/掩盖/异质/假绿/代价/冲突/注定…）→ 判 **promote**，否则 **burn**。设计页 §10(第600行起) 的锚点与 Phase 账记为合法索引、不报；`[定稿·已实现]` 状态注记按 #325 对 design 页豁免、不报。
