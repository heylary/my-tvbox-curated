# Android TV / 红米小米电视终极优化图文教程（去广告 + 极简桌面 + 云端自动 4K 聚合源）

> [!TIP]
> **零 Root、不刷机、不卸载系统应用、每一步均可一键无损恢复。** 本教程以 **红米电视（MiTV-MFTP0，Android 9）** 为实机示范，同样适用于绝大多数 **小米 / 红米 / TCL / 海信 / 索尼 / Google TV** 等 Android TV 设备（三星 Tizen / LG webOS / Roku 等非 Android 电视请参考 [cleanyour.tv/not-android](https://cleanyour.tv/not-android)）。

---

## 最终实机效果一览

| CleanYourTV 极简首页（24h 时钟 + 农历 + 内存监控 + 4 列全铺满卡片） | 右上角「输入源」毛玻璃菜单（HDMI 1~3 / AV 直切） |
| :---: | :---: |
| ![CleanYourTV 首页](docs/images/01-cleanyourtv-home.png) | ![输入源下拉菜单](docs/images/02-inputs-menu.png) |

| 纯净开源「影视 TV」精选 12 站（剔除百余个杂乱低清站） | 首页直达「玩偶 \| 4K」原画海报墙 + 46 个实测秒开直播台 |
| :---: | :---: |
| ![影视 TV 精选 12 站](docs/images/05-fongmi-curated-sites.png) | ![影视 TV 4K 首页](docs/images/06-fongmi-4k-home.png) |

| 已绑定云端每日自动测活源（无需电脑参与） | 开源电视浏览器 TV Bro（现代 Gecko 内核，遥控器搜网页） |
| :---: | :---: |
| ![影视 TV 云端源配置](docs/images/04-fongmi-cloud-settings.png) | ![TV Bro 浏览器](docs/images/03-tvbro-browser.png) |

### 整体方案流程

```mermaid
flowchart LR
    A["1. 开启电视 ADB 调试"] --> B["2. 全量备份 + 安全停用广告/遥测"]
    B --> C["3. 关闭开机广告 + 动画 0.5x 提速"]
    C --> D["4. 安装 CleanYourTV 极简桌面"]
    D --> E["5. 安装影视 TV + TV Bro 浏览器"]
    E --> F["6. 绑定 GitHub Actions 云端 4K 自动源"]
    F --> G["7. 关闭 ADB 调试并重启验封端口"]
```

---

## 懒人速通：只想 2 分钟「一键看 4K 剧 + 央视/卫视直播」

如果不想折腾电脑和桌面，只想解决“会员割裂、画质糊、看央视直播费劲、接口动不动失效”，只需 3 步：

1. **在电视上安装开源纯净版「影视 TV（FongMi）」**：
   - 官方发布页：[FongMi/Release](https://github.com/FongMi/Release/releases)
   - 老电视 / 32 位电视选 **`leanback-armeabi_v7a.apk`**，64 位新盒子选 **`leanback-arm64_v8a.apk`**（U 盘或局域网安装）。
2. **填入云端每日自动测活的精选 4K 聚合源**：
   - 打开「影视 TV」→ 右上角 **设置 → 点播**，用手机扫码填入：
   ```text
   https://gh-proxy.org/https://raw.githubusercontent.com/heylary/my-tvbox-curated/main/dist/tv.json
   ```
   *(推荐点击本仓库右上角 **Fork** 到自己的 GitHub 账号，启用 Actions 后把链接里的 `heylary` 换成你的用户名，即拥有永久私享云端源。)*
3. **解锁真 4K 原画（可选但强烈推荐）**：
   - 点开站点列表最底部的 **「配置中心」→ 夸克网盘 → 夸克扫码登录**，用手机夸克 App 扫一次码即可解锁 `玩偶 4K / 花卷 4K / 木偶 4K / 观影 4K / 原盘 4K` 等全部 4K 蓝光原画站点；不扫码也可直接使用 `光影 / 厂长 / 立播` 免登录高清直连源和 46 个实测秒开的央视/卫视直播。

---

## 完整图文步骤：从系统深度精简到全自动云端 4K

### 准备工作（电脑与电视连在同一 Wi-Fi）

| 准备项 | 说明 |
|---|---|
| 电视端 | Android TV / Google TV，查好电视局域网 IP（如 `192.168.1.50`，在「设置 → 网络」里查看） |
| 电脑端 | 安装 Python 3 和 Git；如需自编译 CleanYourTV 桌面还需 JDK 17 + Android SDK 34 |
| 核心开源项目 | [CleanYourTV](https://github.com/Gathin23/cleanyourtv)（去广告 + 极简桌面）、[my-tvbox-curated](https://github.com/heylary/my-tvbox-curated)（云端每日自动测活 4K 源） |

> [!WARNING]
> **USB 网卡提醒**：部分盒子开启 USB 调试期间会切断 USB 口供电。若电视靠 USB 转网口联网，请一次性完成操作并在结束时关闭调试后重新插拔网卡；普通 Wi-Fi 或机身自带网口无此问题。

---

### 第一步：开启电视 ADB 调试并连接备份

1. **开启开发者选项与网络 ADB**：
   - **小米 / 红米电视**：`设置 → 关于 → 连续按 7 次「产品型号」` → 返回进入 `设置 → 帐号与安全 → ADB 调试 → 允许`。
   - **通用 Android TV / Google TV**：`设置 → 设备偏好设置（或 系统）→ 关于 → 连续按 7 次「版本号 / Build」` → 返回进入 `开发者选项 → 开启 USB 调试`（若有网络调试/无线调试一并开启）。
2. **电脑克隆 CleanYourTV 并准备免装 ADB 的 Python 连接环境**：
   ```powershell
   git clone https://github.com/Gathin23/cleanyourtv
   cd cleanyourtv
   python -m venv tools\venv
   tools\venv\Scripts\python.exe -m pip install -r tools\requirements.txt
   ```
3. **测试连接（将 `<电视IP>` 换成你的真实局域网 IP）**：
   ```powershell
   $env:TV_HOST = "<电视IP>"
   tools\venv\Scripts\python.exe -I tools\tv.py --probe
   ```
   电视屏幕会弹出 **「允许 USB 调试吗？」**，用遥控器勾选「一律允许」并点 **允许**。
4. **先做只读全量备份（非常重要）**：
   ```powershell
   New-Item -ItemType Directory -Force -Path backup\my-tv | Out-Null
   $py = "tools\venv\Scripts\python.exe"
   & $py -I tools\tv.py "pm list packages" | Out-File -Encoding utf8 backup\my-tv\packages.txt
   & $py -I tools\tv.py "pm list packages -d" | Out-File -Encoding utf8 backup\my-tv\packages-disabled.txt
   & $py -I tools\tv.py "getprop" | Out-File -Encoding utf8 backup\my-tv\getprop.txt
   & $py -I tools\tv.py "settings list system" | Out-File -Encoding utf8 backup\my-tv\settings-system.txt
   & $py -I tools\tv.py "settings list global" | Out-File -Encoding utf8 backup\my-tv\settings-global.txt
   ```

> [!TIP]
> **AI 一键代操玩法**：如果你使用 Claude Code、Codex、Gemini CLI 或 Antigravity，直接克隆 `cleanyourtv` 后把仓库里的 `PROMPT.md` 发给 AI 助手并告知电视型号和 IP，AI 会自动帮你匹配机型清单、备份、分批停用并每步截屏验证。

---

### 第二步：安全精简广告/遥测 + 关开机广告 + 动画 2 倍提速

1. **按机型应用经过验证的停用清单**（务必在 `examples/` 找与你型号一致的清单，不要混用其他品牌清单）：
   ```powershell
   # 示例：红米 MiTV-MFTP0（内置核心系统包保护与自动恢复记录）
   powershell -ExecutionPolicy Bypass -File tools\disable.ps1 -TvHost <电视IP> examples\redmi-mitv-mftp0\debloat.txt
   ```
   - 脚本全部采用 `pm disable-user --user 0`（**停用不卸载**），并在 `~/.cleanyourtv/` 自动记录操作前状态，随时可用 `tools\restore.ps1` 无损还原。
   - **绝对不能停用**：Android 核心包、输入源驱动（`com.mediatek.*`）、输入法（搜狗 TV）、系统设置、小米推送白名单服务（`tvpushservice`）。
   - 若不用小爱语音、米家联动与电视管家，还可停用 `com.xiaomi.voicecontrol`、`com.xiaomi.wakeupservice`、`com.xiaomi.mitv.tvmanager`、`com.xiaomi.mitv.karaoke.service`，可再释放约 **111 MB 常驻内存**。
2. **关闭小米/红米开机广告 + 全局动画 2 倍提速**：
   ```powershell
   $py = "tools\venv\Scripts\python.exe"
   # 关闭小米/红米开机广告（撤销：settings delete system boot_ad_switch）
   & $py -I tools\tv.py "settings put system boot_ad_switch 0"

   # 全局动画缩放 1.0 -> 0.5（切应用、弹菜单明显更干脆）
   & $py -I tools\tv.py "settings put global window_animation_scale 0.5"
   & $py -I tools\tv.py "settings put global transition_animation_scale 0.5"
   & $py -I tools\tv.py "settings put global animator_duration_scale 0.5"
   ```

---

### 第三步：安装 CleanYourTV 极简桌面（含小米白名单防踩坑）

> [!IMPORTANT]
> **小米 / 红米国内固件避坑必读**：
> 1. **必须保持小米原桌面 `com.mitv.tvhome` 处于启用状态！** 国内小米固件通过包名白名单限制第三方默认桌面，直接停用原桌面会导致按主页键黑屏。
> 2. 编译 CleanYourTV 时必须传入白名单包名与待机保护进程参数：`-PlauncherApplicationId=com.ts.launcher -PlauncherProcessName=:home`（`:home` 独立进程可防止待机 STR 唤醒时掉回 PatchWall）。

1. **普通 Android TV / Google TV 一键编译安装**：
   ```powershell
   powershell -ExecutionPolicy Bypass -File launcher\build-and-install.ps1 -TvHost <电视IP>
   ```
2. **小米 / 红米白名单机型编译安装（保留原桌面）**：
   - 在 `launcher\app\src\main\res\values\config.xml` 中可自定义：
     - `dock_apps`：底部快捷栏 4 个常用应用
     - `input_action` 与 `input_sources`：如红米 `MiTV-MFTP0` 填 `com.xiaomi.mitv.tvplayer.EXTSRC_PLAY` + `HW5=23, HW6=24, HW7=25, HW8=-, HW2=2, HW3=-, HW4=-`
     - `app_library`：`true`（支持在底部应用库打开普通非 TV 应用）
     - `app_banners`：给没有 TV 横幅图的应用（如夸克网盘、小米影视、QQ 音乐）配上自定义 16:9 渐变横幅图，彻底告别小方格图标
   - 编译并安装：
     ```powershell
     cd launcher
     .\gradlew.bat assembleRelease -PlauncherApplicationId=com.ts.launcher -PlauncherProcessName=:home
     cd ..
     $py = "tools\venv\Scripts\python.exe"
     & $py -I tools\b64push.py launcher\app\build\outputs\apk\release\app-release.apk /data/local/tmp/tvhome.apk
     & $py -I tools\tv.py "pm install -r /data/local/tmp/tvhome.apk"
     & $py -I tools\tv.py "am start -n com.ts.launcher/com.gathin.tvhome.MainActivity"
     & $py -I tools\tv.py "cmd package set-home-activity --user 0 com.ts.launcher/com.gathin.tvhome.MainActivity"
     ```
3. **开启 24 小时制时钟 + 农历日期 + 内存/存储监控 + 无广告时钟屏保**（免重编，推 `config.json` 即刻生效）：
   ```powershell
   '{"clock_format":"24","lunar_date":true,"show_stats":true}' | Out-File -Encoding utf8 my-config.json
   & $py -I tools\tv.py "mkdir -p /sdcard/Android/data/com.ts.launcher/files"
   & $py -I tools\tv.py --push my-config.json /sdcard/Android/data/com.ts.launcher/files/config.json

   & $py -I tools\tv.py "settings put secure screensaver_components com.ts.launcher/com.gathin.tvhome.ClockDream"
   & $py -I tools\tv.py "settings put secure screensaver_enabled 1"
   & $py -I tools\tv.py "am force-stop com.ts.launcher; input keyevent KEYCODE_HOME"
   ```
   - **保留小米影视会员入口**：`com.mitv.tvhome/.MainActivity` 是无需系统特权的公开入口，加入快捷栏即可一键看小米影视会员，看完按主页键秒回 CleanYourTV。

---

### 第四步：安装「影视 TV」+「TV Bro 浏览器」并搭建个人云端自动 4K 源

> [!NOTE]
> 小米国内固件把 `Chrome / UC / 夸克浏览器 / 旧版 TVBox(com.github.tvbox.osc)` 列入了安装黑名单，但 **FongMi 影视（`com.fongmi.android.tv`）** 和 **TV Bro（`com.phlox.tvwebbrowser.gecko`）** 均不在黑名单内。安装前用 `getprop ro.product.cpu.abi` 确认电视是 32 位 `armeabi-v7a` 还是 64 位 `arm64-v8a`。

1. **安装影视 TV 与 TV Bro**：
   - [FongMi/Release](https://github.com/FongMi/Release/releases)：下载对应架构的 `leanback-*.apk`，安装后执行权限授予：
     ```powershell
     adb connect <电视IP>:5555
     adb -s <电视IP>:555 install -r leanback-armeabi_v7a.apk
     adb -s <电视IP>:5555 shell pm grant com.fongmi.android.tv android.permission.READ_EXTERNAL_STORAGE
     adb -s <电视IP>:5555 shell pm grant com.fongmi.android.tv android.permission.WRITE_EXTERNAL_STORAGE
     ```
   - [truefedex/tv-bro](https://github.com/truefedex/tv-bro/releases)：下载对应架构的 `geckoIncluded` 版（自带现代 Gecko 引擎，兼容 Android 9 老系统），安装后将默认搜索引擎切换为 **必应（Bing）** 或 **百度**，接无线键鼠即可像电脑一样上网搜索。
2. **Fork 搭建专属云端每日自动测活源**：
   - 点击本仓库右上角 **Fork** → 打开自己仓库的 **Actions** 启用 **`Update Curated TVBox Config`**；
   - GitHub 云端每天北京时间 **04:00** 自动运行 [`scripts/build_curated.py`](scripts/build_curated.py)，同步最新 4K 爬虫、保留 12 个精选站、并发测活央视/卫视直播并剔除死链，最新结果可随时查看 [`dist/STATUS.md`](dist/STATUS.md)；
   - 在电视「影视 TV → 设置 → 点播」填入 `https://gh-proxy.org/https://raw.githubusercontent.com/<你的用户名>/my-tvbox-curated/main/dist/tv.json`，进入底部 **配置中心** 扫码绑定夸克网盘即可享受真 4K 原画！

---

### 第五步：安全收尾（必做！）与一键恢复

> [!WARNING]
> **务必关闭网络 ADB！** 5555 端口为局域网明文连接，完成后一定要关闭调试并重启电视。

1. 电视端进入 `设置 → 帐号与安全 → ADB 调试 → 关闭`（通用 Android TV 在开发者选项关闭 USB / 无线调试并撤销授权）。
2. **完全重启一次电视**（长按电源键选重启或断电重启），顺便确认无开机广告、直接进 CleanYourTV 桌面。
3. 电脑运行端口验证：
   ```powershell
   tools\venv\Scripts\python.exe -I tools\adb-closed.py <电视IP>
   ```
   输出 `is closed: the TV refused the connection` 即彻底安全收工！

#### 随时一键无损还原
```powershell
# 恢复全部已停用应用与动画缩放
powershell -ExecutionPolicy Bypass -File tools\restore.ps1 -TvHost <电视IP> examples\redmi-mitv-mftp0\debloat.txt com.mitv.tvhome

# 切回小米原版桌面
$py = "tools\venv\Scripts\python.exe"
& $py -I tools\tv.py "pm enable --user 0 com.mitv.tvhome"
& $py -I tools\tv.py "cmd package set-home-activity --user 0 com.mitv.tvhome/.MainActivityUserMode"
& $py -I tools\tv.py "input keyevent KEYCODE_HOME"
```
如不再需要 CleanYourTV 桌面，直接在电视「设置 → 应用」中卸载即可。
