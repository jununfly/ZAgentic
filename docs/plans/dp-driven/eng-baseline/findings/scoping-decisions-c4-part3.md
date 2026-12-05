# 子决策 2 裁决 [zj 2026-12-05 20:16]：develop-guides 预置豁免“无 map 即停”

## 裁决：A —— develop-guides 预置不受“无 doc map 即停”硬前置约束

- 该前置原仅存在于 `skills/engineering/zj-repo-init/SKILL.md:31`（无 ADR / 测试 / 设计页钉死），
  是可裁决的设计点。
- zj-repo-init 仍**不创建 doc map、不改 doc-map 结构**（归 `/zj-docs-ontology`），边界不变。
- 变的只是：develop-guides 手册 + topics 可以在**没有文档地图的仓库**预置；develop-guides
  的“文档入口”章节自行说明“本仓暂无 map 时先跑 `/zj-docs-ontology`”。
- Agent skills block 中指向 map 的那段指针，在无 map 时同样写“未建立，先跑 /zj-docs-ontology”，
  不阻塞其余写入。

## 理由（吸收裁决后，原推荐 B 被推翻）

1. domain-docs 已吸收为 develop-guides 的 Agent-part topic，“指向真实 map”不再是预置前提。
2. develop-guides 是 `docs/agreements/` 下常驻手册，挂靠点是自身文件树；个人新 repo 是最需要
   它的场景，要求先建 map 会把主场景挡在门外。
3. 状态简单只是操作便利，不是实质约束。

## 对设计页的影响

`design.repo-init-skill` §5 不变式 #2（“doc map 硬前置：无 map 停在 propose 之前”）需改为：
“develop-guides 预置豁免 map 前置；其余文档系统写入仍归 /zj-docs-ontology，不隐式创建”。
