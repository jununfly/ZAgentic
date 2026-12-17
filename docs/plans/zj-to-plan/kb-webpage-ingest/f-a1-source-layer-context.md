# F-A1 源层修复 — task context（form-③ derived_from_finding=0）

来源：finding 0（`e2e-findings.md` F-A1）经 `/zj-grilling` Q1–Q7' 收敛（2026-12-17）。
本文件是新 task 的 `context-md`，冻结验收锚；执行期偏差走 mod/diff 两日志，不原地改写。

## Know Why（zj 的原始裁决）

zj 反驳"材料外置即修复"的初始方案，明确**原始物料作为源留存**：

1. bundle 制品对 Human readiness 不友好，加工后的原始物料可解决。
2. 生产程序升级后，要更新 bundle 制品需从原始物料重新生产一次。
3. 原始物料需更改时，同样要从原始物料重新生产制品。

架构翻译：bundle 制品是"编译产物"，原始物料是"源"。这与 skill 自身编译隐喻
（`curate` 从结构派生 OPL/Mermaid，结构权威）一致——往上推一层。

## 收敛裁决（Q1–Q7'）

| Q | 决定 |
|---|---|
| Q1 | **B** 源留存（推翻"材料外置"） |
| Q2 | 因 Q1=B 失效（前提被推翻，明示不静默略过） |
| Q3 | A 源只做轻度清洗（去广告/导航），**不做 OPM 切分**——源职责是"足以重建"，制品职责是"对人/Agent 好用" |
| Q4 | A `sources/<slug>.raw.md`，`type: source-raw`，**正规 entry**（带合法 frontmatter，被 audit/verify/缓存覆盖），不排除、不改 `entries()` 规则，守"根下皆 entry"不变量 |
| Q5 | A+C `ingest --from-raw` 从源重编译出 fulltext + assets；`verify` 比对 raw sha256 与 fulltext 元信息块，不一致 → 提示"制品过期需重编" |
| Q6 | A 共享 `sources[].id`（`src-<slug>`）+ fulltext 正文元信息块写 `raw_ref: sources/<slug>.raw`（写正文、不进白名单） |
| Q7' | A 当前 carrier form-③：`dispose finding 0` → `task add --derived-from-finding 0`，不另开 carrier |

## 关键事实（已核实，不需重查）

- `audit` 只要求 `type` 存在 + 字段在白名单（`OKF_TOP_FIELDS`），**未知 type 值放行**
  （契约 "unknown types are accepted"）→ `type: source-raw` 天然合法，**无需改审计规则**。
- F-A1 现象：材料 `.md` 落在 bundle 根内且无 frontmatter → `entries()` 扫到 → `missing type` ERROR。
  Q4=A 后材料以 `source-raw` 正规 entry 形态落 `sources/`，root 内不再有裸 `.md` 材料 → F-A1 消失。

## 影响面

- 新裁决 **#30**（源层 source-raw + 正规 entry）/ **#31**（`--from-raw` 重编译 + verify 过期检测），
  从 §7.1 当前最大 #29 起（已核实）。
- `ingest.py`：新增 `--emit-raw`（抓取产物落 `sources/<slug>.raw.md`，轻度清洗 + 图片清单 +
  元信息块）+ `--from-raw`（读 raw → 重出 fulltext + assets）；raw_ref 写 fulltext 元信息块。
- `verify.py`：比对 raw 的 sha256 与 fulltext 元信息块 sha256，不一致输出"制品过期"提示（非 ERROR，
  advisory——tier/freshness 不落字段的既有纪律保持）。
- 契约：`bundle-contract.md` 加 source-raw entry 形状 + raw_ref + 重编译语义；`SKILL.md` 动作表
  加 `ingest` 的两个模式说明（仍算一个刀）；`design.md` §7.1 + §8.6 回灌。
- 测试：红测先行——raw entry 合法 audit、`--emit-raw`/`--from-raw` 幂等、sha256 过期检测、
  F-A1 回归（root 内无裸材料 .md → audit 0 ERROR）。

## 边界（Non-goals）

- 不改 `entries()` 扫描规则、不改 `persisted_fields` 白名单（16 字段冻结）、不改 exit code 码表。
- 不做图片语义分类（那是 F-A2 / 图片标注协议，另一 finding，不混进来）。
- 不把 `--from-raw` 暴露为新公开刀（仍归属 `ingest` 的模式，避免刀数量膨胀）。
- verify 的过期提示是 advisory，不写字段、不落缓存列（守 trust tier 纪律）。
