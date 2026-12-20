# 我的精选 4K TVBox 自动聚合源（自动剔除失效站点与死直播流）

> 📖 **完整实机图文优化教程（去广告 + Apple TV 极简桌面 + TV Bro 浏览器 + 云端自动 4K 源 + 一键恢复）请点这里查看：[GUIDE.md](GUIDE.md)**

本项目将上游 250+ 个杂乱站点自动精简为 **12 个精选核心站点**（7 个 4K 夸克原盘蓝光站 + 3 个 1080P 免登录高清备用站 + 我的网盘 / 配置中心），并对央视与主流卫视直播流并发测活，自动删除失效/超时频道。

## 文件说明
- `scripts/build_curated.py`：纯 Python 标准库编写的聚合与测活脚本（零第三方依赖）
- `dist/tv.json`：生成的精简版 FongMi 影视 / TVBox 配置
- `dist/live.txt`：并发测活后的央视 + 卫视高清直播源
- `dist/STATUS.md`：最近一次测活报告（保留/淘汰站点、各频道响应延迟）
- `.github/workflows/update.yml`：GitHub Actions 定时任务（每天北京时间 04:00 自动运行并更新 `dist/`）
- `push-to-tv.ps1`：Windows 本机一键测活并推送到电视 `/sdcard/TV/` 的脚本

---

## 方式 A：升级为云端每天自动更新（推荐，电脑关机也每天更新）

只需要 3 步（全程免费）：

1. 在 GitHub 上新建一个**公开仓库**（例如 `my-tvbox-curated`）。
2. 在本文件夹打开终端推送上去：
   ```powershell
   git init -b main
   git add .
   git commit -m "init: curated 4K TVBox aggregator"
   git remote add origin https://github.com/heylary/my-tvbox-curated.git
   git push -u origin main
   ```
3. 打开 GitHub 仓库的 **Actions** 标签页，确认工作流已启用（可点 **Run workflow** 立刻手动跑一次）。
4. 在电视「影视 TV → 设置 → 点播」里把配置地址改为你的专属云端链接（走国内镜像加速）：
   ```
   https://gh-proxy.org/https://raw.githubusercontent.com/heylary/my-tvbox-curated/main/dist/tv.json
   ```
   *(备用镜像：`https://gh-proxy.com/https://raw.githubusercontent.com/heylary/my-tvbox-curated/main/dist/tv.json`)*

以后 GitHub 每天凌晨 4 点会自动帮你同步最新 4K 爬虫、剔除失效站点与死直播流，电视打开自动生效，再也不用管！

---

## 方式 B：本机一键刷新并推送到电视（无需 GitHub）

临时在电视打开 ADB 调试后，在本目录执行：
```powershell
powershell -ExecutionPolicy Bypass -File push-to-tv.ps1 -TvHost 192.168.31.207
```
电视里已配置 `file:///sdcard/TV/tv.json`，推送完刷新即可生效，即使电脑关机也能正常观看。
