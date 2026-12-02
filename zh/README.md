# Wishes of Tomorrow 中文化补丁

把 [rh-hideout-chinese/pokeemerald-expansion](https://github.com/rh-hideout-chinese/pokeemerald-expansion)
已有的中文译文复用到 [Wishes of Tomorrow](https://github.com/jmaloney95/Wishes-Game)。

**只做“白拿”，不翻译新文本。** 英文原文与 pret/pokeemerald 逐字一致的条目才会替换，
所以不会出现 NPC 说中文、内容却对应旧台词的情况。Wishes 原创剧情和
The Mega Dimension 新内容保持英文。

## 覆盖范围

| 类别 | 覆盖 |
|---|---:|
| 地图脚本 | 13,483 条（约 48%） |
| data/text | 7,273 条（约 80%） |
| C 源码菜单/系统文本 | 1,462 条 |
| 战斗消息 | 586 条 |
| 宝可梦/招式/道具/特性名 | 3,467 条 |

合计约 2.6 万条。系统 UI、菜单、战斗、背包、图鉴名词大部分是中文；
原创剧情、Mega Dimension 新内容、图片文字仍是英文。

## 补丁怎么用

自动构建发布的是 **“英文版 Wishes → 中文版”** 的 BPS：

1. 用自己的原版美版绿宝石 ROM 打官方 v1.3.2 补丁，得到英文版 Wishes。
2. 再打本仓库 Release 里的 `wishes-zh-<版本>.bps`。
3. 得到中文版。

本地也可以生成“原版 → 中文”的一步补丁（需要原版 ROM，仓库不提供）。

## 自动跟随上游

`.github/workflows/build.yml` 每天检查上游新 tag：

1. 编译英文版基线；
2. 运行 `zh/prepare.py` 应用中文框架和白拿文本；
3. 重新编译中文版；
4. 用 flips 生成 BPS 并发布 Release。

上游只改文本时不会冲突；如果改了 `src/text.c` 的结构，构建会失败并告警，
需要更新 `zh/prepare.py` 里的三处锚点。
