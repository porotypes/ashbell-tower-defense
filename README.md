# 灰烬钟谣 · Ashbell

> 从一座火塘，到一整座城。每次敲钟，都有人回答。

中世纪欧洲风格的单机魔法塔防。玩家守的不是六张换皮地图，而是虚构的暮榛河谷：几代人把最初的火塘守成村落、堡寨、修院驿路、商贸城镇和城墙都邑。敌人有厚甲、空袭和断供等不同威胁；来路可预判，布防以不强制唯一解为设计目标。美术采用超写实材质与电影光影，攻击靠可辨认的动作、边界与命中反馈，不靠大面积白屏。

**L01「火塘边」已有 Windows x64 三波试玩包。** 本仓库提供设计、制作规范和评审记录，客户端、工程资产和实机录像保存在本地。 在弯曲的猎径旁自由选址，比较先接敌、交叉火力和篝火供给。[实机评审](Demo/Review.md#先看实机)记录了同屏出现的投石击倒、落火焦化与随风上升的余烟。启动和操作见[试玩说明](Demo/README.md)。试玩沿用正式制作标准。当前战斗已做自动回放，模型与材质、性能仍需返工，真人操作与辨听待验。详见[验收记录](integration/Acceptance.md)。

**评审入口**　[关卡与等级成长](systems/Progression.md) · [世界、人物与故事主线](story/01-world.md) · [逐关剧本](story/02-script.md) · [战斗系统](systems/01-rules.md) · [开发手册](engineering/Development.md) · [音频](audio/README.md)

| 我想看 | 去这里 |
|---|---|
| Windows L01 试玩、两种布防模式和复现步骤 | [试玩说明](Demo/README.md) · [试玩评审](Demo/Review.md) |
| 游戏核心卖点、玩法取舍、修院钟击概念图 | [总设计](integration/Design.md) |
| PC/主机竞品优缺点、目录普查、抽验与评价反例 | [PC/主机市场](market-pc/README.md) · [逐作比较](market-pc/comparisons.md) |
| 移动/浏览器塔防和跨时代近邻 | [移动与网页市场](market-mobile/README.md) · [逐作比较](market-mobile/comparisons.md) |
| 六代人物、故事反转、逐句台词和剧情触发 | [叙事设定](story/01-world.md) · [18 关剧本](story/02-script.md) · [演出接入](story/03-runtime.md) |
| 逐关路线、选址参考、可选目标、分波敌人、六幕地图册 | [关卡导演手册](levels/README.md) · [逐波部署与换防](levels/Deployment.md) · [机器配置](levels/Campaign.json) |
| 玩法、供给、守火谱、两槽法术、战斗和存档规则 | [系统规则](systems/01-rules.md) |
| 每座建筑的选择与分支、敌人/首领、数值和试算 | [建筑](systems/02-buildings.md) · [敌人](systems/03-opposition.md) · [试算与验收](systems/README.md) |
| 18 关场景建模、材质、光影、动作、特效与画质预算 | [美术总纲](art/README.md) · [光影](art/lighting.md) · [材质规格](art/materials.md) · [人物和建筑](art/cast-buildings.md) · [FX 时序](art/effects.md) · [美术验收](art/qa.md) · [音频](audio/README.md) |
| 六幕声音、混音、40 个战术事件和音频验收 | [音频制作](audio/README.md) · [40 项战术音频](audio/cues.md) |
| Windows 技术方案、阶段里程碑、目标机、交互与验收 | [开发方案](engineering/Development.md) · [交互验收](engineering/UX-and-QA.md) |

## 完整战役设计范围

- **6 幕 × 3 关，111 波。** 敌人沿预告的路线行进。玩家在合法空地自由建造，不能用建筑堵路或迫使敌人改道。波前选址和分配供给，波中用目标优先级和有限法术救险。断供的阵地仍可工作，粮材按波发放。
- **18 种建筑、18 种敌人、6 种主动法术。** 普通建筑有可比较的分支。每幕末关的最后一波以单一头目检验该幕机制，其他波次按配置配伍。命中和预警由战斗时间表驱动，画质或音量不能改变结果。
- **市场广度有边界。** Steam 塔防标签目录 5,870 条包含套装、未发售和混合类型；浏览器目录样本 411 条。逐作分析为 PC/主机 56 项与移动/网页 70 项，另外有 PC 长尾抽验。不同端、不同产品、标签候选与分析样本不可相加为全球塔防数；未声称逐款玩过。

变更直接维护对应主线规格：玩法与出招改战斗系统，关卡改波表与生成手册，视听改美术与音频手册，实施与放行改开发方案。历史变更查提交记录，不另维护一份规则补丁。

## 本地检查

在仓库根目录用 Python 3 执行下列命令（仅标准库）。它们检查战役原表、台词触发、跨表 ID 和简化数值。原表的折线与 P 编号用于复算，L01 可加 `-AshClassic` 复现。自由选址的地物净空、实战和存档须另跑 [UE5 客户端回归](Demo/README.md)，其余 17 关尚未完成实机验证。

```sh
python3 levels/validate.py
python3 story/verify_story.py
python3 systems/guardrail.py levels/Campaign.json --check
python3 integration/check_design.py
python3 systems/boss_review.py levels/Campaign.json
python3 art/check_scenes.py
```
