# Antigravity Starlight Kit（反重力星穹少女主题 + 无边框透明桌面启动特效套件）

一套为 **Antigravity** 打造的零侵入原创视觉美化套件，包含：
1. **Antigravity 深色动态主题插件**（`theme-plugin/`）：以原创拟人角色「反重力星穹少女」为主体，内置首页与对话页全套循环动态 `.webp` 壁纸、阅读栏星轨微动效 `.svg`，以及 60 FPS 首页启动特效预设。
2. **Windows 无边框、无背景纯透明桌面启动器**（`desktop-launcher/`）：基于 Windows 原生 `.NET WPF` 硬件加速编译，点击桌面快捷方式后直接在桌面空间悬浮播放「左右双光点中心对撞 → 中心向外展开 `Antigravity` 发光艺术字 → 右侧纯透明抠图角色闭眼到睁眼觉醒」的 6.2 秒电影级启动特效，同时后台零侵入拉起原版 Antigravity。
3. **Agent 自动配置 Skill**（`.agents/skills/setup-antigravity-starlight/SKILL.md`）：将本目录作为工作区打开后，AI Agent 可自动识别该 Skill 并完成检测、部署、编译、校验与个性化微调。

---

## 目录结构

```text
D:\antigravity-starlight-kit\
├── README.md                                  # 项目说明
├── install.ps1                                # 一键自动安装脚本（主题 + 启动器 + 桌面快捷方式）
├── uninstall.ps1                              # 一键无残留卸载脚本
├── .agents\
│   └── skills\
│       └── setup-antigravity-starlight\
│           └── SKILL.md                       # Antigravity Agent 自动配置 Skill
├── theme-plugin\                              # Antigravity 官方主题插件包
│   ├── plugin.json
│   ├── themes\
│   │   ├── antigravity-starlight.json         # 柔和循环动态壁纸版
│   │   └── antigravity-starlight-launch.json  # 首页 60FPS CSS 启动特效版
│   └── assets\
│       ├── logo.png
│       ├── home-antigravity.webp
│       ├── chat-antigravity.webp
│       ├── chat-column.svg
│       └── home-launch-intro.svg
├── desktop-launcher\                          # Windows 无边框纯透明桌面启动器
│   ├── AntigravitySplashLauncher.cs           # 60FPS WPF 透明悬浮启动特效完整源码
│   ├── build.ps1                              # 零依赖构建脚本（调用系统自带 csc.exe）
│   ├── AntigravitySplashLauncher.exe          # 预编译 64 位启动器（支持 --preview / --duration / --target）
│   └── assets\
│       ├── antigravity-starlight.ico
│       ├── logo-art.png
│       ├── char-closed-cutout.png
│       └── char-open-cutout.png
├── source-art\                                # 高清原画素材（方便二次创作或重绘）
└── scripts\                                   # 动态壁纸合成、透明抠图与 WCAG 校验脚本
```

---

## 快速使用

### 方式一：让 AI Agent 自动配置（推荐）
在 Antigravity 中打开 `D:\antigravity-starlight-kit` 作为工作区，直接对 Agent 说：
- `帮我自动配置这套星穹主题和桌面启动特效`
- `把桌面启动动画节奏改成 5 秒并重新预览`
- `帮我卸载桌面启动器但保留主题插件`

Agent 会自动加载 `.agents/skills/setup-antigravity-starlight/SKILL.md` 并执行全流程配置与校验。

### 方式二：命令行一键安装
在 PowerShell 中进入项目目录运行：

```powershell
# 一键安装主题插件 + 部署透明桌面启动器 + 创建桌面快捷方式并立即预览
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Preview

# 自定义播放时长（例如 5 秒）并重新编译
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Rebuild -Duration 5.0 -Preview

# 仅纯预览桌面透明启动动画（不重复启动软件）
.\desktop-launcher\AntigravitySplashLauncher.exe --preview
```

安装完成后，在 Antigravity 中打开 **Customizations / Plugins → Antigravity 星穹少女主题**，点击对应主题卡片上的 **Apply** 即可启用动态背景。

### 安全卸载（零残留）
```powershell
powershell -ExecutionPolicy Bypass -File .\uninstall.ps1
```
本套件**绝不修改**原版 `Antigravity.exe`、安装包或原始桌面快捷方式，随时可干净移除。
