# 《天工仙阵》全栈架构评估、跨端规范与良心商业化设计文档

## 1. 服务端架构评估与落地结论

### 1.1 局外平台服（基于 `xuanming-server-mmo` 零侵入隔离）
- **评估结论：非常合适，已按零侵入方式落地。**
- `server-platform/` 以 `luyuan-cpp/xuanming-server-mmo@d2e7c20ca19b669aed2e3872407e13962d6280aa` 为干净单提交基线（剔除 1.4+ GB 历史包袱），保留 `upstream` 远端与 `.upstream-base-sha`。
- 《天工仙阵》全部新增局外业务严格放置在独立目录 `server-platform/go/tg_lobby/`，**零修改上游原有文件**，后续跟进上游框架/安全/并发 Bug 修复可一键 `cherry-pick`，冲突率趋近于 0。
- **WebGL / Unity 强兼容**：全路由内置全局 CORS 预检放行（`OPTIONS` 返回 `204`），全量 JSON 协议采用扁平结构体 + 强类型数组，100% 兼容 Unity `JsonUtility`。

### 1.2 独立多人实时战斗服（不依赖原 MMO 回合制战斗服）
- **评估结论：必须独立新建，已完成纯 Go 零依赖实现。**
- 《天工仙阵》核心玩法是 **1–4 人实时联机道家 Q 版仙阵工坊 + 塔防**（灵矿钻阵、灵脉传送带、炼器灵炉、聚灵阵枢、四类仙阵炮塔、生生不息愈阵、乾坤护盾阵、波次妖潮与联机奇遇），与 `xuanming-server-mmo` 原回合制 MMO 战斗模型本质不同。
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
   - **PC / 主机端**：低价买断本体 + **四人同行折上折礼包 (`pack_pc_coop_4pack`)** + **房主买单全队畅玩的 0 数值内容 DLC**（`dlc_spring_jade_realm` / `dlc_artisan_chronicles`，`shares_dlc_access_with_party=true`）。
   - **小游戏与网页端**：`forced_interstitial_ads=false`；仅在自然爽点提供纯自愿激励视频（`trial_map_skin_1match` 全图皮肤单局试用、`encounter_extra_reroll` 奇遇多 1 次重随、`post_match_jade_double` 外观灵玉加倍）+ 一次性低价 **「永久免广告特权卡」(`ad_free_forever_card`)**，买断后跳过广告秒领。
   - **全平台长期营收与复利货架**：
     - **高客单价主力「全图仙阵视觉套装」**（`map_skin_spring_wealth_set` / `map_skin_qingcheng_jade_set`：仙核/钻阵/传送带/炮塔弹幕满屏换皮，支持房内一人装备全队共享视觉，0 数值）。
     - **多卷「永不过期·游历通行证」永不下架货架**（`vol1_spring_fortune` / `vol2_qingcheng_artisan`，自由切换激活卷、旧卷 XP 永久保留、绝不赛季清零）。
     - **明码标价 0 数值纯外观直购与好友赠礼**（财神皮肤、金元宝弹幕特效、春联战旗、聚宝盆 MVP 动作、金蟾头像框、联机快捷表情包、7 折组合礼盒、春节招财房间共鸣主题）。
   - **生产边缘网关与 CDN 部署模板**：随仓提供 `deploy/nginx-wss-cdn.conf`（HTTPS/WSS 反代 + CORS + `cdn-dist/` 静态长缓存）。

---

## 5. 玩法克制扩展说明

仅扩展真正提升多人策略与耐玩度的轻量机制，不堆砌无玩点系统：
- **一键阵图蓝图**：`twin_duo_bunker` / `drill_supply_line` / `regen_bastion`，方便联机分工速建防线。
- **波次间联机奇遇**：每波结束后触发 3 选 1 仙阵奇遇，支持每局 1 次免费重随或「跳过换灵铜/仙铅」。
- **房间词缀与无尽模式**：`rich_veins` / `fast_waves` / `iron_carapace` / `endless_mode` 自由组合。

---

## 6. AI 美术分工与换机无缝接续规范

- 代码、协议、服务端/客户端、编译与测试全部由 **Gemini** 完成。
- 后续如需新增或补绘 UI/美术，优先调用本机 DPAPI 多 Key 轮换脚本 `%LOCALAPPDATA%\DaoGameImageApi\Invoke-ImageApi.ps1`（锁定 **`gpt-image-2.6-sunburst` + `max` 最高画质**，实际传入道家 Q 版标准参照原图并自然融入春节元素，汇报四项来源与 `.generation.json` 回执；严禁明文 Key 入仓）。若全部 Key 不可用（返回 `fallback: "CODEX"`），立即停止 API 生图并通知用户改由 **Codex** 仅负责作图切图。
