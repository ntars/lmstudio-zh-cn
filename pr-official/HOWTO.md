# 提交官方 PR 操作步骤

目标仓库：<https://github.com/lmstudio-ai/localization>（Apache-2.0）

本目录的 `zh-CN/` 已包含补齐后的 JSON 文件（与上游 `c6f5e3a` 对齐），可直接覆盖到 fork 中。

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
# 预期：7 files changed, 102 insertions(+), 2 deletions(-)

git diff zh-CN/ | grep '^-' | grep -v '^---'
# 预期：2 行，且都只是锚点行补了尾逗号，文本内容不变
#   "forceReInitPlugin/error": "重启插件失败"        -> 加 ,
#   "speculativeDecodingStats": "已采纳 ..."          -> 加 ,
```

## 4. 提交

```bash
git add zh-CN/
git commit -m "zh-CN: fill 94 missing translation keys

Adds translations for keys present in en/ but missing from zh-CN/.
Synced against upstream c6f5e3a.

  config.json    +37
  developer.json +17
  settings.json  +16
  models.json    +15
  chat.json       +7
  download.json   +1
  shared.json     +1

Two pre-existing lines gain a trailing comma because keys are appended
after them; no translation text is modified or removed. Placeholders
({{...}}, <altOptionKey />) are preserved verbatim and key order matches
en/ exactly."
```

## 5. 推送并开 PR

```bash
git push -u origin fix/zh-CN-missing-keys

# 方式 A：gh CLI（需 pull_requests=write 权限）
gh pr create --repo lmstudio-ai/localization \
  --title "zh-CN: fill 94 missing translation keys" \
  --body-file /Users/ntars/Documents/Github/lmstudio-zh-cn/pr-official/PR_BODY.md

# 方式 B：浏览器（推荐，无 Token 权限要求）
open "https://github.com/lmstudio-ai/localization/compare/main...ntars:fix/zh-CN-missing-keys?expand=1"
```

> **注意**：fine-grained PAT 若未勾选 `Pull requests: Read and write`，
> 调用 `POST /repos/{owner}/{repo}/pulls` 会返回
> `403 Resource not accessible by personal access token`。
> 该权限无法授予以非协作者身份操作的公开仓库，此时只能走方式 B。

## 6. 在 PR 中发 CLA 声明

PR 创建后，**立即在该 PR 下单独发一条评论**（官方要求逐 PR 声明）：

```
I have read the CLA Document and I hereby sign the CLA
```

## 注意事项

- **不要**在这个 PR 里附带任何修改编译产物（`main_window.js` 等）的内容，官方只接受 `.json` 词条。
- 若上游在你提交前已更新 `en/`，先 `git pull --rebase`，再重跑本目录的 `splice_pr.py` 生成最新对齐文件。
- 单个 PR 只做一件事。硬编码补丁属于本仓库自建方案，不走官方 PR。
- `zh-CN/` 里有 13 个 `presets.commitChanges*` 键是上游改名（`commitChanges` → `saveChanges`）后遗留的历史键，本 PR **不删除**它们，以免扩大 diff。

## 重新生成对齐文件

若上游 `en/` 变动：

```bash
# 拉取最新上游
cd /path/to/localization && git pull

# 重建（splice_pr.py 做文本级插入，不动任何已有字节）
cd /Users/ntars/Documents/Github/lmstudio-zh-cn/pr-official
python3 splice_pr.py
```

`splice_pr.py` 与 `build_pr.py` 的分工：

| 脚本 | 作用 | 何时用 |
|---|---|---|
| `build_pr.py` | 提供译文表 `T`，并可整树重建（键序完全对齐 en） | 需要重排键序时；但会重写整文件 |
| `splice_pr.py` | **权威脚本**。词法扫描 en/zh 树，仅在缺失位置插入文本行 | 常规 PR 生成，diff 最小 |

`splice_pr.py` 会从 `build_pr.T` 读取译文，并按实际 JSON 树结构解析键路径——
这很重要，因为像 `llm.prediction.reasoning.budgetTokens/title` 这样的键名本身
含点号，不能简单按 `.` 切分成嵌套路径。