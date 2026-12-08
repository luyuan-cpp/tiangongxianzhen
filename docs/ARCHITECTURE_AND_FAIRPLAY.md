# 《天工仙阵》全栈架构评估、跨端规范与良心商业化设计文档

## 1. 服务端架构评估与落地结论

### 1.1 局外平台服（基于 `xuanming-server-mmo` 零侵入隔离）
- **评估结论：非常合适，已按零侵入方式落地。**
- `server-platform/` 以 `luyuan-cpp/xuanming-server-mmo@d2e7c20ca19b669aed2e3872407e13962d6280aa` 为干净单提交基线（剔除 1.4+ GB 历史包袱），保留 `upstream` 远端与 `.upstream-base-sha`。
- 《天工仙阵》全部新增局外业务严格放置在独立目录 `server-platform/go/tg_lobby/`，**零修改上游原有文件**，后续跟进上游框架/安全/并发 Bug 修复可一键 `cherry-pick`，冲突率趋近于 0。
- **WebGL / Unity 强兼容**：全路由内置全局 CORS 预检放行（`OPTIONS` 返回 `204`），全量 JSON 协议采用扁平结构体 + 强类型数组，100% 兼容 Unity `JsonUtility`。

### 1.2 独立多人实时战斗服（不依赖原 MMO 回合制战斗服）
- **评估结论：必须独立新建，已完成纯 Go 零依赖实现。**
- 《天工仙阵》核心玩法是 **1–5 人五行弹性实时联机道家 Q 版仙阵工坊 + 塔防**（灵矿钻阵、灵脉传送带、炼器灵炉、聚灵阵枢、四类仙阵炮塔、生生不息愈阵、乾坤护盾阵、波次妖潮与联机奇遇），与 `xuanming-server-mmo` 原回合制 MMO 战斗模型本质不同。
- `server-battle/` 采用 **Go 1.24 零第三方依赖 + 20Hz 权威模拟 + 10Hz 快照广播 + 内置 RFC 6455 WebSocket（WSS/WS）**，仅通过 3 条轻量接口与平台服解耦：
  1. 建房：`POST /internal/rooms`
  2. 鉴权/断线重连票据：HMAC-SHA256 签名 `JoinTicket`（硬校验 `combat_bonus == 0`）
  3. 签名结算回调：`POST /api/v1/match/settle`（`X-TG-Signature` 验签）

---

## 2. Git LFS 瘦身与小游戏首包控制

| 维度 | 瘦身前 | 瘦身后 | 说明 |
|---|---:|---:|---|
| 正式美术仓 (`art/`) | 718.17 MB（原始发布包） | **54.17 MiB（瘦身 92.09%）** | 3,773 项接入目标 SHA-256 零失真一致；3,809 个二进制全部进 Git LFS，JSON/MD/XML 进纯文本 Git |
| 客户端仓 (`client/`) | — | **纯代码/场景/清单，0 LFS 重复** | `Assets/Art/` 由 `tools/sync_art_to_unity.py` 从 `art/` 精选同步（1,046 项 / 12.68 MiB，含 19 张本轮修复实战贴图） |
| 小游戏首包 (`core-boot.zip`) | 4.000 MiB 红线 | **2.025 MiB（通过）** | 由 `tools/build_cdn_bundles.py` 拆分为 1 个首包 + 5 个远端 CDN 分包，登记于 `StreamingAssets/cdn_manifest.json` |

---

## 3. 全主流热门平台 Unity 客户端（3 大底座 + `IPlatformService` + 主机预留）

1. **PC / 桌面端底座（Windows / macOS）**：Steam（含 Steam Deck）、WeGame、Epic Games Store、TapTap PC、itch.io；键鼠 + 手柄双输入，预留 Steamworks 登录/邀请/成就/云存档与 16:9 / 16:10 安全区。
2. **原生移动端底座（Android / iOS / 鸿蒙）**：TapTap、好游快爆、B 站游戏中心、4399、App Store、Google Play、华为/小米/OPPO/vivo/应用宝及 HarmonyOS NEXT；触控/安全区适配 + ASTC 6x6 贴图压缩。
3. **WebGL / WASM 小游戏与网页底座**：微信(`wx`) / 抖音(`tt`) / 快手(`ks`) / QQ / B 站 / 支付宝 / 厂商快游戏(`qg`) + Discord Activities / YouTube Playables / Poki / CrazyGames / Telegram Mini Apps；**严禁裸 TCP Socket**，统一 WSS/HTTPS + `TiangongPlatformBridge.jslib` 自动适配容器 Socket。
4. **主机平台预留（Switch / Switch 2 / PS5 / Xbox Series X|S）**：统一手柄映射 + `TiangongUiFocusNavigator` + 强制挂载 UGUI `EventSystem` 与 `StandaloneInputModule`。

---

## 4. 玩家体验四条硬红线与良心商业化落地（「不肝、不氪、不像上班、随时玩」）

所有规则已落地到服务端启动硬校验 (`fairplay.Validate`)、客户端安全守卫及 E2E 自动化测试中：

1. **不像上班**：`stamina_gate=false`、`daily_chore_chain=false`、`fomo_login_penalty=false`、`power_leaderboard=false`。
2. **不氪（零 Pay-to-Win）**：全库 SKU、通行证、票据与结算强制校验 `combat_bonus == 0`、`is_gacha == false`，严禁概率抽卡赌数值。
3. **不肝（随时玩、随时停）**：单局 3–12 分钟紧凑波次 + 支持随时提前结算与断线重连，长时间不上线零掉队焦虑。
4. **按端分层良心变现与四大拉收杠杆**：
   - **PC / 主机端**：低价买断本体 + **四人同行 / 五行五黑折上折礼包 (`pack_pc_coop_4pack` / `pack_pc_wuxing_5pack`)** + **房主买单全队畅玩的 0 数值内容 DLC**（`dlc_spring_jade_realm` / `dlc_artisan_chronicles`，`shares_dlc_access_with_party=true`）。
   - **小游戏与网页端**：`forced_interstitial_ads=false`；仅在自然爽点提供纯自愿激励视频（`trial_map_skin_1match` 全图皮肤单局试用、`encounter_extra_reroll` 奇遇多 1 次重随、`post_match_jade_double` 外观灵玉加倍）+ 一次性低价 **「永久免广告特权卡」(`ad_free_forever_card`)**，买断后跳过广告秒领。
   - **全平台长期营收与复利货架**：
     - **高客单价主力「全图仙阵视觉套装」**（`map_skin_spring_wealth_set` / `map_skin_qingcheng_jade_set`：仙核/钻阵/传送带/炮塔弹幕满屏换皮，支持房内一人装备全队共享视觉，0 数值）。
     - **多卷「永不过期·游历通行证」永不下架货架**（`vol1_spring_fortune` / `vol2_qingcheng_artisan`，自由切换激活卷、旧卷 XP 永久保留、绝不赛季清零）。
     - **明码标价 0 数值纯外观直购与好友赠礼**（财神皮肤、金元宝弹幕特效、春联战旗、聚宝盆 MVP 动作、金蟾头像框、联机快捷表情包、7 折组合礼盒、春节招财房间共鸣主题）。
   - **生产边缘网关与 CDN 部署模板**：随仓提供 `deploy/nginx-wss-cdn.conf`（HTTPS/WSS 反代 + CORS + `cdn-dist/` 静态长缓存）。
5. **良心拉收 V2 深化（参照 `xuanming-server-mmo` B1–B5 精华，纯平台服 `tg_lobby` + 客户端闭环，零修改服务器任何移动同步代码）**：
   - **「先玩后买」双轨 4 卷永不绝版游历书架**：每卷区分「免费轨（人人领外观灵玉）」与「¥18 典藏轨（未解锁领典藏返回 403；打满随时解锁一键全领 `tier=0`）」；书架扩深至 4 卷（新春招财 / 青城天工 / 玄水灵脉 / 离火丹炉），满卷自动顺延至下一未满卷（绝不双倍加点、绝不赛季清零）。
   - **「仙途轻享礼遇」（30 天 ¥18 / 90 天季享 ¥48）—— 零每日登录打卡**：严格 180 天叠加上限；开卡直赠纪念阵纹排面，生效期每周（UTC+8 周一 05:00）享 3 次未拥有全图皮肤单局随心试穿（`POST /api/v1/cosmetics/trial`，不授永久权）+ 额外 5 套云蓝图/流派收藏槽（到期只读保留不删数据）。
   - **低成本高曝光排面位 + 2 套 8.5 折补齐合集 + 无焦虑蓝图秘匣扩容**：新增仙核底座阵纹（`core_sigil`）、战报/阵图分享卡底纹（`card_bg`）、全队同乐灵灯/仙茶席（共享 300 灵玉/周软顶）、Steam/PC 创始支持者典藏包与设定集原声 DLC、以及可选蓝图秘匣扩容（免费 7 套已够用，按需最多扩 +20 槽）。
   - **百宝阁 V2 定时自动上下架礼盒 + 四选一自选匣（零抽卡）**：`GET /api/v1/store/offers` + `POST /api/v1/store/buy_offer` 支持时间窗、诚实原价划线（启动硬校验 `original_price_cents > price_cents`）、确定性多选一（防买已拥有件）与报价防呆。
   - **安全好友赠礼 + 拒付精准回收 + 无版号小游戏合规物理隔离**：仅限绑定纯外观/永久通行证赠礼、防重复送、周限 5 笔防盗号，留存 `GiftOrders` 台账并支持 HMAC 签名 `POST /api/v1/store/revoke_gift` 精准收回拒付外观；无版号小游戏模式（`platform_tier=minigame_iaa_only`）物理隐藏并拦截全部 IAP（403），仅开放 4 槽位周上限自愿激励视频（零日清打卡）。

---

## 4.5 核心差异化定位（同类型游戏那么多，为什么玩家愿意玩《天工仙阵》？）

1. **精准卡位「硬核工厂太累 × 休闲塔防太浅 × 联机局太长」的真空带**：保留「灵矿钻阵 → 传送带 → 聚灵阵枢 → 仙阵炮塔」的自动化构筑爽感，但用**一键阵图蓝图 + 3–12 分钟紧凑波次 + 随时提前撤离结算 + 断线重连**砍掉 4 小时铺线负担，午休/下班 10 分钟即可和朋友打完一局。
2. **极低开黑门槛（1–5 人五行弹性 × 跨端同房 × 一人买单全队共享）**：支持 1/2/3/4/5 人随时弹性开打与 2–4 人不可拆原子补位；PC（Steam）/ 手机 / 微信抖音小游戏发 6 位房号即可无缝同房；全图视觉套装、房间主题与秘境 DLC 全部支持「一人拥有、全队共享」，把付费转化成请朋友一起爽的社交情绪价值。
3. **高辨识度题材美学（「道家 Q 版 + 春节招财民俗」日景，拒绝工业灰暗与油腻换皮修仙）**：聚宝盆仙核、摇钱树钻阵、红绸运金传送带、金元宝弹幕在短视频与直播切片中具备天然强记忆点。
4. **「建塔不发呆」的实时协作操作感**：全免费 5 招五行掌阵主动技 + 5 枚单槽零养成阵印 + 技印共鸣 + 每周五行正反词缀轮换 + 波次奇遇三选一（可重随/跳过换矿），让塔防中后盘兼具动作救援与团队配合高光。
5. **代码级「不肝不氪不上班」口碑护城河**：在逼氪体力卡点泛滥的塔防小游戏赛道，4 周滚存蓄水池、4 卷永不过期通行证、往季徽章免费追忆与全链路 `combat_bonus == 0` 守卫是 Steam/TapTap 自来水传播的核心底气（下一步玩法深化方向：借鉴玄冥「万象残局坊」做零数值 UGC 阵图极限灵铜解谜与自选誓约挑战）。

---

## 5. 借鉴 `xuanming-server-mmo` 的高乐趣不肝玩法融合（克制扩展、零上班打卡）

直接对照 `server-platform/docs/planning/` 与 `docs/design/` 中玄冥已验证的不肝不氪机制，精选 4 项与仙阵工坊塔防高度契合的核心设计落入代码：

1. **免费五行掌阵主动技 + 单槽阵印 + 技印共鸣 + 7 套免费流派预设**（源自 `skill-planning/README.md` 与 `season-ten-seasons-infinite-cycle-v4.md`）：
   - 5 招对应金/木/水/火/土的免费全开掌阵技：`skill_pozhen_leizhen`（金·紫霄雷阵）、`skill_qinglian_runsheng`（木·青莲润生）、`skill_xuanjing_yufa`（水·玄镜催阵）、`skill_lihuo_fenzhen`（火·离火焚阵）、`skill_taiping_lingdun`（土·太清灵盾）。
   - 5 枚单槽免费「阵印」（5 选 1 免费切，零洗练、零升星、零付费加成），搭配对应五行掌阵技触发 **技印共鸣**（冷却返还 / 增盾 / 产矿 / 灼烧爆裂）。
   - 免费开放 7 套预设保存槽（`GET/POST /api/v1/loadout/*`），一键切换「2 技能 + 1 阵印 + 阵图蓝图」。
2. **1–5 人弹性人数档匹配 & 不可拆整队补位**（源自 `pve-team-size-matching.md` 与 `team-backfill-matching.md`）：
   - 默认支持 1/2/3/4/5 人按现有人数随时开打（不强制凑 5 人），战斗服波次密度随实际人数 `N` 确定性缩放。
   - 新增显式补位队列（`/api/v1/match/enqueue|cancel|status`）：2–4 人预组队以原子不可拆单位入队补位（绝不拆散好友），任一队员取消即整单撤出。
3. **双无人值守轮换（零 FOMO、零人工排期）**（源自 `boss-trial-weekly-wuxing-affix-v1.md` 与 `season-ten-seasons-infinite-cycle-v4.md`）：
   - **每周五行周常词缀轮换**（UTC+8 周一 `05:00` 锚点 `334,800,000 ms`，金/木/水/火/土 5 周循环，每条含 1 正向激励 + 1 温和反向考验，进局冻结防跨周一跳变）。
   - **十季主题无限自动循环池 + 12 点轻进度 + 满级后免费往季徽章追忆**：S1–S10 每 28 天确定性推进期号，12 点无日限轻松打满永久解锁 0 数值徽章；满 12 点后溢出点数自动免费追忆任意未解锁往季徽章（绝不付费售卖往季徽章）。
4. **反「上班」4 周滚存蓄水池 + Steam 式 8.5 折系列补齐 + 局内同乐烟花周顶**（源自 `anti-chore-remediation-v1.md` 与 `fair-monetization-expansion-v2.md`）：
   - 每周一 05:00 向灵玉双倍产出蓄水池注入 400、最多滚存 **4 周（1,600）**，新号首周单周初始化防小号爆发、抗时钟回拨，请假 3 周回归不亏额度。
   - `GET/POST /api/v1/store/series_bundle|buy_series_bundle` 实现按缺口 8.5 折补齐（含报价防多扣校验）。
   - 联机燃放 `fx_party_firework` 同乐烟花全队领少量灵玉，硬设 **300 灵玉/周** 周软顶防挂机蹲点。
5. **原有克制局内机制保留**：一键阵图蓝图（`twin_duo_bunker` / `drill_supply_line` / `regen_bastion`）、波次间联机奇遇（免费重随/跳过换矿）、房间词缀与无尽模式。

---

## 6. AI 美术分工与换机无缝接续规范

- 代码、协议、服务端/客户端、编译与测试全部由 **Gemini** 完成。
- 后续如需新增或补绘 UI/美术，优先调用本机 DPAPI 多 Key 轮换脚本 `%LOCALAPPDATA%\DaoGameImageApi\Invoke-ImageApi.ps1`（锁定 **`gpt-image-2.6-sunburst` + `max` 最高画质**，实际传入道家 Q 版标准参照原图并自然融入春节元素，汇报四项来源与 `.generation.json` 回执；严禁明文 Key 入仓）。若全部 Key 不可用（返回 `fallback: "CODEX"`），立即停止 API 生图并通知用户改由 **Codex** 仅负责作图切图。
