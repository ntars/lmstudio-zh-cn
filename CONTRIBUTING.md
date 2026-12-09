# 贡献指南

## 最简单的参与方式：补词典

不需要读源码。打开 `dict/ui.json`，加一条映射，然后看它是否命中。

```bash
# 1. 加一条
#    dict/ui.json 里追加：
#    "Some new English string": "某个新的中文串"

# 2. 看有没有命中
python3 patch.py --dry-run
```

`--dry-run` 会输出每个文件预计替换多少处。如果数字没变化，说明这条文案在当前版本的 bundle 里不存在，或者被安全规则挡掉了。

## 词典的分类约定

| 文件 | 放什么 | 不放什么 |
|---|---|---|
| `dict/ui.json` | 通用 UI 文案，任意长度 | CLI 命令、代码标识符、URL |
| `dict/nav.json` | 导航名、路由名等**短词**（10 字符内） | 长句 |
| `dict/time.json` | 相对时间整句（`1 day ago`） | 时间单位片段（由脚本自动拼） |
| `dict/docs_title.json` | 内置文档标题 | 文档正文 |
| `dict/docs_desc.json` | 内置文档简介 | 文档正文 |

为什么短词要单独放：`Home`、`Editor`、`Hint`、`Enter` 这类词在 bundle 里同时是键盘码、枚举值和 UI 文案。放在 `nav.json` 里，脚本才会用「导航/路由语境锚定」的规则去匹配；放在 `ui.json` 里会被安全闸门拦住（这是刻意的）。

## 翻译约定

技术术语与产品名保留英文，其余翻译为自然简体中文。

**保留原文：**

- 协议与标准：`MCP`、`API`、`HTTP`、`JSON`、`SSE`
- 硬件与格式：`GPU`、`CPU`、`VRAM`、`GGUF`、`MLX`
- 产品与工具名：`LM Studio`、`LM Link`、`Bionic`、`Hugging Face`、`OpenAI`、`Anthropic`、`Claude Code`、`Codex`
- CLI 命令：`lms load`、`lms server start` 等
- 代码、路径、CSS 类名、i18n 键名

**统一译法（与官方 zh-CN 词库保持一致）：**

| 英文 | 中文 |
|---|---|
| context length | 上下文长度 |
| guardrails | 模型加载保护 |
| draft tokens | 草稿token |
| presets | 预设 |
| token | token |
| TTL | TTL |
| Beta | 测试版 |

占位符必须原样保留：`{{value}}`、`{{percentage}}`、`<altOptionKey />`、`{0}`、`%s`。

## 改代码

`patch.py` 的替换规则集中在文件上半部分的 `P_*` 正则与 `is_safe_bare()`。

**加新规则前请先自问：这条规则会不会误伤代码？**

必须遵守：

- 任何裸字符串替换都要有语境锚定或黑名单兜底
- 新增正则后，用 `--dry-run` 对比改动数；数字暴涨说明规则过宽
- 改完在真实安装上跑一遍完整流程（打补丁 → 启动 → `--restore` → 再打补丁）

## 报告问题

提交 issue 时请附上：

1. LM Studio 版本（设置页可见，或 `python3 patch.py --dry-run` 输出里有）
2. 操作系统与版本
3. 出问题的界面截图
4. `--dry-run` 的完整输出

## 提交翻译到官方

如果你只想改进官方 `zh-CN` 词库（不涉及硬编码），请直接去 [lmstudio-ai/localization](https://github.com/lmstudio-ai/localization) 提 PR，流程见 `pr-official/HOWTO.md`。