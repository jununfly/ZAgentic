# Task E — zj-repo-init 扩展与既有契约迁移

## 目标
把 `zj-repo-init` 从三 surfaces 扩为"三协议 + 条件性第四 surface（develop-guides 预置）"，
并同步迁移受影响的既有契约。这是用户补充的 baseline-entry guardrail（finding #0）的落地。

## 已裁决约束
- 第四 surface = develop-guides 预置，**逐次问、不设默认**（子决策 3）；
- **豁免"无 map 即停"硬前置**（子决策 2）——develop-guides 可在无 doc map 仓库预置；
- **吸收 agent-workflow**（C4-2）：develop-guides Agent part 纳入三协议内容；
- 命名 `develop-guides`，渐进式暴露形状（手册 + topic 文件）；
- 不创建/不改 doc-map（仍归 `/zj-docs-ontology`）。

## 受影响契约清单（finding #4 影响表）
1. `skills/engineering/zj-repo-init/SKILL.md`：四阶段控制流、决策从 2→3、写入面、模板
   （新增 develop-guides 手册 + topic 模板；旧三协议模板的去留按吸收形态定）；
2. `zj-triage`（SKILL.md:46 / A-ONLY.md:22）：指针/读取路径迁移；
3. `zj-to-tickets:13` / `zj-to-spec:11`：setup 指针文字不变（仍指 skill），核对配置内容位置；
4. `docs/designs/zj-repo-init-skill-design.md`（design.repo-init-skill）：§2 interface 表、§3
   控制流、§5 不变式 #2（改写为豁免）、§7 边界、§8 验证——全部同步；
5. 存量 repo 迁移形态（旧 `agent-workflow/` 删旧/兼容层）+ develop-guides 模板源在 ZAgentic
   仓的落位（维护者树 vs skill 自带）——执行期决策，落地时显式裁决并记入 finding。

## 完成定义
上述 4 个既有文件更新完毕，5 号两个执行期决策有明确 finding 记录；docs 校验（extract /
validate / dangling-refs / ontology tests）全绿。
