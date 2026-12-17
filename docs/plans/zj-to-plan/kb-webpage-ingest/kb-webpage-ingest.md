---
doc-kind: plan
authority-id: plan.kb-webpage-ingest
status: frozen
created: 2026-12-16
source_approach: zj-grilling design tree (2026-12-16, Q1-Q9 settled)
---

# Plan: KB webpage ingest — 网页全文+图片存档进 knowledge-bundle

## Context / Background

来源：2026-12-16 `/zj-grilling` 收敛的设计树（Q1–Q9 全部 settled），把"AINMM 策展后想回看原文、且网页可能过期"这个真实需求产品化到 `zj-knowledge-bundle`。下游执行链：`zj-to-plan`（本文）→ `zj-to-tickets` → `zj-dp-driven` → `zj-debrief`。

已查证的事实基线（不需重新验证）：

- 设计权威 `design.knowledge-bundle-skill` §7.1 裁决表实际到 **#24**（`docs/designs/zj-knowledge-bundle/design.md:444`）；SKILL.md 第 15 行"frozen, 20 settled decisions"是过时措辞，需顺带修正。新增裁决从 **#25** 起。
- 现行裁决把抓取全文定义为"临时材料，非 SoT"（`the-life-of-a-webpage.md` S1/S2），source entry 只冻结摘要/大纲/关键数据，不含全文。Q1=A 明确翻这条。
- feedback F-01（curate 输入被误解为 raw material）/ F-03（缺网页 URL 直接摄入引导）开放中（`feedback.md:27,29`）。
- design.md 对 `image/binary/asset/图片` **零命中**——二进制资产是全新空区，非既有约定。
- `audit` 的 broken-link regex `\[[^\]]+\]\(([^)]+)\)` 会命中 markdown 图片语法（alt 文案 + 相对路径形式），缺图只 WARN 不 ERROR；隐藏目录（`.raw/` 等）被 `entries()` 跳过（隔离副本实测：普通目录 `.md` → `missing type` ERROR，隐藏目录 → 不扫）。
- `curate.py` 只读入口 bundle 内 entry 的 frontmatter + `graph.opm.yaml`，不读网页、不建模；裁决 #15 原文"不做可视化渲染器"，与入口收敛不冲突。
- `--repo-root` 必须 Human 运行时传入、不写死（裁决 #14）；ingest 默认推导仅限 bundle 内相对路径，不得触碰 repo-root。
- 冻结契约：`persisted_fields` 白名单 16 字段，任何新增持久化字段必须先登记 §1.4（裁决 #17），本次新信息全部写正文/独立文件，**不动白名单**。
- 目标 bundle（运行时数据，非本次改动对象）：`/Users/bilibili/Documents/SyncthingDrive/zagentic-kb`。

## Goals

1. 新增 `ingest` 刀：接收通用工具已抓取的 clean markdown + assets 目录，默认推导 bundle 内相对路径，落盘 `sources/<slug>.md`（源，已有）+ `sources/<slug>.fulltext.md`（全文，一等 entry），网页过期后全文可回看。
2. 有意义图片作为二进制资产进 bundle 子目录，fulltext 用相对路径引用；`audit` 对 `assets/` 内缺图升级为 ERROR（外部 URL 断链仍 WARN）。
3. 新增 `check-input` 预检：机械项失败 → exit 2 + stderr 逐条给出文件/字段/修复建议；语义项（图是否有意义、正文是否截断）输出"待确认清单"，不自动裁决。
- 验收锚点：机械失败可脚本判定、语义判断留在 Human；"显式正确提醒"= 失败时 exit code + 具体定位 + 可执行修复指引三者齐备。
4. 入口收敛为 `ingest → curate`：SKILL.md 的 curate 输入描述从"raw material"改为"已落盘 entry + graph"，消除 F-01 认知成本；`curate.py` 行为不变（仍只读落盘 entry）。
5. 契约与文档同步：design §7.1 新增裁决 #25–#29，§2.3 动作表四→五，§8 回灌；feedback F-01/F-03 标记 addressed；`the-life-of-a-webpage.md` S1/S2 更新；修正"20 decisions"措辞为 #24 之后的准确表述。
6. 全绿回归：skill unittest 全绿（现状 91 测试，anaconda3 python3）、closure gate 0 ERROR/0 WARN、docs-dangling-refs 0 link ERROR、docs-ontology validate 无新增阻断。

## Non-goals

- **不在 skill 内封装网页抓取**（Q2/Q6=b）：无 HTTP/浏览器/反爬/动态渲染，抓取交给通用工具（WebFetch/浏览器）；skill 只接收已抓材料。
- 不让 `ingest` 自动判断"哪些图片有意义"或"正文是否被截断"——语义判断留 Human/Agent（feedback §2.1 明确排除项）。
- **不改 `persisted_fields` 白名单**（16 字段冻结）：sha256 / 抓取时间 / URL 版本等写正文元信息块，不进 frontmatter，不新增顶层字段。
- 不动 `--repo-root` 契约（裁决 #14）：默认路径推导只针对 bundle 内相对路径；repo-root 仍 Human 传入。
- 不改 `curate.py` 渲染逻辑与已冻结的裁决 #1–#24 语义（除 #25–#29 新增）；不碰 B-route 内部库表面（provider/evaluate/e2e/harness_rules）。
- 不 commit / push（除非 Human 显式触发）；不修改真实 bundle `zagentic-kb` 的现有 10 个 entry 内容（本次只交付能力）。
- 不做可视化渲染器（裁决 #15 保留）；不引入 WorkBuddy library 集成 / export / client adapter。

## Scope / Impacted Files

Skill 源仓（`ZAgentic/skills/productivity/zj-knowledge-bundle/`）：
- `SKILL.md` — 动作表加 `ingest`，curate 输入描述改"已落盘 entry + graph"，裁决数措辞修正， Know-Why 补"资产是 text tree 附属非 entry"。
- `references/bundle-contract.md` — 新增"source-archive / fulltext entry"小节：entry 形状（type 值、正文元信息块字段约定、assets 引用语法）、check-input 失败语义、与 OKF 子集的关系。
- `references/opm-contract.md` — **仅确认**：persisted_fields 白名单 16 字段不变（无需改动，测试断言其不变）。
- `scripts/ingest.py`（新）— 默认路径推导、落盘 fulltext entry + 注册 assets、幂等重入。
- `scripts/check_input.py`（新）— 机械校验 + 待确认清单输出。
- `scripts/audit.py` — assets 内引用缺失 ERROR（复用 `_core.audit_bundle`；区分内部 assets vs 外部 URL）。
- `scripts/_core.py` — 如需共享路径推导/校验判据则加纯函数（不改白名单、不改 trust/freshness 语义）。
- `tests/_fixture.py` — 扩展 fixture：`write_fulltext` / `write_asset` / `set_input_dir` 等构造入口。
- `tests/test_ingest.py`、`tests/test_check_input.py`、`tests/test_assets_audit.py`（新）— 每断言主题一条测试，走 CLI seam（subprocess）驱动。

Design / docs（`ZAgentic/docs/`）：
- `designs/zj-knowledge-bundle/design.md` — §2.3 动作表四→五、§7.1 新增 #25–#29、§8 回灌实施记录。
- `designs/zj-knowledge-bundle/feedback.md` — F-01/F-03 状态改 addressed（指向新刀）。
- `designs/zj-knowledge-bundle/the-life-of-a-webpage.md` — S1/S2 更新（全文升格为 SoT），复用剧本第 2 步改用 ingest。
- `designs/zj-knowledge-bundle/evaluation.md` — 新增 UC（ingest 一个网页 + 图片）对应断言。

安装副本（三处，按既定"删-重装"规则）：`~/.workbuddy/skills/zj-knowledge-bundle`、`~/.codex/skills/zj-knowledge-bundle`、`~/.claude/skills/zj-knowledge-bundle`。**禁止** `scripts/link-skills.sh`（先 rm -rf 会重建非本仓技能）；用 git archive + rsync + sha256 逐文件比对。

## Implementation Steps

- [ ] **S1 — design §7.1 落裁决 #25–#29**（先裁决后代码）。新增五行：#25 全文=一等持久化 entry（翻非-SoT 旧裁决）；#26 图片资产进 bundle 子目录、相对路径引用、meaningful 判断留人；#27 assets 内缺图 ERROR / 外部 URL 断链 WARN；#28 check-input 机械失败 exit 2 + 修复建议、语义项出待确认清单、不自动裁决；#29 ingest→curate 入口收敛、路径默认推导限 bundle 内相对、repo-root 仍 Human 传入。同时 §2.3 动作表四→五、修正"20 decisions"措辞。
  - verify: `grep -cE '^\| 2[5-9] \|' docs/designs/zj-knowledge-bundle/design.md` → 5；`grep '\| 15 \|| \| 16 \|' SKILL.md` 无过时措辞；dangling-refs exit 0。

- [ ] **S2 — 红测先行**：新建 `tests/test_check_input.py` / `tests/test_ingest.py` / `tests/test_assets_audit.py`，至少覆盖：机械缺字段 → exit 2 且 stderr 含定位与修复字样；无输入 → exit 2；assets 缺图 → audit exit 1 + `ERROR:`；外部坏 URL → audit exit 0 + WARN；默认路径推导落在 `sources/<slug>.fulltext.md`；幂等重入无重复 entry；图片不被当 entry（checked 不含资产）。实现前全 RED。
  - verify: `cd tests && <anaconda3>/python3 -m unittest test_check_input test_ingest test_assets_audit` → 全部 FAIL/ERROR（红态成立）。

- [ ] **S3 — 实现 `check_input.py`**：机械判据 = 输入文件存在/可读、必需正文元信息块字段齐、assets 引用路径可达、URL 与 source 匹配、正文非空；失败 `exit 2` + stderr 逐条 `<path>: <problem> → <fix>`；语义项写 stdout "待确认清单"（命中"图片/截断/清洗"等启发标记时提示人工核对，不判失败）。
  - verify: S2 红测中 check_input 部分转绿；手工构造缺字段输入 → stderr 含 `→` 修复建议且 exit 2。

- [ ] **S4 — 实现 `ingest.py`**：参数 `--repo-root`（必填，Human）、`--url`、`--fulltext`（已抓 clean md）、`--assets`（可选目录）、`--slug`（可选，缺省由 URL 末段推导）；默认落点 `sources/<slug>.fulltext.md` + `sources/<slug>/assets/`，均为 bundle 内相对路径；frontmatter 按白名单生成（`type`/`sources`/`generated`/`stale_after`），sha256+抓取时间+URL 写正文元信息块；幂等（重入覆盖而非重复建 entry）。
  - verify: S2 ingest 红测转绿；对临时外部 git 仓跑 ingest → `audit` checked +1 且 0 ERROR；重跑 ingest → checked 不变。

- [ ] **S5 — `audit` assets 缺图升级 ERROR**：在 `_core.audit_bundle` 区分 markdown 链接目标：以 `assets/` 开头或指向 bundle 内已知资产目录且文件不存在 → ERROR；http(s)/# 开头 → 保持 WARN。新增判据进 §1.4 口径行（不进 persisted_fields 白名单）。
  - verify: S2 assets_audit 红测转绿；旧 91 测试无回归（外部断链仍 WARN 的既有断言不变）。

- [ ] **S6 — 契约/文档同步**：`SKILL.md` / `bundle-contract.md` / `feedback.md` / `the-life-of-a-webpage.md` / `evaluation.md` 按 Scope 更新；`bundle-contract.md` 新增 source-archive 形状与 check-input 失败语义。
  - verify: `docs/ontology/` 的 `extract.py > graph.json && validate.py` 无新增 ERROR（graph.json gitignored）；`docs/ontology/tests/` 绿；dangling-refs exit 0。

- [ ] **S7 — 全量回归 + 三副本同步**：91+ 新测试全绿；closure gate 0/0；dangling 0 link ERROR；按 sha256 逐文件同步三副本并比对一致。
  - verify: `unittest discover`（根 + `cd tests` 各一次）Ran ≥91 OK；`check-skill-runtime-closure.py` 0 ERROR/0 WARN；三副本 `shasum -a 256` diff 为空。

## Risks & Edge Cases

- **默认路径 vs 裁决 #14 张力**：默认推导仅限 bundle 内相对路径；`--repo-root` 缺失/非法必须显式报错，绝不猜测或写死。测试覆盖"无 repo-root → exit 2"。
- **图片使 bundle 非纯 text tree**：可控扩展——`entries()` 只扫 `.md`，资产文件（png/jpg）不进 OPM 图；`tree_digest` 会把资产字节计入指纹（正常）。design 需写明"资产是 text tree 附属，不是 entry"。
- **assets ERROR 误伤**：仅对 bundle 内已知资产目录的缺失升级 ERROR；外部 URL / `#` 锚点仍 WARN，避免把不可控外链判成库损坏。
- **schema_version 不动**：本刀不 bump schema（新增是 entry 与资产，非渲染模板变化）；若未来需 bump 另开裁决。
- **exit code 语义**：check-input 机械失败走 exit 2（运行时/输入异常，不输出 `ERROR:`），与 audit 的 exit 1（`ERROR:` 校验失败）严格分离，调用方据码分支；不得混用导致假绿。
- **slug 推导冲突**：URL 末段相同（不同文章）导致落点覆盖 → ingest 检测目标已存在且来源 URL 不同时报错要求显式 `--slug`。
- **三副本同步坑**：本机 safe-delete shim 的 `rm -rf` 会毁 `.git`；用 `mv` 备份 + `rsync -a --exclude __pycache__ --exclude '*.pyc'` + 逐文件 sha256，禁 `link-skills.sh`。副本测试禁止并行（harness 固定临时路径互踩）。
- **工具链**：skill unittest 用 anaconda3 python3（PyYAML）；unittest 输出走 stderr、`discover -s .` 不进 `tests/`（根 + `cd tests` 各跑一次）；git 用 `env -u NODE_OPTIONS git`。

## Verification / Test Plan

C 阶段（本 Plan 的验收锚，逐条对证据）：

1. `cd <skill>/tests && /Users/bilibili/anaconda3/bin/python3 -m unittest discover -s .` → Ran ≥ 91, OK（含新增 ingest/check_input/assets 三组）。
2. `/Users/bilibili/anaconda3/bin/python3 /Users/bilibili/.workbuddy/skills/zj-knowledge-bundle/scripts/audit.py --repo-root <temp-bundle>`（含 ingest 产物）→ `checked: N+1`、exit 0、无 ERROR。
3. assets 缺图探针：删掉一个被引用的 `assets/*.png` → audit exit 1 + `ERROR:` 含该资产路径；外部坏 URL 探针 → exit 0 + WARN。
4. check_input 探针：缺 `generated` / 正文空 / URL 不匹配 → 各 exit 2 + stderr 含 `<path>: <problem> → <fix>`；待确认清单在 stdout 出现且 exit 0。
5. `grep -cE '^\| 2[5-9] \|' docs/designs/zj-knowledge-bundle/design.md` = 5；SKILL.md 动作表含 `ingest`，curate 输入描述不含"raw material"。
6. `cd docs/ontology && <anaconda3>/python3 extract.py > graph.json && <anaconda3>/python3 validate.py` → 无新增 ERROR；`<anaconda3>/python3 -m unittest discover -s tests` 绿。
7. `scripts/check-docs-dangling-refs.py` → exit 0、0 link ERROR；`check-skill-runtime-closure.py` → 0 ERROR / 0 WARN。
8. 三副本：`diff <(cd src && find . -name '*.py' -o -name '*.md' ... | sort | xargs shasum) <(cd each-copy && ...)` → 空；`find <copy> -maxdepth 1 -type l` → 空（无符号链接）。
9. Human 交互确认：对一个真实网页（如本次 AINMM），通用工具抓 clean md + 一张有意义图 → `ingest` → `check-input` 无 ERROR → `curate` → `audit` 绿 → 图片在 bundle 内可打开、正文相对路径可达。

执行期把任何对上述锚点的偏差写进 `kb-webpage-ingest.diff.jsonl`，把对 Plan 本身的修正写进 `kb-webpage-ingest.mod.jsonl`（`source_why_what` 用上游稳定 ID：Q1–Q9 对应 `D-source-archive` / `D-fetch-boundary` / `D-clean-md` / `D-flat-entry` / `D-image-asset` / `D-asset-error` / `D-preflight` / `D-ingest-curate`，均出自本设计树）。
