# 子决策 3 裁决 [zj 2026-12-05 20:26]：develop-guides 预置逐次问

- 跑 `/zj-repo-init` 时，「是否预置 develop-guides」作为**一次显式决策**问 Human；不静默装上，
  不设静默默认（既不默认开，也不默认关）。
- 沿用 zj-repo-init 既有纪律：一次一个决策 + 写前展示 draft + Human 确认后才写。
- 与子决策 2 的区别：子决策 2 管「什么条件下能装」（豁免 map 前置），本条管「要不要装」。
- 对 design.repo-init-skill 的影响：§3 控制流的第二个决策从 2 个变 3 个（tracker / triage labels /
  develop-guides 预置），§2 interface 表的第四 surface 是条件写入（Human 确认才写）。
