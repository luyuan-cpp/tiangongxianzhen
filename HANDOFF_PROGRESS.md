# 《天工仙阵》全栈交付与换电脑无缝接续清单 (`HANDOFF_PROGRESS.md`)

> 更新时间：2026-12-07 · 所有仓库统一归属美术对应账号 **`luyuan-cpp`**。

## 1. 仓库矩阵与远端 Commit SHA

| 角色 | 仓库地址 | 可见性 | 分支 | 当前核验 Commit SHA |
|---|---|---|---|---|
| 主控仓 | `https://github.com/luyuan-cpp/tiangongxianzhen` | Public | `main` | 随本次主控仓提交更新 |
| 美术子模块 (`art/`) | `https://github.com/luyuan-cpp/tiangongxianzhen-art` | **Private** | `main` | `2ea842647c9411ceedb9d78f0c01d748163874fc` |
| Unity 客户端 (`client/`) | `https://github.com/luyuan-cpp/tiangongxianzhen-client` | Public | `main` | `849e68503770bd08fdefcff833754413b74d3651` |
| 平台服 (`server-platform/`) | `https://github.com/luyuan-cpp/tiangongxianzhen-server-platform` | Public | `main` | `01e97ed47ed098a905cf03ef960cf88a066fccfc` |
| 独立战斗服 (`server-battle/`) | `https://github.com/luyuan-cpp/tiangongxianzhen-server-battle` | Public | `main` | `d47b94697a67a54dcac536e905e80a9b4df1326b` |

- 美术源私库基线：`luyuan-cpp/mindustry-qdao-art-backup` 分支 `art-resources-20261204` 提交 `5f300b77fe249696f2e2c73ff036b4de66c6c87b`
- 平台服上游基线：`luyuan-cpp/xuanming-server-mmo` `main` 提交 `d2e7c20ca19b669aed2e3872407e13962d6280aa`（零修改上游文件）

## 2. 已完成并实机验证的功能项

- [x] **Git LFS 瘦身与无损核验**：`art/` 纳入 3,450 运行目标 + 193 源码目标 + 130 图集资源 + 47 高清 UI 组件（含 17 项九宫格规范）+ 全部 19 张本轮修复实战贴图；3,773 项接入目标 SHA-256 校验 **0 偏差**；较 718.17 MB 原始整包瘦身 **92.09%** 至 54.17 MiB，3,809 个二进制全部进 Git LFS。
- [x] **小游戏首包 < 4 MiB 拆分**：`tools/sync_art_to_unity.py` 精选同步 1,046 项运行图（12.68 MiB，含 19/19 实战修复贴图）；`tools/build_cdn_bundles.py` 生成 **2.025 MiB** 首包 + 5 个远端 CDN 包清单 `client/Assets/StreamingAssets/cdn_manifest.json`。
- [x] **平台服上游零侵入隔离**：`server-platform/go/tg_lobby/` 零第三方依赖、零修改上游文件；内置 `fairplay.Validate` 启动红线校验（0 数值、0 抽卡、0 体力卡点、0 强制插屏、战令永不过期）、全局 CORS 预检放行、Unity `JsonUtility` 扁平数组协议、多渠道登录、版本化云存档（409 冲突保护）、按端分层良心商城/赠礼、永久免广告卡自动跳过、6 位房号开黑与春节房间全队视觉共鸣、战斗服建房/重连票据与签名结算回调；`go test -v ./...` 全绿。
- [x] **独立 Go 多人实时战斗服**：`server-battle/` 零第三方依赖、内置 RFC 6455 WebSocket（WSS/WS）+ CORS、20Hz 权威模拟、1–4 人实时协作建造/一键蓝图/波次奇遇重随与跳过/房间词缀/无尽模式/断线重连/结算回调，完整绑定本轮 19 张修复实战贴图（8 类双层前后弹体、`regen-projector-glow` 脉动、`merui-weapon-heat` 炮口热光、`error.png` 回退）；`go test -v ./...` 全绿。
- [x] **Unity 7000 跨平台客户端真实批处理编译与主场景生成**：`IPlatformService` 覆盖 PC/Steam Deck/WeGame/Epic/TapTap PC/itch + Android/iOS/HarmonyOS NEXT + 微信/抖音/快手/QQ/B站/支付宝/厂商快游戏/Discord/YouTube Playables/Poki/CrazyGames/Telegram + Switch/PS5/Xbox 手柄焦点预留；`Unity.exe -batchmode` 退出码 **0**，绑定 **1,043** 张运行与 UI 贴图（含 **19/19** 实战修复图），生成 `TiangongArtRegistry.asset` 与完整挂载 `EventSystem` / `SafeAreaFitter` / `UiFocusNavigator` 的 `TiangongMain.unity`。
- [x] **全栈跨仓真实 E2E 联调通过**：`python ./tools/e2e_fullstack_test.py` 编译并启动真实双服，全部 8 项端到端断言 `ALL_PASSED`。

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
```

## 4. 后续实机与人工签收待办（沿用原分工）
- 客户端实机验收（PC / Android / iOS / 微信小游戏 WebGL 真机包体与帧率实测）及全量美术人工终审签收。
- 生产环境部署时替换默认 `TG_SHARED_SECRET`，并在反向代理/CDN 层开启 HTTPS/WSS 证书托管 `cdn-dist/` 分包。
- 后续若需新增或补绘 UI 美术，调用本机 DPAPI 轮换脚本 `%LOCALAPPDATA%\DaoGameImageApi\Invoke-ImageApi.ps1`（锁定 `gpt-image-2.6-sunburst` + `max` 画质，汇报四项来源与 `.generation.json` 回执；全部 Key 失效时转交 Codex 仅作图切图）。
