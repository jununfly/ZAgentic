# 图片标注协议（ticket 17 Human 交互产出，2026-12-17）

来源：zj 对 ticket 17「语义判断」问的直接裁决。核心原则：

> **不是所有图片都有意义。图片语义分类适合在过程中由 Human 标注；AI 自动标注 ROI 低，
> 且各家模型的召准率优化存在瓶颈。标注完成后再继续处理。**

这与裁决 #26「语义判断留 Human/Agent、不机械化」一致——本协议是 #26 的具体化，
不是推翻：把"留 Human 判断"变成有明确标签体系 + 处理动作的标注步骤。

## 三类标签与处理动作

| 类别 | 判定标准 | 处理动作 | zj 给的示例 |
|---|---|---|---|
| A. 装饰图 | 纯美观装饰，无信息 | **丢弃**，不进 bundle | `https://mmbiz.qpic.cn/sz_mmbiz_png/DthwRd8vvp37zPmkUjhDN4tYXic0wFXPp2HSqgiaynak5nibibPLwVNUILWKuheS8q8liaWnZ5ib8GEMszWLT2Lep0yialCicSLia2VsOBUWRXLKhKQU/640?wx_fmt=png&from=appmsg&tp=webp&wxfrom=5&wx_lazy=1#imgIndex=2` |
| B. 信息图 / 效果展示 | 图本身即信息：呈现多要素关系、结构，或所见即所得的效果展示 | **保留原图**资产 + 正文相对路径引用 | 关系图 `#imgIndex=4`：`https://mmbiz.qpic.cn/mmbiz_jpg/DthwRd8vvp3UKFrzvR4bdWnU0mUFESSrrlPeMiaJAYwZjmIiajRXxkzjtwo7Be2tBxtJzn3ib1cIbfZ8ibWqMQlD5tKRccQjn42V2J5xbgTDSQo/640?wx_fmt=jpeg&from=appmsg&tp=webp&wxfrom=5&wx_lazy=1#imgIndex=4`；效果展示 `#imgIndex=41`：`https://mmbiz.qpic.cn/mmbiz_png/DthwRd8vvp3jdCcuRcR1ZLzH8pYSiaamzSw9QE6ib9ia7OicxicPBiapcPmfwiaWPRXFCk5zrZibnNVb9NQHkDSzSwbGfvlFVT2S2SrNWSUutXKfJO8/640?wx_fmt=png&from=appmsg&tp=webp&wxfrom=5&wx_lazy=1#imgIndex=41` |
| C. 表格图 | 内容是表格，图这个载体形式无意义 | **转成 markdown 表格**替换图片，不保留原图 | `#imgIndex=5`：`https://mmbiz.qpic.cn/mmbiz_png/DthwRd8vvp1V1VEhHJV9y044HLMfCFMo52n4ZUIhfMyMbevBtg0shr9gwvPdNvuHdXUwKsuvdGF6v7LXnR8nQqWlpbPJk3affh2JxWRCKNI/640?wx_fmt=png&from=appmsg&tp=webp&wxfrom=5&wx_lazy=1#imgIndex=5` |

四类原始描述归并成三种处理动作：丢弃 / 保留 / 转换。判定权始终在 Human。

## 对流程的影响

当前入口收敛链是 `check-input → ingest → curate`。本协议要求中间插入 Human 标注步：

```
抓取（通用工具，产出正文 + 图片清单）
  → check-input（机械预检，输出待确认清单含图片项）
  → ★ Human 标注每张图：A 丢弃 / B 保留 / C 转表格
  → ingest（按标注执行三种动作）
  → curate → audit → verify
```

## 对 F-A2 finding 的影响

F-A2（端到端"资产断链 ERROR"无法触发）的根因之一是 WebFetch 抓纯文本、图片引用缺失。
zj 的裁决把图片处理从"AI 自动判断"改为"Human 标注驱动"，因此：

- 图片清单必须由抓取侧提供（带 URL / #imgIndex / 上下文位置），供 Human 逐张标注——这是抓取工具的产出契约问题；
- `ingest` 需接受标注结果，按 A/B/C 执行丢弃/保留/转表格；裁决 #27 的 assets 断链 ERROR 只在 B 类（保留原图）路径上有意义；
- 这套标注协议 + ingest 扩展属**新设计切片**，不在当前 `plan.kb-webpage-ingest` 范围；需另开 §7.1 裁决 + 新 Plan。

本文件是该切片的输入材料，不就地扩展当前 Plan。
