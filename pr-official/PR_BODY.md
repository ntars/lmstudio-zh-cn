# 补齐 zh-CN 缺失词条

## 概述

官方 `zh-CN` 词库目前覆盖 **856/913** 个键（93.3%），存在 **57 个键完全缺失**。缺失项集中在近期新增功能上，用户在界面上会直接看到英文原文。

本 PR 按 `en/` 的键位与顺序补齐这 57 个缺失键，不修改任何现有译文，diff 仅包含新增行。

## 缺失分布

| 文件 | 缺失键数 | 涉及功能 |
|---|---:|---|
| `developer.json` | 17 | 远程 MCP 开关、服务器启停错误、端点标签 |
| `settings.json` | 16 | 导航栏位置、模型默认设置、默认上下文长度、AutoFit、JIT TTL |
| `models.json` | 15 | 模型加载保护（内存估算/资源不足提示）、模型来源变体选择 |
| `chat.json` | 7 | 清除最后使用模型、创建文件夹失败、草稿 token 统计 |
| `download.json` | 1 | WSL 中安装状态 |
| `shared.json` | 1 | Beta 标签 |

## 翻译约定

沿用现有 `zh-CN` 译文中的既定语汇，保证一致性：

| 英文 | 采用译法 | 依据（现有键） |
|---|---|---|
| `context length` | 上下文长度 | `config.llm.load.contextLength/title` |
| `guardrails` | 模型加载保护 | `settings.modelLoadingGuardrails.label` |
| `draft tokens` | 草稿token | `chat.speculativeDecodingVisualization/*` |
| `Beta` | 测试版 | `settings.backendDownloadChannel.value.beta` |
| `TTL` | TTL（保留） | `developer.serverOptions/jitModelLoadingTTL/hint` |
| `MCP` / `GPU` / `AutoFit` | 保留原文 | 技术术语 |

其他处理原则：

- **占位符原样保留**：`{{percentage}}`、`{{accepted}}`、`{{total}}`、`{{value}}`、`<altOptionKey />`
- **产品与协议名不译**：`LM Studio`、`OpenAI`、`Anthropic`、`MCP`、`Markdown`、`WSL`
- **错误提示统一句式**：`Failed to ...` → `...失败`（与现有 `actions/*/error` 保持一致）
- **引号使用中文全角**：`“强制加载”`（与现有文案风格一致）

## 校验

- 键位与 `en/` 完全对齐，顺序一致
- 57 个新增键，0 个既有键被修改
- 所有占位符与 `en/` 逐一比对，无不一致
- JSON 格式：2 空格缩进，UTF-8，与仓库现有文件一致

## CLA

I have read the CLA Document and I hereby sign the CLA
