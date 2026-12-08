---
doc-kind: agreement
authority: primary
authority-id: agreement.develop-guides-baseline-entry
model-elements: [entity.agreement, rule.baseline-entry-repo-init]
---

# Baseline 预置唯一入口：zj-repo-init

> zj 明确指定（2026-12-05）：「repo 预置软件工程 baseline（最佳实践模板 + Human-Role-PlayBook）」
> 的执行入口是 **zj-repo-init**——扩展其写入面，不得另起独立的安装/预置脚本。
> 本页由 dp-driven run `eng-baseline` 的 guardrail finding promote 而来（§5.3）；
> 原过程页随 carrier closeout 删除（过程材料不入长期引用，ADR 0010）。

## 规范性约定

1. **必须**通过 `zj-repo-init` 预置 engineering baseline；不得另起独立的 baseline 安装/预置脚本。
2. `zj-repo-init` 的写入面从三 surfaces 扩为四 surfaces（+ engineering baseline：最佳实践 +
   Human-Role-PlayBook）；第四 surface 逐次询问、不设默认、Human 拒绝则不写。
3. `design.repo-init-skill`（`docs/designs/engineering-best-practice/zj-repo-init-skill-design.md`）须与本约定同步：
   §2 interface 表含第四行、§5 不变式与 §7 边界反映第四 surface。
4. develop-guides 模板随 `zj-repo-init` 自带分发；普通用户的安装路径只覆盖 `skills/`，
   维护者树（`maintainer/`）另走 `scripts/link-maintainer-skills.sh`——这是**安装通道**的分离，
   不构成"另起 baseline 预置入口"（预置到目标仓库的入口仍是 zj-repo-init）。

## 消亡条件

仅当 zj 显式改判入口时 force-retire（例如改由新蒸馏 skill 直接预置目标仓库）。
本约定**不是**"预置是否默认开"的裁决——那是 C4 scoping 决策，与本入口约束正交。

## Source map

- 权威来源：zj 口述 2026-12-05（scoping C3/C4）。
- 落地证据：`../../skills/engineering/zj-repo-init/SKILL.md` §Process；
  `../designs/engineering-best-practice/zj-repo-init-skill-design.md` §2/§3/§5。
