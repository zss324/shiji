# 拾记 Shiji

**把有用的留下，整理可以晚一点。**

一个面向 **Android 手机 + Windows 11** 的本地笔记工具：阅读时快速收集文字，回家后通过局域网同步，再把零散摘录整理成可复习的学习笔记。

> 当前版本：0.3.0 / 个人试用阶段。支持离线记录和手动局域网同步；AI 为可选功能，需要使用者自行配置服务商和 API 密钥。

![拾记 Windows 收集箱](docs/images/windows-inbox.png)

*截图使用隔离的虚构演示数据；演示整理稿由预置文本生成，不代表真实模型调用结果。*

## 为什么做拾记

看公众号、读技术资料、与 AI 讨论时，常常只想留下几句话，却需要“复制 → 切换笔记软件 → 找位置 → 粘贴”。拾记先把收集这一步做短：先留下原文，再选择何时整理。

## 功能

| 场景 | 当前实现 |
| --- | --- |
| 手机快速收集 | 分享文字/链接到拾记；支持系统 PROCESS_TEXT 选中文本入口；复制后点悬浮“记”或通知入口 |
| 小微等聊天内容 | 接收分享的 ZIP，读取其中 TXT/Markdown 文本，不执行文件 |
| 电脑快速记录 | 复制文字后按 `Ctrl+Alt+N`，或点“记录剪贴板”；程序需要保持运行 |
| 原文管理 | 本地 SQLite、搜索、编辑、链接稍后阅读、回收站与恢复 |
| 回家同步 | 同网扫码配对，手机点“一键同步”，交换双方新增、修改、删除与恢复状态 |
| AI 整理 | 处理未整理的文字摘录，生成独立稿件，保存对应原文版本 |
| 每日整理 | 可在本机开启每天首次进入应用时检查一次；失败可手动重试 |
| 备份 | JSON 导出与合并导入；v3 包含整理稿和版本历史，兼容读取 v1/v2 |

**系统菜单取决于来源应用。** 微信、小微等可能使用自定义选择菜单，无法保证所有地方都出现“记录”；这时可使用分享或复制后的快捷入口。公众号链接只保存为稍后阅读，不自动抓取文章全文。

## 快速开始

### Windows

从源码运行的方法见下文。若使用自行打包的版本，解压整个 `Shiji` 文件夹后运行 `Shiji.exe`，保留同目录 `_internal` 文件夹。

默认数据目录为 `D:\Codex\data\shiji-desktop`。没有 D 盘，或需要隔离运行时，在启动进程前指定：

```powershell
$env:SHIJI_DATA_DIR = Join-Path $env:LOCALAPPDATA 'Shiji'
python windows/app.py
```

- `Ctrl+N`：新建笔记。
- `Ctrl+S`：保存当前修改。
- `Ctrl+Alt+N`：记录已复制的剪贴板文字，不自动模拟复制选区。

### Android

Android 8.0+，目标 SDK 35。自行构建并安装 APK 后，可从其他应用分享到“记录到拾记”。在设置中开启快捷入口；悬浮按钮需要系统授权，也可以使用通知入口。

HyperOS 可能需要额外允许后台弹出界面。快捷入口只在主动点击后读取一次剪贴板，不持续监控剪贴板。

### 局域网同步

1. 手机与电脑连接同一局域网。
2. 电脑打开“设备同步”，选择与手机同网的地址，点击“开启同步 / 刷新配对码”。
3. 手机：设置 → 配对与一键同步 → 扫描电脑配对二维码。
4. 后续电脑开启同步后，手机点“一键同步”，通常无需重新扫码。

无需部署公网服务器或创建云账号。**电脑在开启同步时充当局域网服务端**，监听 TCP 42198，退出程序后停止。若 Windows 提示防火墙权限，仅允许可信的专用网络。

访客 Wi-Fi 隔离可能导致连接失败。电脑 IP 变化或撤销配对后，可能需要重新扫码。

### AI 整理

#### 推荐使用硅基流动 API

拾记已适配并实测硅基流动的 **DeepSeek Flash**，推荐作为笔记整理的入门选择。程序只提交尚未整理的摘录，并限制每日自动整理频率，减少重复消耗；对于日常少量短摘录，Token 开销较低，**16 元额度适合作为轻量笔记整理的起步额度**。实际可使用多久取决于笔记长度、整理频率和模型价格。

- **邀请注册链接：[点击注册硅基流动](https://cloud.siliconflow.cn/i/yTGHC9lP)**
- **邀请码：`yTGHC9lP`**

注册并完成实名认证后，可前往 **活动中心 → 认证专享礼**，手动领取 **16 元通用代金券**，用于抵扣 API 调用费用。通过上方邀请链接注册并满足活动条件时，邀请双方还可按平台规则获得邀请奖励。

领取后，在硅基流动控制台创建自己的 API 密钥，填入拾记的 AI 设置即可。请勿将密钥填写到 GitHub、Issue 或公开笔记中。

> 活动规则核对于 2026-11-29：[硅基流动官方“推荐官”计划说明](https://www.siliconflow.cn/developer-talk/od7wj9rr23p95uhihmhrombp)。官方当前公布的活动截止日期为 2026-12-31，代金券自获得之日起 180 天内有效；领取资格、到账及使用规则以平台活动页面和账户显示为准。上方链接含作者邀请码，作者可能获得邀请奖励。

#### 在拾记中配置

电脑首页“AI 设置”，手机“整理 → AI 接口设置”。默认预填：

```text
Base URL: https://api.siliconflow.cn/v1
Model:    deepseek-ai/DeepSeek-V4-Flash
API Key:  由使用者在软件中自行填写
```

模型权限和可用名称以服务商账户为准。适配器使用 Chat Completions JSON 接口；默认请求包含 `enable_thinking=false`，其他兼容服务未逐一验证。

- 可手动整理，也可开启本机每日自动整理。
- 只处理尚未整理的有效文字摘录版本，跳过纯链接、回收站和已有整理稿。
- 原文不被覆盖；整理稿记录来源版本，可回看当时的原文快照。
- 快捷记录、分享接收和设备同步不会主动触发 AI。
- 每天最多自动检查一次；失败不自动循环请求，可手动重试。当天成功后，新增内容留待次日。
- 每批最多 20 条，常规输入上限 6 万 UTF-16 字符；超过此长度的单条笔记独立发送，不截断。余下内容下次处理。
- 最大输出 8192 tokens、读取超时 90 秒。空内容、截断或失败不会标记为已处理。

建议只在一端开启自动整理，结果再同步到另一端。**两端离线时无法协调同时发起调用**，可能分别生成整理稿；已同步的处理标记可避免后续重复处理。

若先启动电脑、之后才同步手机的新摘录，可手动整理。AI 是辅助稿，请结合原文核实；网络请求和费用由你配置的服务商处理。

![整理稿演示](docs/images/windows-review.png)

## 隐私与安全

- 仓库不含作者 API 密钥、加密 API 配置、真实笔记、备份、设备证书私钥或 Android 签名私钥。
- Windows 的 AI 配置使用当前账户 DPAPI 加密；Android 使用 Keystore AES-GCM。密钥不随笔记同步或导出。
- 只有 AI 请求才会将本次摘录正文发送给配置的服务商；不把设备凭据或原文来源字段加入提示资料。
- 局域网同步使用 TLS 和二维码中的证书指纹校验；每台设备有独立令牌，电脑保存令牌哈希。
- 同步和数据备份不等于磁盘加密。SQLite 和 JSON 备份中的笔记正文可读，请自行保护设备与备份。

详见 [安全说明](SECURITY.md) 与 [架构说明](docs/ARCHITECTURE.md)。

## 从源码构建

### Windows 开发与测试

已在 Windows 11 / Python 3.14 验证。需要带 Tkinter 的 Python。

```powershell
# 示例将依赖、缓存和临时目录放在 D 盘；路径可自行调整。
New-Item -ItemType Directory -Force D:\Codex\temp | Out-Null
$env:TEMP = 'D:\Codex\temp'
$env:TMP = $env:TEMP
$env:PIP_CACHE_DIR = 'D:\Codex\pip-cache'
python -m venv D:\Codex\venvs\shiji
& D:\Codex\venvs\shiji\Scripts\python.exe -m pip install -r windows/requirements.txt
& D:\Codex\venvs\shiji\Scripts\python.exe windows/app.py
```

```powershell
Push-Location windows
& D:\Codex\venvs\shiji\Scripts\python.exe -m unittest -v test_sync test_review
Pop-Location
powershell -ExecutionPolicy Bypass -File windows/build.ps1 -Python D:\Codex\venvs\shiji\Scripts\python.exe
```

打包输出到仓库 `dist/windows`。测试使用隔离临时数据库和模拟 AI 响应；DPAPI 测试要求 Windows。测试不会读取个人 API 配置或调用收费模型。

### Android 构建

当前保留已经实测的轻量构建链，暂未提供 Gradle Wrapper。需要 JDK 8，以及以下工具，可通过 `android/build.ps1` 参数指定其位置：

| 参数 | 用途 |
| --- | --- |
| `JdkBin` | JDK 8 的 bin 目录 |
| `BuildTools` | 30.x 工具，包含 D8、core-lambda-stubs、zipalign、apksigner |
| `AaptTools` | 35.x 工具，包含 aapt2 |
| `AndroidJar` | Android API 35 的 android.jar |
| `DesugarJar` | API 30 的 android.jar，供当前 D8 构建链使用 |
| `ZxingJar` | ZXing core 3.5.3 |

脚本默认工具路径位于 `D:\Codex\tools\android`；其他路径可传参覆盖。ZXing 的下载地址、校验值见 [第三方组件](THIRD_PARTY_NOTICES.md)。依赖不会由构建脚本自动下载。

```powershell
powershell -ExecutionPolicy Bypass -File android/build.ps1
```

脚本在 `android/build` 生成新的本地开发签名，输出 `dist/shiji-debug.apk`。**私钥不纳入 Git，每位开发者自行保管。** 用新签名无法覆盖安装不同签名的旧 APK；升级已有安装前先导出备份，不要直接卸载丢失数据。

`android/qa` 保留隔离数据校验源码；原型阶段已在实机运行同步、迁移、每日整理、失败重试与跨语言 HTTPS 校验，暂未封装为一键测试命令。

## 项目结构

```text
android/             原生 Java、SQLite、分享/捕获入口、局域网客户端
  qa/                隔离测试与跨语言协议校验源码
windows/             Tkinter、SQLite、HTTPS 同步端、AI 适配器
  test_sync.py       同步与 TLS 测试
  test_review.py     整理规则、密钥加密与响应适配测试
docs/                架构及演示截图
```

## 当前边界

- 个人试用阶段，未在所有 Android/HyperOS 版本上验证。
- 已实测 Redmi K50 Ultra（Android 15 / HyperOS 3.0.3.0）和 Windows 11；不代表已在 Xiaomi 15 Ultra 上验证。
- 手动局域网同步，没有公网中继、后台自动同步或云端托管。
- 每次交换完整历史；中断后可幂等重试，没有字节级断点续传。
- 最多 5000 个历史版本、单次协议和备份读取上限 20 MB、单条笔记最多 20 万 UTF-16 字符；没有历史压缩。
- 0.3.0 使用同步协议 2，新整理稿需两端均升级到 0.3.0；旧电脑程序不应操作升级后的数据目录。
- Markdown 展示为原生文本，标题、列表、代码支持有限，并非完整富文本编辑器。
- 应用关闭或被系统终止时，尚未返回的 AI 结果可能无法保存；再次请求可能重新计费。

## 参与贡献

欢迎提交 Issue 说明机型、系统版本、复现步骤和预期行为。请先移除 API 密钥、配对码、真实笔记、数据库与日志中的敏感内容。提交代码前运行 Windows 测试；Android 入口变化请说明实机验证范围。

后续方向：更完整的 Markdown 阅读体验、可复用的 Android 构建流程、历史压缩、更多设备兼容性验证。

## 许可证

项目原创代码使用 [MIT License](LICENSE)。第三方依赖保留其各自许可证，见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
