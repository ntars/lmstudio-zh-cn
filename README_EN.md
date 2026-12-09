[简体中文](README.md) | [English](README_EN.md)

# LM Studio Chinese (Simplified) UI Patch

**One command to turn LM Studio's interface into Simplified Chinese. Works on macOS, Windows and Linux. 3,377 UI strings, including the hardcoded ones the official translation can't reach.**

LM Studio ships an official Simplified Chinese (`zh-CN`) locale, but coverage is incomplete: the official locale only translates strings managed by i18n keys. Display strings compiled into the bundles — nav labels, route names, relative timestamps, built-in doc blurbs, ternary status text — are never translated and leak through as English.

This project does two things:

1. **Fill the official locale gaps** — upstream `zh-CN` currently covers 856/913 keys (93.3%). A ready-to-submit patch set lives in `pr-official/`.
2. **Patch hardcoded UI** — beyond the locale, replace 3,000+ hardcoded display strings baked into the bundles: settings tabs, the model server window, relative times, doc cards, empty states.

> Unofficial project, not affiliated with the LM Studio team. Contains no LM Studio code or binaries.

![Status](https://img.shields.io/badge/status-stable-2ea44f?style=flat-square)
![LM Studio](https://img.shields.io/badge/LM%20Studio-0.4.30%2B2-6f42c1?style=flat-square)
[![License](https://img.shields.io/badge/license-MIT-blue?style=flat-square)](./LICENSE)

## Coverage

| Area | Official zh-CN | This project |
|---|:---:|:---:|
| Sidebar / nav / settings | ✅ | ✅ |
| Settings tabs & section titles | Partial | ✅ |
| Model server window | Partial | ✅ |
| Relative time (`2 days ago`) | ❌ | ✅ |
| Built-in doc card blurbs | ❌ | ✅ |
| Empty states / ternary status text | ❌ | ✅ |
| Model loading guardrail prompts | ❌ | ✅ |

## Install

Requires **Python 3.8+**. **Node.js** is optional but strongly recommended — it enables per-file syntax validation.

### macOS / Linux

```bash
git clone https://github.com/ntars/lmstudio-zh-cn.git
cd lmstudio-zh-cn
chmod +x install.sh
./install.sh
```

On macOS the script re-signs the app with `codesign` automatically. This step is mandatory: an ad-hoc modified bundle that isn't re-signed will not launch.

### Windows

Double-click `install.bat`, or use PowerShell:

```powershell
git clone https://github.com/ntars/lmstudio-zh-cn.git
cd lmstudio-zh-cn
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

### Manual

```bash
python3 patch.py                      # auto-detect install path and patch
python3 patch.py --path "/path/to/LM Studio.app"
python3 patch.py --dry-run            # report only, write nothing
python3 patch.py --restore            # revert to the original UI
python3 patch.py --list               # list backups
python3 patch.py --no-sign            # skip macOS re-signing
```

## How it works

LM Studio is an Electron app; UI strings are compiled into `.webpack/renderer/*.js`. The patcher applies class-scoped dictionaries:

| Dictionary | Entries | Scope |
|---|---:|---|
| `dict/ui.json` | 3,197 | General UI strings (`children`/`label`/`title`/`tooltip`/`placeholder`) |
| `dict/nav.json` | 14 | Nav names, route names, file-manager menu items |
| `dict/time.json` | 5 | Relative time (`1 day ago` → `1 天前`) |
| `dict/docs_title.json` | 48 | Built-in doc titles |
| `dict/docs_desc.json` | 144 | Built-in doc descriptions |

Replacements are **context-anchored**, not blind global substitution:

- Property-attached literals: `children:"..."`, `title:"..."`
- Bare literals at array/object boundaries
- Ternary branches **only when preceded by a UI property**
- Segmented nav control `displayName` / `hint`
- Route maps: `APP_PAGE_PATHS.models,"Library"`
- Relative-time templates: `` `${n} days ago` ``
- Doc `metadata:{title,description}`

### Safety

Editing bundles can easily break the app. Four layers of protection:

1. **Context anchoring** — a ternary replacement only fires when the left neighbor is a UI property. This rule alone blocks a whole class of breakage: `13:"Enter"` and `46:"Delete"` are keyboard-code maps, not UI text.
2. **Denylist** — keyboard codes, event names and enum values (`Enter`, `Escape`, `keydown`, `Done`, …) are never replaced as bare literals. Single short English words (<8 chars, no space) are also skipped: better to under-translate than to break code.
3. **Per-file syntax check** — every file is validated with `node --check` right after writing. On failure that file is restored from backup and the rest continue.
4. **Full backup** — each run writes `~/.lmstudio/translation-backup/patch-<timestamp>/`. `--restore` replays all batches oldest-first and takes each file's earliest version, returning to the true original state.

## Verified

Tested end-to-end on **LM Studio 0.4.30+2 / macOS (Apple Silicon)**:

- All 184 renderer bundles pass `node --check`
- `codesign --force --deep --sign -` succeeds
- App launches normally with a Simplified Chinese UI
- `--restore` reverts to English with valid syntax
- Re-patching after restore works (repeatable)

## Contributing to the official locale

`pr-official/` contains everything needed for a PR to [lmstudio-ai/localization](https://github.com/lmstudio-ai/localization):

- `zh-CN/*.json` — full files with 94 missing keys filled, key order identical to `en/`
- `PR_BODY.md` — PR description
- `HOWTO.md` — step-by-step commands including the CLA comment

That repo only accepts `.json` locale entries, never build-artifact edits. The hardcoded-string patch is this project's own approach and does not belong in an upstream PR.

## Limitations

- **App updates overwrite the patch** — re-run the script after an LM Studio update
- **Chromium native UI is untouched** — file dialogs are `.pak` resources, out of scope
- **Model names, API paths, CLI commands and code snippets stay English** — intentional
- **Model card descriptions come from Hugging Face** — remote content, not UI text
- **Version drift** — a major LM Studio redesign may change bundle structure; dictionaries would need updating

## Contributing

Translations and corrections are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

The easiest way to help: add entries to `dict/ui.json`, then run `python3 patch.py --dry-run` to see whether they hit.

## License

[MIT](./LICENSE)

This repository contains only translation dictionaries and patch scripts. It includes no LM Studio code or binaries.