#!/usr/bin/env python3
"""Rebuild official lmstudio-ai/localization zh-CN files with the missing keys filled.

Strategy: walk the `en/` tree in its original order and emit the same key order,
taking each value from the existing `zh-CN/` file when present, otherwise from
the translation table below. This produces a minimal, reviewable diff (only the
61 gap keys change) and keeps identical key ordering to `en/`.
"""
import json, os, collections

HERE = os.path.dirname(os.path.abspath(__file__))
EN_DIR = "/tmp/lms_loc/en"
ZH_DIR = "/tmp/lms_loc/zh-CN"
OUT = os.path.join(HERE, "zh-CN")

# --- translations: 57 missing + 3 real untranslated --------------------------
T = {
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
    """Emit a dict following en's order; prefer existing zh value, else transl."""
    if isinstance(en_node, dict):
        out = collections.OrderedDict()
        for k, v in en_node.items():
            sub_path = f"{path}.{k}" if path else k
            zh_child = zh_node.get(k) if isinstance(zh_node, dict) else None
            out[k] = build(v, zh_child, transl, sub_path, stats)
        return out
    # leaf
    if isinstance(zh_node, str):
        if zh_node == en_node and path in transl:      # untranslated → replace
            stats["filled"] += 1
            return transl[path]
        return zh_node
    if path in transl:                                  # missing → insert
        stats["filled"] += 1
        return transl[path]
    stats["missing"].append(path)
    return en_node


def main():
    os.makedirs(OUT, exist_ok=True)
    grand = 0
    for fname in sorted(os.listdir(EN_DIR)):
        en = json.load(open(os.path.join(EN_DIR, fname), encoding="utf-8"),
                       object_pairs_hook=collections.OrderedDict)
        zp = os.path.join(ZH_DIR, fname)
        zh = json.load(open(zp, encoding="utf-8"),
                       object_pairs_hook=collections.OrderedDict) if os.path.exists(zp) else {}
        stats = {"filled": 0, "missing": []}
        merged = build(en, zh, T.get(fname, {}), "", stats)
        with open(os.path.join(OUT, fname), "w", encoding="utf-8") as f:
            json.dump(merged, f, ensure_ascii=False, indent=2)
            f.write("\n")
        grand += stats["filled"]
        print(f"{fname:16} filled={stats['filled']:3} still-en={len(stats['missing'])}")
        for k in stats["missing"]:
            print("     still English:", k)
    print(f"\ntotal filled: {grand}")


if __name__ == "__main__":
    main()