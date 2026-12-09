## Summary

`zh-CN` was **94 keys short** of `en/` at `c6f5e3a`, so several recently added
features rendered in English inside an otherwise Chinese UI. This PR fills all
of them. No existing translation is changed or removed.

| File | Added | Area |
|---|---:|---|
| `config.json` | 37 | Reasoning budget, prompt template, parallel sessions, unified KV cache, context checkpoints, MoE CPU offload, AutoFit (llama.cpp / MLX / Yuzu), MLX disk cache, preset save flow |
| `developer.json` | 17 | Remote MCP toggle, server start/stop errors, endpoint labels |
| `settings.json` | 16 | Navigation bar position, model defaults, default context length, AutoFit minimum, JIT TTL |
| `models.json` | 15 | Load-guardrail dialogs (memory estimate, not-enough-resources) and the model source variant picker |
| `chat.json` | 7 | Clear last-used model, folder creation error, draft-token stats |
| `download.json` | 1 | WSL installation status |
| `shared.json` | 1 | Beta badge |

## Translation conventions

Vocabulary already present in `zh-CN/` is reused so strings stay consistent:

| English | Used | Precedent in existing keys |
|---|---|---|
| `context length` | 上下文长度 | `config.llm.load.contextLength/title` |
| `guardrails` | 模型加载保护 | `settings.modelLoadingGuardrails.label` |
| `draft tokens` | 草稿token | `chat.speculativeDecodingVisualization/*` |
| `Beta` | 测试版 | `settings.backendDownloadChannel.value.beta` |
| `TTL` | TTL (kept) | `developer.serverOptions/jitModelLoadingTTL/hint` |
| `MCP`, `GPU`, `AutoFit`, `KV`, `MoE` | kept as-is | technical terms |

Other choices:

- **Placeholders verbatim**: `{{percentage}}`, `{{accepted}}`, `{{total}}`,
  `{{value}}`, `{{maxWords}}`, `<altOptionKey />`
- **Product and protocol names untranslated**: LM Studio, OpenAI, Anthropic,
  MCP, Markdown, WSL, MLX, llama.cpp
- **Error strings**: `Failed to ...` → `...失败`, matching existing
  `actions/*/error` entries
- **Full-width quotes** in UI copy (`“强制加载”`), matching surrounding style

## Verification

- All 94 keys exist in `en/` and were absent from `zh-CN/`
- Key order in every touched file now matches `en/` path order exactly
- After the change, 0 keys are missing from `zh-CN/` relative to `en/`
  (13 `presets.commitChanges*` entries that upstream renamed to
  `saveChanges*` remain in `zh-CN/` and are intentionally left untouched)
- Placeholders compared key-by-key against `en/`: no mismatch introduced
- Files stay valid JSON, UTF-8, with original indentation and original line
  endings (LF/CRLF preserved per file)
- Diff is `+102 / -2`; the two "removed" lines are pre-existing keys that only
  gain a trailing comma because new keys follow them

## CLA

I have read the CLA Document and I hereby sign the CLA
