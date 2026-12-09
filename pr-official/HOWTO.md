# 提交官方 PR 操作步骤

目标仓库：<https://github.com/lmstudio-ai/localization>（Apache-2.0）

本目录的 `zh-CN/` 已包含补齐后的 9 个 JSON 文件，可直接覆盖到你的 fork 中。

## 1. Fork 并克隆

```bash
gh repo fork lmstudio-ai/localization --clone
cd localization
```

## 2. 建分支并覆盖文件

```bash
git checkout -b fix/zh-CN-missing-keys

# 用本目录的 zh-CN/ 覆盖
cp /Users/ntars/Documents/Github/lmstudio-zh-cn/pr-official/zh-CN/*.json zh-CN/
```

## 3. 确认 diff 只含新增键

```bash
git diff --stat
# 预期：6 files changed, 57 insertions(+)

git diff zh-CN/ | grep '^-' | grep -v '^---'
# 预期：无输出（没有任何删除行）
```

## 4. 提交

```bash
git add zh-CN/
git commit -m "zh-CN: fill 57 missing keys

Cover keys absent from zh-CN but present in en:
- developer.json (17): remote MCP options, server start/stop errors, endpoint labels
- settings.json (16): nav bar position, model defaults, default context length,
  AutoFit minimum, JIT TTL
- models.json (15): model loading guardrails memory estimate and
  insufficient-resource prompts, model source variants
- chat.json (7): clear last used model, create folder error, draft token stats
- download.json (1): WSL install status
- shared.json (1): Beta label

Terminology follows existing zh-CN files (context length = 上下文长度,
guardrails = 模型加载保护, draft tokens = 草稿token, Beta = 测试版).
All placeholders ({{...}}, <altOptionKey />) preserved.
No existing translations modified."
```

## 5. 推送并开 PR

```bash
git push -u origin fix/zh-CN-missing-keys
gh pr create --repo lmstudio-ai/localization \
  --title "zh-CN: fill 57 missing keys" \
  --body-file /Users/ntars/Documents/Github/lmstudio-zh-cn/pr-official/PR_BODY.md
```

## 6. 在 PR 中发 CLA 声明

PR 创建后，**立即在该 PR 下单独发一条评论**（官方要求逐 PR 声明）：

```
I have read the CLA Document and I hereby sign the CLA
```

## 注意事项

- **不要**在这个 PR 里附带任何修改编译产物（`main_window.js` 等）的内容，官方只接受 `.json` 词条。
- 若上游在你提交前已更新 `en/`，先 `git pull --rebase`，再重跑本目录的 `build_pr.py` 生成最新对齐文件。
- 单个 PR 只做一件事。硬编码补丁属于本仓库自建方案，不走官方 PR。

## 重新生成对齐文件

若上游 `en/` 变动：

```bash
# 拉取最新上游
cd /path/to/localization && git pull

# 重建
cd /Users/ntars/Documents/Github/lmstudio-zh-cn/pr-official
python3 build_pr.py     # 需先修改脚本内 EN_DIR / ZH_DIR 指向本地仓库
```
