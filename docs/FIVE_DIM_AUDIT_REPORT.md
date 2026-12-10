# 《天工仙阵》（TianGong XianZhen）五维度深度审计与优化清单

> 审计日期：2026-12-09  
> 依据规范：`AGENTS.md`、38 仓 GameDev Skills（`gamedev-skills-hub`、`game-perf-patterns`、`optimize-web`、`multiplayer-networking`、`gamedev-security-audit`、`tower-defense`、`gamedev-balance-check`、`level-design`、`game-ui-ux`、`optimize-text-mesh-pro`、`manage-sprite-atlas`、`create-vfx-effects`、`game-feel`、`camera-systems`、`audio-design`、`unity-csharp-scripting`）。  
> 严格遵守：零 Pay-to-Win、零强制插屏广告、零切支付/外链捐赠、反「像上班」红线；仓库内一律使用相对路径。

---

## 一、工作区基线核查（动手前只读测绘）

- **主控仓**：`git status -sb` 为 `main`，子模块 `client`、`server-battle`、`server-platform` 均存在既有未提交 V3 演进改动（严格保留、严禁回退/覆盖）；`AGENTS.md`、`CLAUDE.md` 为新增入口规则文件。
- **Unity 工程体检**（`unity-csharp-scripting/scripts/check_unity_project.py client --json`）：检查 2,202 个文件，`.meta` 与 GUID **0 错误、0 警告**；`client/Assets/link.xml` 与 `ProjectSettings.asset`（`runInBackground: 1`）已由总控完成。
- **既有测试基线**：
  - `server-platform/go/tg_lobby`：`go test ./...` 通过（4.834s）。
  - `server-battle`：**编译失败（P0 阻断）**——既有未提交的 `internal/protocol/protocol.go` 移除了 `IsBot`/`BotPersona`/`AiPersona`/`AiTactic`/`AiIntentHint`（被 `room.go`、`ai_teammate.go`、`ai_test.go` 依赖），同时新增未追踪的 `internal/sim/v3_mechanics.go` 尚未接入 `room.go`。
  - `client`：**C# 编译阻断（P0 阻断）**——既有未提交的 `client/Assets/Scripts/Network/TiangongProtocolDtos.cs` 文件被 24,684 字节 `0x00` NUL 填充损坏。
  - `tools/e2e_fullstack_test.py`：在 `TG_ENV=production` 下新增的 `SetStrictReceiptMode(true)` 要求所有 IAP 请求带 `receipt_sig`，当前 E2E 脚本未签发测试回执签名且战斗服无法编译。
- **塔防经济与波次基线**（`tower-defense/scripts/td_curve_check.py` 实测）：10 波压力 `0.384 ~ 0.526`（低于健康带 `0.60 ~ 0.95`），触发警告：`waves 4-6: pressure below 0.6 3 waves in a row; HP is not keeping up with income`。

---

## 二、五维度 P0 / P1 / P2 问题与优化清单

### 维度 ①：代码、联机与客户端性能

| 级别 | 编号 | 模块 / 文件 | 问题描述与依据 | 计划动作 |
|---|---|---|---|---|
| **P0** | D1-P0-1 | `client/Assets/Scripts/Network/TiangongProtocolDtos.cs` | 文件内容全为 `0x00`（24,684 bytes），导致 Unity 客户端完全无法编译 | **本轮修复**：从 `HEAD` 恢复全部基线 DTO（含 PvE AI 字段），并完整补齐 V3 誓约/残局/合击/观战应援/连线路径/波次预告 DTO |
| **P0** | D1-P0-2 | `server-battle/internal/protocol/protocol.go` + `internal/sim/room.go` + `v3_mechanics.go` + `http_ws.go` | 未提交 V3 协议改动误删 PvE AI 字段且 `v3_mechanics.go` 尚未接入 `Room`/`http_ws` | **本轮修复**：保留全部 V3 机制与字段，恢复 `IsBot`/`BotPersona`/`AiPersona`/`AiTactic`/`AiIntentHint`，完整接线 `VowMask`、邻接协同、技能合击、观战只读通道、自动铺带与自定义蓝图 |
| **P0** | D1-P0-3 | `server-battle/internal/sim/catalog.go` + `client/Assets/Scripts/Gameplay/TiangongGameApp.cs` + `tools/build_cdn_bundles.py` | `conveyor`、`duo`、`scatter` 路径误写为扁平路径，实际位于 `conveyors/conveyor-0-0.png`、`duo/duo-preview.png`、`scatter/scatter-preview.png`，运行时全部回退为 `error.png` 且未进首包 | **本轮修复**：三端统一修正贴图键并重新生成首包 `< 4 MiB` CDN 清单与 `TiangongArtRegistry` |
| **P0** | D1-P0-4 | `client/Assets/Scripts/Gameplay/TiangongGameApp.cs` | 10Hz 快照同步每次销毁/重建弹道与敌军 `GameObject`，每帧 `Transform.Find` + `GetComponent` + `new HashSet/List` + 字符串拼接刷新 UI，WebGL 易发 GC 卡顿 | **本轮修复**：引入弹道/敌军对象池（`Stack<T>`）、缓存视图结构消除 `Find`/`GetComponent`、复用集合缓冲、事件/脏标驱动 HUD 更新 |
| **P0** | D1-P0-5 | `server-platform/go/tg_lobby/internal/lobby/payment_verifier.go` + `service.go` + `revenue_handlers.go` | ① `GET /api/v1/payment/audit` 无鉴权即可全量读取他人订单回执（信息泄露）；② 跨 SKU 重放 `receipt_id` 返回 200 而非 409；③ `handleVoluntaryRewardedAd` 未拦截 `pc_console` 端；④ `SpiritJadePrice` 未接入灵玉直购消费闭环；⑤ `handlePartyStart` 未透传 `CoreSigilID` 等外观与 V3 参数 | **本轮修复**：`payment/audit` 强制 `X-TG-Signature` 验签；绑定 `receipt_id -> target` 防串单重放；限制 `pc_console` 刷激励广告；新增 `payment_method="spirit_jade"` 零 P2W 灵玉购买通路；透传完整外观/VowMask 参数 |
| **P1** | D1-P1-1 | `server-battle/internal/server/http_ws.go` + `internal/ws/ws.go` + `internal/sim/room.go` | ① WS `readPump` 无 `ReadDeadline`，移动端断网僵尸连接永不回收房间；② 每次 `move_builder` 立即广播全量快照；③ `readPump` 无速率限制；④ `clamp(NaN)` 导致 `json.Marshal` 整房崩溃；⑤ 弹道命中遍历无序 map、灼烧致死漏发矿/助攻 | **本轮修复**：新增 35s 读超时与 40 msg/s 令牌限流；`move_builder` 不触发额外广播由 10Hz 节拍合并下发；`clamp` 拦截 `NaN/Inf`；有序遍历弹道并补齐灼烧击杀奖励 |
| **P1** | D1-P1-2 | `client/Assets/Scripts/Network/TiangongNetworkClient.cs` + `PlatformServices.cs` + `TiangongPlatformBridge.jslib` | ① 帧卡顿时积压多个全量快照导致同帧重复同步；② 未统计 `pong` RTT；③ `TG_ShowVoluntaryRewardedAd` JS 回调 `OnRewardedAdResult` 未在 C# 接线 | **本轮修复**：合并积压快照只渲染最新状态（保留所有 `pong`/`error`）；暴露 `LastRttMs`；打通 WebGL `OnRewardedAdResult` 异步桥接 |
| **P1** | D1-P1-3 | `client/ProjectSettings/QualitySettings.asset` + `ProjectSettings.asset` + `EditorSettings.asset` + `Assets/Editor/TiangongSpriteAtlasPrebuild.cs` | ① `WebGL` 默认画质为 `High`（开启实时阴影与 VSync，拖慢浏览器）；② `m_SpritePackerMode: 0`（Disabled）且无 `SpriteAtlas` V2 预构建脚本；③ `webGLInitialMemorySize: 32` 偏小易频繁扩容 | **本轮修复**：将 WebGL 默认画质切为优化档位（关闭阴影/`vSyncCount=0`），启用 `SpritePackerMode.Build` 并新增 `TiangongSpriteAtlasPrebuild.cs`（`IPreprocessBuildWithReport`）自动打包图集，调优 WebGL 初始堆至 `64 MiB` 与 `Medium` 裁剪 |
| **P2** | D1-P2-1 | `server-platform/go/tg_lobby/internal/lobby/` | 客户端业务接口尚未普遍校验 `SessionToken`；`puzzle/clear` 与 `vow/record` 目前仍允许不带战局签名直接上报（兼容既有单测） | **记录与规划**：先增补可选战局签名校验能力与接口文档，待前端登录态全路由鉴权上线时切换强校验 |

---

### 维度 ②：策划文档与数值平衡

| 级别 | 编号 | 模块 / 文件 | 问题描述与依据 | 计划动作 |
|---|---|---|---|---|
| **P0** | D2-P0-1 | `server-battle/internal/sim/catalog.go` + `room.go` | **炮塔退化策略（`duo` 绝对碾压）**：`duo`（35 铜 / 0 铅）40.0 DPS，成本效率 `0.875 铜/DPS`；`scatter`（40铜+25铅）仅 36.9 DPS、`hail`（55铜+35铅）仅 36.8 DPS 且无溅射/防空/破甲分化 | **本轮修复**：重做 4 塔定位——`duo`（31.1 DPS 基础单体）、`scatter`（40.0 DPS + 防空/高速 `+40%` 增伤）、`arc`（42.7 DPS + 2 倍破盾 + `chain_ready` 连锁导电）、`hail`（41.6 DPS + `2.2` 格范围溅射）；实装 `lihuo_forged` 邻接增伤与灼烧 |
| **P0** | D2-P0-2 | `server-battle/internal/sim/catalog.go` + `room.go` | **死资源与传送带漏洞**：① `kiln` 产出的 `silicon` 零消耗用途；② `conveyor` 在角落乱摆 20 个（80 铜）即可全球钻阵 `+80%` 采速 | **本轮修复**：`arc`（10 硅）与 `hail`（15 硅）消耗灵硅形成产线闭环；限定只有与钻阵/仙核/灵炉相邻接的传送带才提供物流效率加成（上限 `+40%`） |
| **P1** | D2-P1-1 | `server-battle/internal/sim/ai_director.go` + `room.go` | ① 敌军 HP 线性 `+12%/波` 跟不上经济滚雪球（`td_curve_check.py` 全程 `trivial` < 0.53）；② 缺少护甲减伤与空中单位（`flare` 贴图已同步未启用）；③ 炮塔索敌用"离塔最近"而非"离核最近（防漏怪）"；④ 缺少下波敌人预告 | **本轮修复**：波次 >= 3 采用温和几何增长 `1.13^(wave-1)` + 喘息/高峰节奏；为 `fortress`/`merui` 引入护甲，`Wave >= 3` 引入空中 `flare`（飞廉火鸦）；炮塔默认优先打击离仙核最近目标；快照新增 `next_wave_preview` |
| **P2** | D2-P2-1 | `docs/BALANCE_AND_LEVEL_DESIGN.md` | 缺少正式数值曲线表、克制矩阵、地图与反退化设计文档 | **本轮交付**：落盘 `docs/BALANCE_AND_LEVEL_DESIGN.md` 并附 `td_curve_check.py` 实测结果 |

---

### 维度 ③：UI / UX 与字体排版

| 级别 | 编号 | 模块 / 文件 | 问题描述与依据 | 计划动作 |
|---|---|---|---|---|
| **P0** | D3-P0-1 | `client/Assets/Scripts/Gameplay/TiangongGameApp.cs` + `TiangongUnifiedInputController.cs` | **键位冲突**：奇遇激活时按 `X` 跳过奇遇会同帧触发 `TiangongUnifiedInputController` 拆除光标下建筑；按 `1/2/3` 选奇遇会同时切换建造栏位 | **本轮修复**：`TiangongGameApp` 同步 `inputController.ModalInputBlocked` 状态，奇遇弹窗激活时屏蔽地图建造/拆塔/切栏快捷键 |
| **P0** | D3-P0-2 | `client/Assets/Editor/TiangongSceneBuilder.cs` + `TiangongGameApp.cs` | **移动端/小游戏操控缺失**：Canvas 上没有任何建造栏位切换按钮，也没有奇遇三选一/重随/跳过可点击按钮，触屏玩家无法切塔或选奇遇 | **本轮修复**：在主场景底部增设 6 槽可视化建造栏按钮，并增加奇遇选择弹窗面板（3 选项 + 重随 + 跳过），弹窗开启时自动锁定手柄焦点 |
| **P1** | D3-P1-1 | `client/Assets/Editor/TiangongSceneBuilder.cs` | 高频更新的文本与静态按钮共处同一根 Canvas，每次刷新都重建整张画布网格；部分字号 `16px` 低于 PC `18px` 基准；`TiangongSafeAreaFitter` 每帧轮询 `Screen.safeArea` | **本轮修复**：将高频变化文本隔离到独立子 Canvas (`HudVolatileCanvas`)；主文字调至 `18–20px`；`TiangongSafeAreaFitter` 改为 `OnRectTransformDimensionsChange` 事件触发 |
| **P2** | D3-P2-1 | `client/Packages/manifest.json` + `TiangongSceneBuilder.cs` | 目前使用内置 `LegacyRuntime.ttf` 渲染中文以保证无额外大字体包体，后续正式端需引入 `Dynamic OS` CJK TMP 回退字体链（NotoSans/PingFang/微软雅黑）并配置 `Clear Dynamic Data On Build` | **本轮记录**：记录于优化指南与场景清单，暂不强行塞入未授权外部 TTF 字体文件 |

---

### 维度 ④：角色、骨骼动画与特效

| 级别 | 编号 | 模块 / 文件 | 问题描述与依据 | 计划动作 |
|---|---|---|---|---|
| **P1** | D4-P1-1 | `client/Assets/Scripts/Gameplay/TiangongGameApp.cs` + `TiangongVfxAndJuice.cs` | 建筑完全忽略旋转朝向、`powered` 聚灵连线完全无视觉表现、`force-projector` 护盾罩与 `lihuo_forged`/`chain_ready` 协同无视觉反馈；敌军无血条、受击闪白与死亡爆散；弹道在 10Hz 快照下视觉跳帧 | **本轮修复**：实装建筑朝向旋转；新增聚灵阵枢 → 供能建筑金色/青色流光连线（`LineRenderer` 池）；实装护盾环形光罩、协同光晕、敌军血条与受击闪白、死亡/建造粒子爆发及 10Hz→60fps 弹道/敌军位置平滑插值 |
| **P2** | D4-P2-1 | `client/Assets/Art/` | 复杂多关节单位（如 `collaris`/`atrax`）当前为静态底座或分件贴图，后续可按需使用 `spine-animation-ai` / `pixelfx` 补齐序列帧与骨骼动画 | **本轮记录**：已校验 `collaris-weapon-blade` 等 21/21 关键修复图正常绑定 |

---

### 维度 ⑤：场景、手感、相机与音频

| 级别 | 编号 | 模块 / 文件 | 问题描述与依据 | 计划动作 |
|---|---|---|---|---|
| **P1** | D5-P1-1 | `client/Assets/Editor/TiangongSceneBuilder.cs` + `TiangongCameraController.cs` + `TiangongVfxAndJuice.cs` | 相机完全静态无边界适配（竖屏/小屏会腰斩 32×24 战场）、无滚轮缩放与 `1 - exp(-rate*dt)` 帧率无关平滑；零 `trauma^2` 震屏、零 `WaitForSecondsRealtime` 顿帧、零建造果冻弹跳（及无减弱震动/闪烁无障碍开关） | **本轮修复**：新增 `TiangongCameraController.cs`（自适应宽高比正交视距、WASD/右键/拖拽平移边界钳制、滚轮缩放、`trauma^2` 非缩放时间震屏 + 强弱设置）与 `TiangongVfxAndJuice.cs`（防重叠 `hitStopId` 顿帧、建造弹性缩放、WCAG <=3Hz 闪光节流） |
| **P1** | D5-P1-2 | `client/Assets/Scripts/Gameplay/TiangongAudioDirector.cs` + `TiangongSceneBuilder.cs` | `Main Camera` 缺少 `AudioListener`（完全静音）；工程内无任何音频总线路由、分贝音量滑块或基础音效 | **本轮修复**：在 `Main Camera` 挂载 `AudioListener`；新增 `TiangongAudioDirector.cs`（`Master/Music/SFX/UI/Voice` 总线、平方滑块转 dB 曲线 `20*log10(g^2)`、`AudioSource` 池化、音高随机化与道家五声合成兜底音效，兼顾可选 `AudioMixer` 接入） |
| **P1** | D5-P1-3 | `client/Assets/Scripts/Gameplay/TiangongGameApp.cs` | `BuildFloorGrid()` 以 `x+=2, y+=2` 铺设 `32px/32PPU` 地块导致 75% 背景镂空；无地图主题地貌区分；键鼠/手柄缺乏地图格光标指示器 | **本轮修复**：改为 `1x1` 完整拼铺地面并叠加铜矿/铅矿脉点与地图主题着色；增加 `CursorTile` 实时仙阵选格高亮框 |

---

## 三、修复与验证追踪（实时回填）

- [x] 基线审计报告落盘：`docs/FIVE_DIM_AUDIT_REPORT.md`、`docs/BALANCE_AND_LEVEL_DESIGN.md`
- [ ] `server-battle`：协议融合 + V3 机制接线 + 性能/安全/平衡修复 + `go test -v ./...` 全绿
- [ ] `server-platform`：安全鉴权 + 灵玉消费 + 广告分级 + V3 透传 + `go test -v ./...` 全绿
- [ ] `client`：DTO 修复 + 对象池/零 GC + UI 建造/奇遇面板 + 相机/手感/特效/音频 + SpriteAtlas 预构建 + Unity 7000 批处理编译自检全通
- [ ] `tools` & 跨仓真实 E2E：`build_cdn_bundles.py` 首包 `< 4 MiB` + `e2e_fullstack_test.py` `ALL_PASSED` + `td_curve_check.py` 重测
