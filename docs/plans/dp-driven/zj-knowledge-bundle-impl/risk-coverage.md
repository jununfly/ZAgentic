# Risk findings — zj-knowledge-bundle-impl (S4 处置)

## F1 — #31 验收覆盖缺口（observation）
`test_31_exit_code_contract` 名义覆盖设计 §5.4 #31，但实际只断言 audit exit 1 与 rebuild exit 0；#31 还要求 `curate`/`verify` 业务失败 → exit 2 且无 `ERROR:`。S3 修 setup 时未补此分支。处置：补两条断言（verify 缺 config、curate 坏 repo-root），机械锁定 exit 2 + 无 ERROR:。

## F2 — runtime closure 从未验证（observation）
引入 `scripts/_core.py` + 四 CLI 后，`closure-lint` 门禁（S4.2）从未在改动后跑过。处置：`check-skill-runtime-closure.py --repo .` → 实测 0 ERROR / 0 WARN，确认外部路径仅存在于 `--repo-root` 运行时参数。

## F3 — dangling 8 条 plan prose WARN 的认知偏差（observation）
S1 把这 8 条解释为「S2/S3 待测文件尚未生成，符合预期」。S2/S3 完成后复测：WARN 仍在。根因是 plan 页用相对路径（`references/opm-contract.md`、`tests/*.py`）指向 skill 目录，路径基准是 plan 所在目录而非 skill 目录，故永远 WARN——属结构性 WARN，不是缺陷、也不随文件生成而消失。处置：更正认知，不改代码（冻结 plan 不原地改）；记入 diff.jsonl 供 debrief 消费。
