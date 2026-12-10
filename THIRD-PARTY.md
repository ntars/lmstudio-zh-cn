# 第三方声明

本仓库代码与文档采用 MIT 许可（全文见 `LICENSE`），全仓单一许可、不按目录分层，
`pr-official/` 与 `dict/`、脚本同属 MIT，不设例外。
以下内容不在 MIT 覆盖范围内，逐项列出。

## 本项目

`lmstudio-zh-cn` 是非官方的社区翻译项目，与 LM Studio 团队（Element Labs, Inc.）无关，未获其背书或赞助。

本仓库仅包含：

- 翻译词典（`dict/*.json`）
- 补丁脚本（`patch.py` 及平台安装脚本）
- 文档

**不包含** LM Studio 的任何源代码、编译产物或二进制文件。

## LM Studio

LM Studio 的著作权归其开发者所有。使用本补丁前请阅读并遵守 [LM Studio 的服务条款](https://lmstudio.ai/terms)。

本补丁修改的是你本地安装中已存在的文件，仅为界面显示层的文本替换。修改后的应用仍受 LM Studio 原有许可约束。

## 官方本地化仓库

`pr-official/` 目录包含面向 [lmstudio-ai/localization](https://github.com/lmstudio-ai/localization) 的译文补丁。该上游仓库以 Apache-2.0 许可发布，本目录内容仍按本仓库的 MIT 提供——MIT 可单向并入 Apache-2.0，提交合并不需要在本仓库内另立第二份许可。

## 参考的社区项目

在调研阶段参考了以下同类项目的思路：

- [lmstudio-ai/localization](https://github.com/lmstudio-ai/localization) —— 官方词库
- [C2H12O6/lm-studio-simplified-chinese](https://github.com/C2H12O6/lm-studio-simplified-chinese) —— 早期社区补丁
- [iori7126/lmstudio-zh-cn-patch](https://github.com/iori7126/lmstudio-zh-cn-patch) —— Windows 深度汉化，SHA256 锁定思路

本项目未复制上述项目的代码；词典与脚本为独立实现。