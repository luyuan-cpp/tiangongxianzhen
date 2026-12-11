# 《天工仙阵》全栈交付与换电脑无缝接续清单 (`HANDOFF_PROGRESS.md`)

> 更新时间：2026-12-10 · 所有仓库统一归属美术对应账号 **`luyuan-cpp`**。

## 1. 仓库矩阵与远端 Commit SHA

| 角色 | 仓库地址 | 可见性 | 分支 | 当前核验 Commit SHA |
|---|---|---|---|---|
| 主控仓 | `https://github.com/luyuan-cpp/tiangongxianzhen` | Public | `main` | 随本次主控仓提交更新 |
| 美术子模块 (`art/`) | `https://github.com/luyuan-cpp/tiangongxianzhen-art` | **Private** | `main` | `0705a25385a39791e36d16e61d32877dfa6bd5b5` |
| Unity 客户端 (`client/`) | `https://github.com/luyuan-cpp/tiangongxianzhen-client` | Public | `main` | `00f395e658cafe805699c57bc403fc34e84f923d` |
| 平台服 (`server-platform/`) | `https://github.com/luyuan-cpp/tiangongxianzhen-server-platform` | Public | `main` | `55c5ba5aaea6c3099406ec5cf3528789beba97d6` |
| 独立战斗服 (`server-battle/`) | `https://github.com/luyuan-cpp/tiangongxianzhen-server-battle` | Public | `main` | `d7ce1a826ba6fcafa935d8fc8300e1268f7157fa` |

- 美术源私库基线：`luyuan-cpp/mindustry-qdao-art-backup` 分支 `art-resources-20261204` 提交 `123442efdbc74c99f7f0436b2ac8a8824a8fd629`（2,368 个必需美术源路径缺项 0）
- 平台服上游基线：`luyuan-cpp/xuanming-server-mmo` `main` 提交 `d2e7c20ca19b669aed2e3872407e13962d6280aa`（零修改上游文件）

## 2. 已完成并实机验证的功能项

- [x] **Git LFS 瘦身与无损核验**：`art/` 纳入 3,450 运行目标 + 193 源码目标 + 131 图集资源 + 47 高清 UI 组件（含 17 项九宫格规范）+ 全部 21 张修复实战贴图（19 张弹体/脉冲/热光 + 2 张 Collaris 刀刃图层）；3,774 项接入目标 SHA-256 校验 **0 偏差**；较 718.33 MB 原始整包瘦身 **92.09%** 至 54.17 MiB，3,809 个二进制全部进 Git LFS。
- [x] **小游戏首包 < 4 MiB 拆分**：`tools/sync_art_to_unity.py` 精选同步 1,055 项运行图（12.79 MiB，含 21/21 实战修复贴图）；`tools/build_cdn_bundles.py` 生成 **2.025 MiB** 首包 + 5 个远端 CDN 包清单 `client/Assets/StreamingAssets/cdn_manifest.json`。
- [x] **平台服上游零侵入隔离**：`server-platform/go/tg_lobby/` 零第三方依赖、零修改上游文件；内置 `fairplay.Validate` 启动红线校验（0 数值、0 抽卡、0 体力卡点、0 强制插屏、战令永不过期）、全局 CORS 预检放行、Unity `JsonUtility` 扁平数组协议、多渠道登录、版本化云存档（409 冲突保护）、按端分层良心商城/赠礼、永久免广告卡自动跳过、6 位房号开黑与春节房间全队视觉共鸣、战斗服建房/重连票据与签名结算回调；`go test -v ./...` 全绿。
- [x] **独立 Go 多人实时战斗服**：`server-battle/` 零第三方依赖、内置 RFC 6455 WebSocket（WSS/WS）+ CORS、20Hz 权威模拟、1–5 人五行弹性协作建造/一键蓝图/波次奇遇重随与跳过/房间词缀/无尽模式/断线重连/结算回调，完整绑定本轮 19 张修复实战贴图（8 类双层前后弹体、`regen-projector-glow` 脉动、`merui-weapon-heat` 炮口热光、`error.png` 回退）；`go test -v ./...` 全绿。
- [x] **良心拉收四大商业化闭环落地（严格 0 数值）**：
  - **全图仙阵视觉套装**：`map_skin_spring_wealth_set` / `map_skin_qingcheng_jade_set` + `POST /api/v1/cosmetics/equip`，房内一人装备或单局试用即可全队满屏共享视觉（`combat_bonus == 0`）。
  - **PC/主机四人同行 & 五行五黑折上折包 + 房主共享 DLC**：`pack_pc_coop_4pack`（7.5 折 4 席位）、`pack_pc_wuxing_5pack`（7 折 5 席位）与 `dlc_spring_jade_realm` / `dlc_artisan_chronicles`（`shares_dlc_access_with_party: true`，房主拥有全队最多 5 人共游 `jade_spring_realm` / `artisan_foundry` 秘境地形）。
  - **多卷「永不过期游历通行证」复购货架**：`GET /api/v1/pass/volumes` + `POST /api/v1/pass/activate` 支持《第一卷·新春招财卷》与《第二卷·青城天工卷》自由切换，旧卷 XP 永久保留、绝不清零（`any_volume_expires == false`）。
  - **小游戏自然爽点自愿激励 + 12 元永久免广告卡**：`trial_map_skin_1match`（全图皮肤单局试用）、`encounter_extra_reroll`（波次奇遇多 1 次重随，上限 +1）、`post_match_jade_double`（结算灵玉加倍），买断 `ad_free_forever_card` 后直接跳过广告秒领。
- [x] **借鉴 `xuanming-server-mmo` 精华玩法与反上班体系全栈落地（零侵入上游、严守 0 数值）**：
  - **免费五行掌阵技能 + 单槽阵印 + 技印共鸣 + 7 套免费流派预设**：5 招对应金/木/水/火/土的全免费主动技（`紫霄雷阵` / `青莲润生` / `玄镜催阵` / `离火焚阵` / `太清灵盾`）+ 5 枚单槽免费阵印（`破阵锐印` / `枯荣济印` / `聚息援印` / `离火灼印` / `固阵守印`，零洗练、零升星，搭配对应五行技能触发技印共鸣）+ 7 套免费流派预设槽（`loadout/*`）。
  - **1–5 人弹性人数档匹配 & 不可拆整队补位**：1/2/3/4/5 人随时弹性开打（战斗服波次随人数缩放、五行 5 点出生站位），支持 2–4 人预组队作为不可拆原子单位进补位队列（`/api/v1/match/enqueue|cancel|status`）与散人精确补满 5 人开战，任一队员取消即整单撤出。
  - **无人值守双轮换 + 往季免费追忆**：UTC+8 每周一 05:00 自动轮换 5 周五行词缀（金/木/水/火/土正反对称，进局冻结防跨周跳变）；S1–S10 十季 28 天无限循环 + 12 点轻进度 + 满级溢出自动免费追忆任意未解锁往季永久徽章（零绝版焦虑）。
  - **4 周滚存灵玉蓄水池 + Steam 式 8.5 折系列补齐包 + 联机同乐烟花周顶**：抗时钟回拨的 4 周滚存蓄水池（400/周，封顶 1,600，请假出差回归不血亏）；`spring_wealth_series` 自动扣减已拥有件按缺口 8.5 折补齐（含报价防多扣校验）；烟花周软顶 300 灵玉防挂机蹲点。
- [x] **Unity 7000 跨平台客户端真实批处理编译、主场景、单人秒开离线沙盒与自动化自检全通**：`Unity.exe -batchmode` 清理重建 `Library` 全量编译退出码 **0**，绑定 **1,052** 张图（含 **21/21** 实战修复图 + **17/17** `design-kit` 九宫格边框非零核验），C# 自动化自检通过 4 套平台适配器 + 全量 `JsonUtility` 协议往返（含玄冥轮换/匹配/补齐包 DTO）+ 0-P2W 守卫拦截验证。
- [x] **生产级加固、原子持久化、双幂等与 Docker 一键部署落地**：
  - **平台服原子持久化 & 安全幂等**：新增 `persistence.go`（`TG_STATE_FILE` 临时文件 `fsync` + 原子重命名），支持重启 100% 恢复账号/购买/免广告卡/云存档/多卷通行证/7 槽流派/滚存蓄水池/往季徽章；`/api/v1/match/settle` 强制校验 `X-TG-Signature` 并按 `room_id` 去重防双倍发奖，`/api/v1/store/purchase` 按 `receipt_id` 幂等防重复处理；`TG_ENV=production` 拒绝弱/默认密钥并支持优雅停机落盘。
  - **战斗服并发安全 & 房间回收**：修复重连并发关闭通道竞态（`trySend` + `closeOnce`）；`/internal/rooms` 强制校验 `X-TG-Signature`；结算回调支持 5xx 退避重试 3 次；结算宽限期与空房超时自动回收防内存/协程泄漏；优雅停机。
  - **Unity 客户端线程安全修复**：`TiangongNetworkClient` 将原生 `ClientWebSocket` 断连/连通回调派发至主线程队列并串行化发送锁，消除多线程 UI 崩溃与并发 `SendAsync` 异常；`TiangongGameApp` 接入 `R` 一键票据重连与 `F` 同乐烟花。
  - **一键部署编排**：新增 `deploy/Dockerfile.platform`、`deploy/Dockerfile.battle`、`deploy/docker-compose.yml`（配合 `deploy/nginx-wss-cdn.conf`），`tools/dev_stack.ps1` 默认开启 `.local/data/tg_lobby_state.json` 本地持久化。
- [x] **良心拉收 V2 深化（参照玄冥 B1–B5、纯平台服 `tg_lobby` + 客户端闭环，0 字节触碰服务器任何移动同步代码）**：
  - **「先玩后买」双轨 4 卷永不绝版书架**：扩深至 4 卷（新春招财 / 青城天工 / 玄水灵脉 / 离火丹炉），明确拆分「免费轨（人人领灵玉）」与「¥18 典藏轨（未买断领典藏 403 拦截；打满后随时解锁 `tier=0` 一键全领）」，满卷自动顺延下一未满卷（绝不双倍加点、绝不清零）。
  - **零每日打卡「仙途轻享礼遇」（30 天 ¥18 / 90 天 ¥48，180 天叠加上限）+ 先试后买单局试穿**：开卡直赠纪念阵纹排面，生效期每周 3 次未拥有全图皮肤单局随心试穿（`POST /api/v1/cosmetics/trial`，不授永久权）+ 额外 5 个云蓝图槽；同步支持 Steam/PC 创始支持者包与设定集原声 DLC、蓝图秘匣扩容（免费 7 槽外最多 +20 槽）。
  - **低成本高曝光排面装饰位 + 2 套 8.5 折补齐合集 + 百宝阁 V2 定时/四选一自选匣**：新增仙核底座阵纹（`core_sigil`）、战报分享卡底纹（`card_bg`）、祈福灵灯/仙茶席全队特效；`GET /api/v1/store/offers` & `POST /api/v1/store/buy_offer` 支持时间窗、诚实划线原价、确定性四选一（零抽卡、防买重复件）与报价防呆。
  - **安全好友赠礼 + 拒付精准回收 + 无版号小游戏合规物理隔离**：赠礼仅限绑定纯外观/永久通行证、防重复送、周限 5 笔，支持重启持久化的 HMAC 签名 `POST /api/v1/store/revoke_gift` 精准清回；`platform_tier=minigame_iaa_only` 物理隐藏/拦截全部 IAP（403）并仅开周上限自愿激励视频（4 槽位、零日清）。
  - **全栈收尾闭环（零改动战斗服移动同步代码）**：补齐生产级多渠道收据验签与 `POST /api/v1/payment/webhook` 退款/拒付自动撤礼与审计账本（`TG_ENV=production` 强制拦截无签收据 401）；落地「天工残局坊（UGC 极限灵铜解谜 + 自证可解发布 + `#TGZ:` 分享码 + 防自赞/内容安全词过滤）」与「4 条试炼誓约 + `#TGV:` 权威约战卡」；Unity 客户端主场景补齐 4 枚直达按钮（`轻享试穿`/`四选一匣`/`手札领奖`/`残局誓约`）、仙核底座阵纹实时光环渲染、`card_bg` 战报底纹透出与 Check 8 自检；`tg_lobby` 11/11、`server-battle` 6/6、Unity `7000.0.0a22` 退出码 0（`PASS`）、`python ./tools/e2e_fullstack_test.py` 退出码 0（`ALL_PASSED`）。
- [x] **全栈跨仓真实 E2E 联调通过**：`python ./tools/e2e_fullstack_test.py` 以 `TG_ENV=production` 启动真实双服，覆盖无签名 401 拦截、全图皮肤共享、房主 DLC 秘境、4 卷双轨永久通行证切换与先玩后买、轻享礼遇/四选一自选匣/单局试穿/拒付 webhook 自动撤礼/无版号小游戏合规隔离、天工残局坊与试炼誓约分享卡、免广告卡跳过+奇遇重随、每周五行+十季追忆、4 周滚存蓄水池、2 人预组队原子补位 5 人五行房、8.5 折多系列补齐、双人 WS 技能/共鸣/烟花/重连/签名结算，以及 **`tg-lobby` 真实进程重启持久化核验**，全部断言 `ALL_PASSED`。
- [x] **拟人化 PvE 策略系统落地（零第三方依赖 Go 20Hz + Unity 7000 客户端同步）**：
  - **敌方指挥官 AI (`server-battle/internal/sim/ai_director.go`)**：3 种性格流派（`raider` 奇袭偷矿 / `siege` 阵地平推 / `breaker` 死磕破点）+ `32×24` 交火记忆热力图（仅记录已交火战损与突破口，波次衰减 0.78，拒绝开图作弊）+ 4 路效用评分与 Softmax 温度抽样 + 波次渐进保护（第 1 波克制、第 2 波起按真实战况临场变阵）+ 分梯队出兵（先遣斥候 → 主力 → 侧翼伏兵）+ 单体 4 态迷你 FSM / 0.55–0.75s 人类反应周期 / 3.2–5.0s 承诺锁 / 远程 `merui` 绕盾侧移与防重叠分离。
  - **异步波次间隙 `TacticAdvisor` 扩展口**：仅在每波结束进入 `encounter` 静止窗口时启动单次 `1.5s` 超时异步回调，强制校验 `advice.Wave == nextWave`（防状态过时）与固定战术枚举白名单（防注入与文本审核风险），超时或失败无感回落本地策略。
  - **可选拟人 AI 队友 (`server-battle/internal/sim/ai_teammate.go`)**：通过 `RoomPlayerSeed{IsBot: true}` 或房间词缀 `"ai_teammate"` 显式启用（严守 `combat_bonus == 0`），具备 3 种五行流派（`miner` / `guardian` / `gunner`）、平滑寻位停顿建造、共享灵铜礼让预留、怪群攒技能释放、奇遇不抢人类选项与波次结算表情/烟花互动。
  - **全量核验**：`server-battle` `go vet` + 6/6 单测全绿（含新增 `ai_test.go`）+ 真实生产配置 `battle-server` 二进制 RFC 6455 WS 联调通过；Unity `7000.0.0a22` 批处理编译退出码 `0`，6 项客户端自检（含 `pve_ai_dto` 扁平 DTO 往返与敌军动向 HUD 广播）`PASS`。

## 3. 换电脑一键接续步骤

```powershell
# 1) 克隆主控仓及全部子模块与 LFS 实图
git clone --recurse-submodules https://github.com/luyuan-cpp/tiangongxianzhen.git
cd tiangongxianzhen

# 2) 配置 server-platform 的 upstream 上游同步远端
pwsh ./tools/setup_remotes.ps1

# 3) 同步运行美术并生成小游戏首包与 CDN 清单
python ./tools/sync_art_to_unity.py
python ./tools/build_cdn_bundles.py

# 4) 验证全栈真实 E2E（需 Go 1.24+ 与 Python 3.11+）
python ./tools/e2e_fullstack_test.py

# 5) 启动本地联调双服（:19180 平台服 + :19200 战斗服），再打开 Unity 7000 client/ 运行 TiangongMain.unity
pwsh ./tools/dev_stack.ps1
# 6) 生产 Linux 一键 Docker 启动（含持久化卷与强制强密钥）
TG_SHARED_SECRET="<32位以上随机密钥>" TG_PUBLIC_WS_URL="wss://your-domain" docker compose -f deploy/docker-compose.yml up -d --build
```

## 4. 后续实机与人工签收待办（沿用原分工）
- 客户端实机验收（PC / Android / iOS / 微信小游戏 WebGL 真机包体与帧率实测）及全量美术人工终审签收。
- 生产环境部署时替换默认 `TG_SHARED_SECRET`，并在反向代理/CDN 层开启 HTTPS/WSS 证书托管 `cdn-dist/` 分包。
- 后续若需新增或补绘 UI 美术，调用本机 DPAPI 轮换脚本 `%LOCALAPPDATA%\DaoGameImageApi\Invoke-ImageApi.ps1`（锁定 `gpt-image-2.6-sunburst` + `max` 画质，汇报四项来源与 `.generation.json` 回执；全部 Key 失效时转交 Codex 仅作图切图）。
