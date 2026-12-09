[简体中文](README.md) | [English](README_EN.md)

# LM Studio 简体中文界面补丁

**一键把 LM Studio 界面换成简体中文。macOS / Windows / Linux 通用，覆盖 3377 条 UI 文案，含官方词库管不到的硬编码部分。**

LM Studio 官方已提供简体中文（`zh-CN`），但覆盖并不完整：官方词库只翻译「通过 i18n 键管理的文本」，编译进 bundle 的硬编码字符串（导航名、路由名、相对时间、内置文档简介、三元状态文案）从未被翻译。这些位置在界面上直接暴露英文。

本项目做两件事：

1. **对齐官方词库缺漏** —— 官方 `zh-CN` 目前覆盖 856/913 键（93.3%），本项目已整理出补齐全套缺失键的补丁包（`pr-official/`），可直接提交上游 PR。
2. **补齐硬编码 UI** —— 在官方词库之外，替换 bundle 里 3000+ 处硬编码显示字符串，覆盖设置页 tab、模型服务器窗口、相对时间、文档卡片、空状态提示等。

> 非官方项目，与 LM Studio 团队无关。不包含、不分发 LM Studio 主程序。

![Status](https://img.shields.io/badge/status-stable-2ea44f?style=flat-square)
![LM Studio](https://img.shields.io/badge/LM%20Studio-0.4.30%2B2-6f42c1?style=flat-square)
[![License](https://img.shields.io/badge/license-MIT-blue?style=flat-square)](./LICENSE)

## 效果

| 位置 | 官方 zh-CN | 本项目 |
|---|:---:|:---:|
| 侧栏 / 导航 / 设置页 | ✅ | ✅ |
| 设置 tab、section 标题 | 部分 | ✅ |
| 模型服务器窗口 | 部分 | ✅ |
| 相对时间（`2 days ago`） | ❌ | ✅ |
| 内置文档卡片简介 | ❌ | ✅ |
| 空状态 / 三元状态文案 | ❌ | ✅ |
| 模型加载保护提示 | ❌ | ✅ |

## 安装

前置条件：**Python 3.8+**（必需）、**Node.js**（可选，用于语法校验，强烈建议装）。

### macOS / Linux

```bash
git clone https://github.com/ntars/lmstudio-zh-cn.git
cd lmstudio-zh-cn
chmod +x install.sh
./install.sh
```

macOS 上脚本会自动 `codesign` 重签名 —— 这一步是必需的，改了 bundle 而不重签，应用无法启动。

### Windows

双击 `install.bat`，或在 PowerShell 中：

```powershell
git clone https://github.com/ntars/lmstudio-zh-cn.git
cd lmstudio-zh-cn
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

### 手动

```bash
python3 patch.py                      # 自动探测安装路径并应用
python3 patch.py --path "/path/to/LM Studio.app"
python3 patch.py --dry-run            # 只统计，不写文件
python3 patch.py --restore            # 恢复原版界面
python3 patch.py --list               # 查看备份
python3 patch.py --no-sign            # 跳过 macOS 重签名
```

## 工作原理

LM Studio 是 Electron 应用，UI 文本编译进 `.webpack/renderer/*.js`。本项目按 class 分类的词典施加替换：

| 词典 | 条目 | 作用范围 |
|---|---:|---|
| `dict/ui.json` | 3197 | 通用 UI 文案（`children`/`label`/`title`/`tooltip`/`placeholder` 等属性） |
| `dict/nav.json` | 14 | 导航名、路由名、文件管理器菜单等短词 |
| `dict/time.json` | 5 | 相对时间（`1 day ago` → `1 天前`） |
| `dict/docs_title.json` | 48 | 内置文档标题 |
| `dict/docs_desc.json` | 144 | 内置文档简介 |

替换按**语境锚定**，不做全局字符串替换：

- 属性直挂字符串 `children:"..."`、`title:"..."` 等
- 数组/对象边界处的裸字符串
- **限定在 UI 属性语境内的**三元分支 `cond?"A":"B"`
- 导航条分段控件的 `displayName` / `hint`
- 路由映射表 `APP_PAGE_PATHS.models,"Library"`
- 相对时间模板 `` `${n} days ago` ``
- 文档 `metadata:{title,description}`

### 安全机制

这是本项目最看重的部分 —— 改 bundle 很容易把应用改坏。四层防护：

1. **语境锚定** —— 三元替换必须左邻 UI 属性名，否则不匹配。这条规则挡掉了会导致键盘处理失效的一类误改：`13:"Enter"`、`46:"Delete"` 是键盘码映射，不是 UI 文案。
2. **黑名单** —— 键盘码、事件名、枚举值（`Enter`/`Escape`/`keydown`/`Done`…）永不作为裸字符串替换；单个短英文单词（<8 字符、无空格）也一律跳过，宁可漏译不可误改。
3. **逐文件语法校验** —— 每个文件写完立刻 `node --check`，不通过立即从备份回滚该文件，其余文件继续。
4. **全量备份** —— 每次运行写入 `~/.lmstudio/translation-backup/patch-<时间戳>/`，`--restore` 按时间正序回溯所有批次，取每个文件最早版本，回到真正的原始状态。

## 已验证

在 **LM Studio 0.4.30+2 / macOS (Apple Silicon)** 上完整验证：

- 184 个 renderer bundle 全部通过 `node --check`
- `codesign --force --deep --sign -` 重签成功
- 应用正常启动，界面为简体中文
- `--restore` 回滚后英文恢复、语法正常
- 回滚后再次打补丁，流程可重复

## 给官方提交翻译

`pr-official/` 目录包含提交到 [lmstudio-ai/localization](https://github.com/lmstudio-ai/localization) 所需的全部内容：

- `zh-CN/*.json` —— 补齐 94 个缺失键后的完整文件，键序与 `en/` 一致
- `PR_BODY.md` —— PR 描述
- `HOWTO.md` —— 逐步操作步骤（含 CLA 声明）

官方仓库只接受 `.json` 词条，不接受改动编译产物。硬编码补丁属于本项目自建方案，不走官方 PR。

## 已知限制

- **应用更新会覆盖补丁** —— LM Studio 自动更新后需重新运行本脚本
- **不修改 Chromium 原生 UI** —— 文件选择框等由 Electron `.pak` 资源控制，不在范围内
- **模型名、API 路径、CLI 命令、代码片段不翻译** —— 有意保留
- **模型卡描述来自 Hugging Face，不做翻译** —— 那是远端内容，不是界面文案
- **版本漂移** —— LM Studio 改版可能改变 bundle 结构，届时需更新词典

## 贡献

欢迎补充翻译或修正误译。见 [CONTRIBUTING.md](CONTRIBUTING.md)。

最直接的参与方式：往 `dict/ui.json` 加条目，然后 `python3 patch.py --dry-run` 看是否命中。

## 许可

[MIT](./LICENSE)

本仓库仅包含翻译词典与补丁脚本，不包含 LM Studio 的任何代码或二进制文件。
