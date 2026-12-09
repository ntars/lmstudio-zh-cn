# 更新日志

格式参照 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [1.0.0] - 2026-12-09

首个版本。

### 新增

- **跨平台补丁器 `patch.py`**
  - 自动探测 macOS / Windows / Linux 的 LM Studio 安装目录
  - 读取 `package.json` 显示应用版本
  - `--dry-run` 预览、`--restore` 恢复、`--list` 列备份、`--path` 手动指定、`--no-sign` 跳过重签
  - macOS 自动 `codesign --force --deep --sign -` 重签名

- **五类词典分离**（共 3377 条）
  - `dict/ui.json` 3197 条通用 UI 文案
  - `dict/nav.json` 14 条导航/路由短词
  - `dict/time.json` 5 条相对时间
  - `dict/docs_title.json` 48 条文档标题
  - `dict/docs_desc.json` 144 条文档简介

- **语境锚定的替换规则**
  - 属性直挂字符串、数组边界裸字符串
  - 限定 UI 属性语境的三元分支
  - 导航条分段控件 `displayName` / `hint`
  - 路由映射表、`routeName` 属性
  - 相对时间模板与字面量
  - 文档 `metadata:{title,description}`

- **四层安全机制**
  - 三元替换的语境锚定（阻止键盘码误改）
  - 键盘码/事件名/枚举值黑名单 + 短词过滤
  - 逐文件 `node --check`，失败自动回滚该文件
  - 全量备份，`--restore` 按时间正序回溯取最早版本

- **平台安装脚本**：`install.sh`（macOS/Linux）、`install.ps1` + `install.bat`（Windows）

- **官方 PR 补丁包 `pr-official/`**
  - 补齐 `lmstudio-ai/localization` 的 `zh-CN` 缺失键 57 条
  - 键序与 `en/` 完全一致，仅新增不修改
  - 附 `PR_BODY.md` 与 `HOWTO.md`（含 CLA 声明步骤）

### 已验证

- LM Studio **0.4.30+2** / macOS (Apple Silicon)
- 184 个 renderer bundle 全部通过 `node --check`
- 重签名、启动、界面中文、`--restore` 回滚、回滚后再打补丁，全流程可重复

### 已知限制

- 应用自动更新会覆盖补丁，需重跑脚本
- 不修改 Chromium 原生 UI（`.pak` 资源）
- 模型名、API 路径、CLI 命令、代码片段、模型卡远端描述不翻译