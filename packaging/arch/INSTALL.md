# Arch Linux / CachyOS 安装

本 fork 用 `makepkg` 将 Water-Run 的正式版 deb 重新打包为 pacman 可管理的 `deepseek-harness-uncensored-bin`，包含官方 Electron、应用运行时、桌面图标和 `dshu://` 协议入口。支持 `x86_64` 和 `aarch64`；不会占用已有 CLI 包的 `/usr/bin/dsh`。

## 安装与更新

从[本 fork 的 Releases](https://github.com/qmf9629/deepseek-harness-uncensored/releases) 下载与本机架构匹配的 `.pkg.tar.zst` 和 `SHA256SUMS`，放到同一目录后执行：

```sh
sha256sum --ignore-missing -c SHA256SUMS
sudo pacman -U ./deepseek-harness-uncensored-bin-*.pkg.tar.zst
deepseek-harness-uncensored
```

也可以从应用菜单启动 **DeepSeek Harness Uncensored**。后续下载新版包，再执行同一条 `pacman -U` 命令。此流程发布的是未签名安装包，没有配置 pacman 软件源；普通 `pacman -Syu` 不会自动发现本 fork 的新版。应用内更新沿用官方发行源，Arch 安装请通过 pacman 更新。

## 自动构建

[Arch Linux package](../../.github/workflows/arch-package.yml) 每 8 小时检查上游最新稳定版 Release，计划时间为北京时间每日 00:29、08:29、16:29（UTC 00:29、08:29、16:29）。GitHub 定时任务可能延迟。仅当对应版本尚未完整发布两个架构的包时才构建；草稿和预发布版本不参与同步。打包文件推送到 `main` 或手动运行时也执行同一检查，已发布的版本跳过构建。手动运行可填 `upstream_tag`，例如 `v2026.12.07.0`；留空选择最新稳定版。发布标签为 `arch-v<上游版本>-<pkgrel>`，发布资产包含两个架构的包、校验清单和构建使用的 PKGBUILD。

构建脚本从 GitHub Release API 读取 SHA-256，拒绝缺失校验和、重复资产和非官方地址，再由 `makepkg` 验证下载内容。两个架构都在 Arch Linux 容器中重新打包，不需要执行 ARM 二进制。应用文件保留在 `/opt/DeepSeek Harness Uncensored`，Chromium 沙箱保留所需权限。

fork 默认跳过 [E2E (real DeepSeek API)](../../.github/workflows/e2e.yml)，打包不需要 API 密钥。如需运行真实 API 测试，在仓库 Actions 配置中设置变量 `DSH_RUN_REAL_API_E2E=true`，并添加 Secret `DEEPSEEK_API_KEY_EXTERNAL`；启用后缺少密钥仍会导致预检失败。

## 本地打包

本机需要 Arch 系发行版以及 `base-devel`、`git`。在仓库根目录执行：

```sh
cd packaging/arch
makepkg -si
```

仓库中的 PKGBUILD 固定一个正式版本；自动构建会根据已校验的 Release 元数据生成当前版本的配方。修改配方后增加 `pkgrel`，可重新发布同一上游版本的修订包。
