# 天工仙阵 (`tiangongxianzhen`) 主控仓

全主流热门平台多人联机道家 Q 版春节仙阵工坊塔防游戏（**3 大运行时底座：PC 桌面端 + 原生移动端/鸿蒙 + WebGL/WASM 国内外小游戏，预留主机平台**）。

> 换电脑无缝接续与全量核验清单请直接查看：[`HANDOFF_PROGRESS.md`](HANDOFF_PROGRESS.md)；完整架构评估与良心商业化设计见 [`docs/ARCHITECTURE_AND_FAIRPLAY.md`](docs/ARCHITECTURE_AND_FAIRPLAY.md)。

## 仓库与 Submodule 结构（统一归属 `luyuan-cpp` 账号）

| 目录 | 子模块仓库 | 职责 |
|---|---|---|
| `art/` | `luyuan-cpp/tiangongxianzhen-art`（私有） | Git LFS 瘦身正式美术单一数据源（由 `luyuan-cpp/mindustry-qdao-art-backup@5f300b7` 提取：3,450 运行图 + 193 源码图 + 130 图集 + 47 高清 UI 组件，含本轮 19 张实战修复贴图，较 718 MB 原始发布包瘦身 **92.09%** 至 54.17 MiB，3,773 项 SHA-256 零失真核验） |
| `client/` | `luyuan-cpp/tiangongxianzhen-client` | Unity 7000 全平台跨端客户端（3 大运行时底座 + `IPlatformService` + 主机手柄焦点预留 + UGUI `EventSystem` + 安全区 + 九宫格自动导入 + WSS/HTTPS 桥接 + CDN 远端分包，零客户端 LFS 重复） |
| `server-platform/` | `luyuan-cpp/tiangongxianzhen-server-platform` | 局外平台服（基于 `luyuan-cpp/xuanming-server-mmo@d2e7c20c` 干净基线，**零修改上游原有文件**，保留 `upstream` 同步链路；独立新增 `go/tg_lobby/` 提供多渠道登录、版本化云存档、6 位房号组队、良心 0 数值商城与永久通行证、全队春节视觉共鸣及战斗服桥接） |
| `server-battle/` | `luyuan-cpp/tiangongxianzhen-server-battle` | **全新独立 Go 多人实时仙阵工坊塔防战斗服**（零第三方依赖、20Hz 权威模拟、WSS/WS + CORS、1–4 人实时协作建造/一键蓝图/波次奇遇重随与跳过/房间词缀/无尽模式/断线重连/签名结算回调） |

## 快速开始（换电脑无缝接续）

```powershell
# 1. 克隆主控仓与全部 4 个子模块（自动拉取 art/ 的 Git LFS 实图）
git clone --recurse-submodules https://github.com/luyuan-cpp/tiangongxianzhen.git
cd tiangongxianzhen

# 2. 为 server-platform 挂接上游 xuanming-server-mmo 远端（同步严重 Bug 修复用）
pwsh ./tools/setup_remotes.ps1

# 3. 精选同步 1,046 项正式运行时美术（12.68 MiB，含本轮 19 张实战修复贴图）到 Unity
python ./tools/sync_art_to_unity.py

# 4. 生成小游戏首包（2.025 MiB < 4 MiB 红线）与远端 CDN 分包清单（client/Assets/StreamingAssets/cdn_manifest.json）
python ./tools/build_cdn_bundles.py

# 5. 一键编译并启动本地全栈服务端（battle :19200 + platform tg_lobby :19180）
pwsh ./tools/dev_stack.ps1

# 6. 运行跨仓全栈真实 E2E 联调测试（零 pip 依赖：CORS、0 数值硬校验、云存档防冲突、免广告卡跳过、春节视觉共鸣、双人 WS 建房建造重连、签名结算与永久通行证领奖）
python ./tools/e2e_fullstack_test.py
```

## Unity 接入步骤

1. 用 **Unity 7000.0.0a22**（或同代团结引擎）打开 `client/` 目录。
2. `Assets/Editor/TiangongArtAssetPostprocessor.cs` 会在导入 `Assets/Art/` 时自动应用 `design-kit` 全部 17 项精确九宫格边距与 Android/iOS ASTC 6x6 / WebGL 压缩策略。
3. 在 Unity 顶部菜单点击 **`天工仙阵 / 1. 扫描 Assets/Art 并生成联机主场景`**，即可生成 `Assets/Resources/TiangongArtRegistry.asset` 与主场景 `Assets/Scenes/TiangongMain.unity`。

## 玩家体验四条硬红线与良心商业化（「不肝、不氪、不像上班、随时玩」）

- **不像上班**：无体力限制、无强制每日一条龙、无限时打卡焦虑、无滚服战力榜。
- **不氪（零 Pay-to-Win）**：服务端启动校验 (`fairplay.Validate`)、联机票据与客户端守卫硬锁 `combat_bonus == 0`、`is_gacha == false`，杜绝概率抽卡赌数值。
- **不肝（随时玩、随时停）**：单局 3–12 分钟紧凑节奏，支持断线重连与随时提前结算，长久不上线零掉队焦虑。
- **按端分层良心变现**：
  - **PC / 主机端**：低价买断本体 + 0 数值高性价比内容扩展 DLC。
  - **小游戏 / 网页端**：严禁强制插屏广告；仅提供纯自愿激励视频 + 一次性低价 **「永久免广告特权卡」**（买断后直接跳过广告领奖）。
  - **全平台长期营收**：明码标价 0 数值纯外观直购（道家 Q 版/春节招财皮肤、法阵弹幕特效、战旗、MVP 动作、头像框、表情包、组合包）+ **「永不过期」灵境游历通行证** + **开黑房全队春节招财视觉共鸣共享**（0 数值）与好友赠礼。
