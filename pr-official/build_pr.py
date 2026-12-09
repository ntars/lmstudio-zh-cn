#!/usr/bin/env python3
"""Rebuild lmstudio-ai/localization zh-CN with all missing keys filled.

Walks `en/` in its original order, takes each value from the existing `zh-CN/`
file when present, otherwise from the table below. Result: minimal diff (only
gap keys change) with key order identical to `en/`.

Targets upstream main @ c6f5e3a (2026-12): 94 missing + 5 untranslated.
"""
import collections
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = "/tmp/localization"          # clean clone of ntars/localization
EN_DIR = os.path.join(REPO, "en")
ZH_DIR = os.path.join(REPO, "zh-CN")
OUT = os.path.join(HERE, "zh-CN")

T = {
"config.json": {
  # ---- llm.prediction.reasoning ----
  "llm.prediction.reasoning.budgetTokens/title": "推理预算",
  "llm.prediction.reasoning.budgetTokens/subTitle": "思考过程的 token 预算：关闭则不限制，0 表示立即结束，N > 0 表示 token 预算为 N",
  "reasoningBudgetUncheckedHint": "不限制",
  # ---- llm.load 通用 ----
  "llm.load.promptTemplate/title": "对话模板",
  "llm.load.promptTemplate/subTitle": "引擎协议用于对话、工具调用、推理和多模态格式化的模板。修改后需重新加载模型。",
  "llm.load.numParallelSessions/title": "最大并发推理数",
  "llm.load.numParallelSessions/subTitle": "模型在同一时刻可执行的最大推理数量。并发时单次推理速度可能下降，但每次推理启动更快，整体吞吐量可以提高",
  "llm.load.useUnifiedKvCache/title": "统一 KV 缓存",
  "llm.load.useUnifiedKvCache/subTitle": "控制并发推理是否共享同一份 KV 缓存以节省内存。关闭后每次推理都能使用完整上下文长度，但会占用更多内存",
  # ---- llama.cpp ----
  "llm.load.llama.contextCheckpoints/title": "上下文检查点",
  "llm.load.llama.contextCheckpoints/subTitle": "每个槽位保留的上下文检查点最大数量。较低的值可减少 SWA/循环模型的内存占用。设为 0 则禁用检查点。",
  "llm.load.llama.reasoningBudgetMessage/title": "推理预算提示消息",
  "llm.load.llama.reasoningBudgetMessage/subTitle": "推理预算耗尽时，注入到思考结束标记之前的消息（默认：无）",
  "llm.load.numCpuExpertLayersRatio/title": "强制专家层运行在 CPU 上的层数",
  "llm.load.numCpuExpertLayersRatio/subTitle": "强制将专家权重放入 CPU 的层数。可节省显存，且可能比部分 GPU 卸载更快。若模型能完全放入显存则不建议使用。",
  "llm.load.numCpuExpertLayersRatio/info": "指定强制将专家层放入 CPU 的层数。注意力层保留在 GPU 上，可节省显存，同时保持推理速度较为可观。",
  "llm.load.llama.autoFit/title": "根据硬件自动优化",
  "llm.load.llama.autoFit/subTitle": "让 llama.cpp 在加载时根据可用内存自动选择上下文长度与 GPU 分配",
  "llm.load.llama.physicalBatchSize/subTitle": "单次处理的提示词 token 最大数量。较大的值可能提升性能，但会占用更多内存",
  # ---- MLX / Yuzu ----
  "llm.load.mlx.autoFit/title": "自动上下文长度",
  "llm.load.mlx.autoFit/subTitle": "让 MLX 运行时在加载时根据可用内存自动选择合适的上下文长度",
  "llm.load.yuzu.autoFit/title": "自动上下文长度",
  "llm.load.yuzu.autoFit/subTitle": "让运行时在加载时根据可用内存自动选择合适的上下文长度",
  "llm.load.mlx.diskCache/title": "提示词磁盘缓存",
  "llm.load.mlx.diskCache/subTitle": "将提示词状态缓存到磁盘，在多次请求之间复用",
  # ---- presets ----
  "presets.saveChanges": "保存",
  "presets.saveChanges/description": "将更改保存到预设。",
  "presets.saveChanges.manual": "检测到新字段。你可以选择将哪些更改包含到预设中。",
  "presets.saveChanges.manual.hold.0": "按住",
  "presets.saveChanges.manual.hold.1": "以选择要保存到预设的更改。",
  "presets.saveChanges.saveAll.hold.0": "按住",
  "presets.saveChanges.saveAll.hold.1": "以保存全部更改。",
  "presets.saveChanges.saveInPreset.hold.0": "按住",
  "presets.saveChanges.saveInPreset.hold.1": "以仅保存到预设中已包含的字段。",
  "presets.saveChanges/error": "保存更改到预设失败。",
  "presets.saveChanges.manual/description": "选择要包含到预设中的更改。",
  "presets.cannotSaveChangesNoChanges": "没有需要保存的更改。",
},
"chat.json": {
  "actions/clearLastUsedModel": "清除最后使用的模型",
  "actions/clearLastUsedModel/error": "清除最后使用的模型失败。",
  "actions/createFolder/error": "创建文件夹失败",
  "plugins.pluginSelect.signOutMcpPlugin/error": "退出插件登录失败",
  "plugins.pluginSelect.cancelMcpAuthentication/error": "取消插件认证失败",
  "genInfo.speculativeDecodingAcceptedPercentage": "已采纳 {{percentage}}% 的草稿token",
  "genInfo.speculativeDecodingTooltip": "已采纳 {{accepted}}/{{total}} 个草稿token",
  "style/viewMode/markdown": "Markdown",
},
"developer.json": {
  "serverOptions/allowMcp/title": "允许远程 MCP",
  "serverOptions/allowMcp/hint": "允许使用未在 mcp.json 中配置的 MCP。这些 MCP 连接是临时的，仅在请求期间存在。目前仅支持远程 MCP。",
  "serverOptions/allowMcp/mode/off": "关闭",
  "serverOptions/allowMcp/mode/off/hint": "不允许服务器请求使用 MCP",
  "serverOptions/allowMcp/mode/remote": "远程",
  "serverOptions/allowMcp/mode/remote/hint": "允许连接到远程 MCP 服务器",
  "serverOptions/start/error": "启动服务器失败",
  "serverOptions/stop/error": "停止服务器失败",
  "endpoints/openaiCompatRest/segmentedLabel": "OpenAI 兼容",
  "endpoints/openaiCompatRest/postResponses": "用于生成模型响应的高级接口。可将上一条响应的 id 作为下一次请求的输入，从而创建有状态的交互。",
  "endpoints/lmStudioRest/segmentedLabel": "LM Studio",
  "endpoints/lmStudioRestV1/getModels": "列出可用模型",
  "endpoints/lmStudioRestV1/postModelsLoad": "按指定选项加载模型",
  "endpoints/lmStudioRestV1/postModelsDownload": "下载模型",
  "endpoints/lmStudioRestV1/postChat": "与模型对话。支持有状态的多轮对话和 MCP",
  "endpoints/lmStudioRestV1/getModelsDownloadStatus": "查询模型下载状态",
  "endpoints/anthropicCompatRest/segmentedLabel": "Anthropic 兼容",
},
"download.json": {
  "postDownloadActionExecutor.wslVendorLibInstallation/status": "正在 WSL 中安装...",
  "deeplink/confirmation/subtitle": "{{modelName}}",
},
"models.json": {
  "indexingPageLoaderText": "正在索引模型...",
  "loader.guardrails.estimatedMemoryUsage": "预计内存占用",
  "loader.guardrails.total": "总计",
  "loader.guardrails.gpu": "GPU",
  "loader.guardrails.unavailable": "无法估算此模型的内存占用",
  "loader.guardrails.notEnoughResources": "当前设置下资源不足，无法加载该模型",
  "loader.guardrails.notEnoughResources/options": "选项",
  "loader.guardrails.notEnoughResources.moreInfoSection.appearsNotEnoughMemory": "你的系统内存似乎不足以加载此模型。",
  "loader.guardrails.notEnoughResources.moreInfoSection.ifYouBelieveThisIsIncorrect": "你可以在设置中调整模型加载保护，或按住 <altOptionKey /> 强制加载。",
  "loader.guardrails.notEnoughResources.moreInfoSection.warning": "加载过大的模型可能导致系统过载并卡死。",
  "loader.guardrails.notEnoughResources.alwaysAllowLoadAnyway": "（不推荐）始终允许“强制加载”，无需按住 Alt/Option",
  "virtual.altsSelect.title": "切换模型来源",
  "virtual.altsSelect.resetButton": "重置为默认",
  "virtual.altsSelect.description": "此模型有多个可用的源文件。",
  "virtual.altsSelect.trigger": "变体",
},
"settings.json": {
  "appNavigationBarPositionLabel": "导航栏位置",
  "appNavigationBarPositionTop": "顶部",
  "appNavigationBarPositionLeft": "左侧",
  "modelDefaultsLabel": "模型默认设置",
  "autoFitMinContextLength.label": "AutoFit 最小上下文长度",
  "autoFitMinContextLength.description": "要求 AutoFit 至少提供这么多 token 的上下文。无法满足该最小值的模型将加载失败。",
  "modelLoadingGuardrails.alwaysAllowLoadAnyway": "（不推荐）始终允许“强制加载”，无需按住 Alt/Option",
  "defaultContextLength.label": "默认上下文长度",
  "defaultContextLength.maxTitle": "模型最大值",
  "defaultContextLength.customTitle": "自定义值",
  "defaultContextLength.maxSubtitle": "使用各模型支持的最大上下文长度。",
  "defaultContextLength.customSubtitle": "设置加载新模型时的默认上下文长度。若模型支持的最大上下文长度更低，则以该值为准。",
  "defaultContextLength.invalidNaNError": "上下文长度值无效。将使用 {{value}}",
  "defaultContextLength.invalidRangeError": "上下文长度值无效。应在 1 到 2^30 之间。将使用 {{value}}",
  "defaultContextLength.largeContextWarning": "上下文长度越大，模型占用的内存越多。若不确定，请勿修改默认值",
  "jitTTL.subtitle": "即时加载的模型在空闲指定时长后将被自动卸载。",
},
"shared.json": {
  "beta": "测试版",
},
}


def build(en_node, zh_node, transl, path, stats):
    """按 en 顺序输出，缺失键就地插入；同时保留 zh 里 en 已不存在的历史键。

    纯粹的「插入」语义：不删除、不移动任何现有键，让 PR 的 diff 只有新增行。
    zh-CN 里有 13 个 en 已移除的历史键（如 presets.commitChanges*，
    上游已改名为 saveChanges），它们保留在原位，另行在 PR 描述中说明。
    """
    if isinstance(en_node, dict):
        zh = zh_node if isinstance(zh_node, dict) else {}
        out = collections.OrderedDict()

        # stale: 在 zh 中但不在 en 中的键 —— 记录它原本紧跟其后的 en 键
        stale_after = {}
        zh_keys = list(zh.keys())
        en_keys = set(en_node.keys())
        for i, zk in enumerate(zh_keys):
            if zk in en_keys:
                continue
            # 找这个 stale key 之后第一个属于 en 的键
            anchor = None
            for nk in zh_keys[i + 1:]:
                if nk in en_keys:
                    anchor = nk
                    break
            stale_after.setdefault(anchor, []).append(zk)

        # 出现在所有 en 键之前的历史键
        for zk in stale_after.pop(None, []):
            out[zk] = zh[zk]

        for k, v in en_node.items():
            sub = f"{path}.{k}" if path else k
            out[k] = build(v, zh.get(k), transl, sub, stats)
            # 紧跟该 en 键之后的历史键，保持原位
            for zk in stale_after.pop(k, []):
                out[zk] = zh[zk]

        return out
    if isinstance(zh_node, str):
        if zh_node == en_node and path in transl:
            stats["filled"].append(path)
            return transl[path]
        return zh_node
    if path in transl:
        stats["filled"].append(path)
        return transl[path]
    stats["missing"].append(path)
    return en_node


def main():
    os.makedirs(OUT, exist_ok=True)
    total = 0
    for fname in sorted(os.listdir(EN_DIR)):
        if not fname.endswith(".json"):
            continue
        en = json.load(open(os.path.join(EN_DIR, fname), encoding="utf-8"),
                       object_pairs_hook=collections.OrderedDict)
        zp = os.path.join(ZH_DIR, fname)
        zh = json.load(open(zp, encoding="utf-8"),
                       object_pairs_hook=collections.OrderedDict) \
            if os.path.exists(zp) else {}
        stats = {"filled": [], "missing": []}
        merged = build(en, zh, T.get(fname, {}), "", stats)
        with open(os.path.join(OUT, fname), "w", encoding="utf-8") as f:
            json.dump(merged, f, ensure_ascii=False, indent=2)
            f.write("\n")
        total += len(stats["filled"])
        print(f"{fname:18} filled={len(stats['filled']):3} still-en={len(stats['missing'])}")
        for k in stats["missing"]:
            print("     STILL EN:", k)
    print(f"\ntotal filled: {total}")


if __name__ == "__main__":
    main()
