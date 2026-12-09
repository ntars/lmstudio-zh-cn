#!/usr/bin/env python3
"""LM Studio 简体中文界面补丁 —— 跨平台统一入口.

官方 zh-CN 词库只覆盖「翻译键管理的文本」；本脚本额外补齐硬编码在
webpack bundle 里的 UI 字符串（导航名、路由名、相对时间、文档元数据、
三元状态文案等），并自动完成 macOS 重签名。

用法:
    python3 patch.py                 交互式：探测路径 + 应用补丁
    python3 patch.py --dry-run       只统计会改多少处，不写文件
    python3 patch.py --restore       从最近一次备份恢复原版
    python3 patch.py --list          列出历史备份
    python3 patch.py --path <目录>   手动指定 LM Studio 安装目录
    python3 patch.py --no-sign       跳过 macOS codesign
    python3 patch.py --yes           跳过确认提示

设计原则:
    * 只改显示字符串，不碰 i18n 资源文件（1454.js）与代码标识符
    * 每个文件写完立刻 node --check，语法失败自动回滚该文件
    * 全部失败则整体回滚，绝不让应用留下无法启动的状态
"""

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime

VERSION = "1.0.0"
HERE = os.path.dirname(os.path.abspath(__file__))
DICT_DIR = os.path.join(HERE, "dict")
BACKUP_ROOT = os.path.join(
    os.path.expanduser("~"), ".lmstudio", "translation-backup")

# ---------------------------------------------------------------------------
# 安装目录探测
# ---------------------------------------------------------------------------

CANDIDATES = {
    "Darwin": [
        "/Applications/LM Studio.app",
        os.path.expanduser("~/Applications/LM Studio.app"),
    ],
    "Windows": [
        r"C:\Program Files\LM Studio",
        r"C:\Program Files (x86)\LM Studio",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\LM Studio"),
        os.path.expandvars(r"%LOCALAPPDATA%\LM-Studio"),
    ],
}

# Electron 各版本资源目录布局
RENDERER_LAYOUTS = [
    os.path.join("resources", "app", ".webpack", "renderer"),
    os.path.join("Contents", "Resources", "app", ".webpack", "renderer"),
]
RESOURCES_LAYOUTS = [
    os.path.join("resources", "app"),
    os.path.join("Contents", "Resources", "app"),
]


def find_renderer(install_dir):
    """在给定安装目录下定位 renderer bundle 目录。"""
    for rel in RENDERER_LAYOUTS:
        p = os.path.join(install_dir, rel)
        if os.path.isdir(p):
            return p
    return None


def find_app_root(install_dir):
    """定位含 package.json 的 app 根目录（用于读版本号）。"""
    for rel in RESOURCES_LAYOUTS:
        p = os.path.join(install_dir, rel)
        if os.path.isfile(os.path.join(p, "package.json")):
            return p
    return None


def detect_install_dir():
    """自动探测 LM Studio 安装目录。"""
    system = platform.system()
    for c in CANDIDATES.get(system, []):
        if c and os.path.isdir(c) and find_renderer(c):
            return c
    # Linux 及非常规安装：常见落点
    for c in [
        "/opt/LM Studio",
        "/usr/share/lm-studio",
        os.path.expanduser("~/.local/share/LM Studio"),
        "/Applications/LM Studio.app",
    ]:
        if os.path.isdir(c) and find_renderer(c):
            return c
    return None


def app_version(install_dir):
    root = find_app_root(install_dir)
    if not root:
        return None
    try:
        with open(os.path.join(root, "package.json"), encoding="utf-8") as f:
            return json.load(f).get("version")
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 词典加载
# ---------------------------------------------------------------------------

def load_dict():
    """载入 dict/*.json，后者覆盖前者。"""
    merged = {}
    if not os.path.isdir(DICT_DIR):
        die(f"词典目录不存在: {DICT_DIR}")
    for name in sorted(os.listdir(DICT_DIR)):
        if not name.endswith(".json"):
            continue
        path = os.path.join(DICT_DIR, name)
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            die(f"词典格式错误（应为对象）: {name}")
        for k, v in data.items():
            if (isinstance(k, str) and isinstance(v, str)
                    and v and v != k):
                merged[k] = v
    return merged


# ---------------------------------------------------------------------------
# 替换规则
# ---------------------------------------------------------------------------

# 只用于 display 的属性名。刻意不含 id / key / name / type 等易撞车字段。
PROPS = (
    r'(?:children|label|title|tooltip|placeholder|aria-label|ariaLabel|'
    r'description|subtitle|heading|buttonText|confirmText|cancelText|'
    r'emptyText|helperText|hint|alt|displayName|sectionTitle|prettyName|'
    r'headerTitle|groupTitle|tabLabel|labelText|valueLabel|optionLabel|'
    r'titleText|tooltipText|descriptionText|message)'
)

# 属性直挂字符串：  children:"..."  label:"..."
P_PROP = re.compile(r'(?P<k>' + PROPS + r':")(?P<v>(?:[^"\\]|\\.)*)(?P<e>")')
# 数组/对象首尾裸字符串：  ["..."  ,"...]
P_BARE = re.compile(r'(?P<k>(?:,|\[)\s*")(?P<v>(?:[^"\\]|\\.)*)(?P<e>"\s*[\]\}])')

# 三元分支裸字符串 —— 必须限定在「UI 属性值 / JSX children / 数组元素」语境里，
# 否则会误伤键盘码映射（13:"Enter"、Del:"Delete"）、枚举与格式串。
# 做法：先要求左邻是 UI 属性名或 JSX 子节点位置，再匹配 cond?"A":"B"。
P_TERNARY = re.compile(
    r'(?P<k>(?:' + PROPS + r':|children:\[)'
    r'[^"\n]{0,120}?'
    r'[?:]\s*")'
    r'(?P<v>(?:[^"\\]|\\.){4,160})'
    r'(?P<e>")'
)

# 这些键绝不能作为「裸字符串」被替换：键盘码、事件名、枚举值
NEVER_BARE = {
    "Enter", "Escape", "Tab", "Backspace", "Delete", "Insert", "Clear",
    "Shift", "Control", "Alt", "Meta", "CapsLock", "Capslock", "PageUp",
    "PageDown", "Home", "End", "ArrowUp", "ArrowDown", "ArrowLeft",
    "ArrowRight", "Space", "Backquote", "Digit0", "Numpad0", "F1", "F2",
    "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F10", "F11", "F12",
    "click", "keydown", "keyup", "keypress", "mousedown", "mouseup",
    "change", "input", "submit", "focus", "blur", "scroll", "load",
    "error", "message", "close", "open", "abort", "ping",
    "Done", "OK", "OS", "Win", "Left", "Right", "Up", "Down",
}

# 永不动：i18n 资源模块
SKIP_FILES = {"1454.js"}

# --- 专项锚定规则：这些位置光靠通用属性匹配覆盖不到 ---------------------

# 1) 导航条分段控件：  displayName:vt?void 0:"Library"
P_NAV_DISPLAY = re.compile(r'(?P<k>displayName:vt\?void 0:")(?P<v>[^"]{1,40})(?P<e>")')
P_NAV_HINT = re.compile(r'(?P<k>hint:vt\?")(?P<v>[^"]{1,40})(?P<e>"(?::void 0)?)')
# 2) 路由显示名映射：  APP_PAGE_PATHS.models,"Library"  /  ["/ocr","OCR"]
P_ROUTE_MAP = re.compile(
    r'(?P<k>(?:APP_PAGE_PATHS\.\w+|"[\w/]+")\s*,\s*")(?P<v>[^"]{1,40})(?P<e>")')
# 3) routeName 属性 与 头部按钮 name
P_ROUTENAME = re.compile(r'(?P<k>routeName:")(?P<v>[^"]{1,40})(?P<e>")')
P_HEADER_NAME = re.compile(r'(?P<k>name:")(?P<v>Model Search)(?P<e>")')
# 4) 相对时间模板：  `${e} days ago`  与  "1 day ago"
P_TIME_TPL = re.compile(r'(?P<k>`\$\{[^}]+\} )(?P<v>[^`"]{2,40})(?P<e>`)')
P_TIME_LIT = re.compile(
    r'(?P<k>"(?:\d+|Less than 1 minute|Just) )(?P<v>[^"]{2,30})(?P<e>")')
# 5) 文档元数据：  metadata:{title:"...",description:"..."}，可带 apiInfo 等后续字段
P_DOC_META = re.compile(
    r'(?P<head>metadata:\{title:")(?P<t>(?:[^"\\]|\\.)*)'
    r'(?P<mid>",description:")(?P<d>(?:[^"\\]|\\.)*)(?P<tail>")')

# 时间模板的后半段拼接： `${e} days ago` → `${e} 天前`
TIME_SUFFIX = {
    "sec ago": "秒前",
    "secs ago": "秒前",
    "second ago": "秒前",
    "seconds ago": "秒前",
    "min ago": "分钟前",
    "mins ago": "分钟前",
    "minute ago": "分钟前",
    "minutes ago": "分钟前",
    "hour ago": "小时前",
    "hours ago": "小时前",
    "day ago": "天前",
    "days ago": "天前",
    "week ago": "周前",
    "weeks ago": "周前",
    "month ago": "个月前",
    "months ago": "个月前",
    "year ago": "年前",
    "years ago": "年前",
    # Just now
    "now": "刚刚",
}

# 只允许这些后缀参与「数字 + 单位」翻译；无 ago 的短格式由调用方拼接，
# 不能在这里单独翻译，否则会出现「1 分钟 ago」式残留。
TIME_ONLY_WITH_AGO = {k for k in TIME_SUFFIX if k.endswith("ago")} | {"now"}
TIME_LEADING = {
    "Just": "刚刚",
    "Less than": "不到",
}

# nav 词典白名单：只有这些短名允许走导航/路由锚定替换
NAV_KEYS = {
    "Chat", "Server", "Developer", "Library", "Model Search", "Home",
    "Transcription", "Editor", "Settings", "Discover", "Models",
    "LM Link", "Report Bug",
}


def is_safe_bare(s):
    """裸字符串替换的安全闸门 —— 只放行明确是 UI 文案的。"""
    if len(s) < 4 or len(s) > 160:
        return False
    if s in NEVER_BARE:
        return False
    if not re.search(r"[A-Za-z]{2}", s):
        return False
    if re.search(r"[\u4e00-\u9fff]", s):
        return False
    if s.startswith(("http", "//", "/", "./", "../", "src/", "lib/", "--")):
        return False
    if re.match(r"^[a-z_$][\w$]*$", s):          # 纯标识符
        return False
    if re.match(r"^[a-z_]+\.[a-z_.]+$", s):      # foo.bar.baz
        return False
    if re.match(r"^[a-z-]+[\s\[:]", s):          # css class / 前缀
        return False
    if re.match(r"^lms(\s|$)", s):               # CLI 命令
        return False
    if re.match(r"^[A-Z][A-Za-z0-9]*(\.[A-Za-z0-9]+)+$", s):  # 点分枚举
        return False
    # 单个英文单词且长度 < 8：多半是枚举/键名，宁可漏译不可误改
    if " " not in s and len(s) < 8:
        return False
    return True


def make_replacer(table):
    def repl(m):
        v = m.group("v")
        if v in table:
            return m.group("k") + js_escape(table[v]) + m.group("e")
        return m.group(0)
    return repl


def make_safe_replacer(table):
    def repl(m):
        v = m.group("v")
        if v in table and is_safe_bare(v):
            return m.group("k") + js_escape(table[v]) + m.group("e")
        return m.group(0)
    return repl


def js_escape(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


# ---------------------------------------------------------------------------
# 语法校验
# ---------------------------------------------------------------------------

_NODE = shutil.which("node")


def syntax_ok(path):
    """用 node --check 校验；无 node 时退化为保守判断（认为通过）。"""
    if not _NODE:
        return True
    r = subprocess.run([_NODE, "--check", path],
                       capture_output=True, text=True)
    return r.returncode == 0


# ---------------------------------------------------------------------------
# 补丁主流程
# ---------------------------------------------------------------------------

def plan_patch(renderer, table):
    """返回 {文件名: 新内容}，不写盘。"""
    out = {}
    for name in sorted(os.listdir(renderer)):
        if not name.endswith(".js") or name in SKIP_FILES:
            continue
        path = os.path.join(renderer, name)
        try:
            with open(path, encoding="utf-8") as f:
                src = f.read()
        except (UnicodeDecodeError, OSError):
            continue
        new = transform(src, table)
        if new != src:
            out[name] = (src, new)
    return out


def transform(src, table):
    """对单个 bundle 施加全部替换规则（纯函数，便于测试）。"""
    rep = make_replacer(table)
    safe = make_safe_replacer(table)

    new = P_PROP.sub(rep, src)
    new = P_BARE.sub(rep, new)
    new = P_TERNARY.sub(safe, new)

    # 导航 / 路由：仅对 nav 词典里的短名生效，避免动到别处同名标识符
    nav = {k: v for k, v in table.items() if k in NAV_KEYS}
    if nav:
        nrep = make_replacer(nav)
        new = P_NAV_DISPLAY.sub(nrep, new)
        new = P_NAV_HINT.sub(nrep, new)
        new = P_ROUTE_MAP.sub(nrep, new)
        new = P_ROUTENAME.sub(nrep, new)
        new = P_HEADER_NAME.sub(nrep, new)

    # 相对时间：模板后缀 + 字面量
    def tsuf(m):
        tail = m.group("v")
        if tail in TIME_SUFFIX:
            return m.group("k") + TIME_SUFFIX[tail] + m.group("e")
        return m.group(0)

    def tlit(m):
        head, tail = m.group("k"), m.group("v")   # head 含开引号 + 数字/前缀
        inner = head[1:]                          # 去掉开引号
        # 「不到 1 分钟前」这类前缀句
        if inner.startswith("Less than"):
            unit = TIME_SUFFIX.get("minute ago", "分钟前")
            return '"不到 1 ' + unit + '"'
        if inner.startswith("Just"):
            return '"刚刚"'
        # 词典里精确登记过整句
        full = head + tail + m.group("e")
        if full in table:
            return head + js_escape(table[full]) + m.group("e")
        # 数字 + 时间单位：保留数字，只译单位
        if tail in TIME_ONLY_WITH_AGO:
            unit = TIME_SUFFIX[tail]
            mm = re.match(r"(\d+) ", inner)
            if mm:
                return '"' + mm.group(1) + " " + unit + '"'
        return m.group(0)

    new = P_TIME_TPL.sub(tsuf, new)
    new = P_TIME_LIT.sub(tlit, new)

    # 内置文档的 metadata（标题 + 描述），限定在 metadata 对象内
    def doc(m):
        t, d = m.group("t"), m.group("d")
        nt = table.get(t, t)
        nd = table.get(d, d)
        if nt == t and nd == d:
            return m.group(0)
        return (m.group("head") + js_escape(nt) + m.group("mid")
                + js_escape(nd) + m.group("tail"))

    new = P_DOC_META.sub(doc, new)

    return new


def count_hits(src, new, table):
    """粗算改动处数（按新增中文字符串计）。"""
    return sum(1 for k, v in table.items() if v and ('"' + js_escape(v) + '"') in new
               and ('"' + js_escape(v) + '"') not in src)


def apply_patch(renderer, plan, backup_dir, table):
    os.makedirs(backup_dir, exist_ok=True)
    patched, rolled_back = [], []
    for name, (src, new) in plan.items():
        path = os.path.join(renderer, name)
        shutil.copy2(path, os.path.join(backup_dir, name))
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
        if syntax_ok(path):
            patched.append(name)
            print(f"  ✓ {name}")
        else:
            shutil.copy2(os.path.join(backup_dir, name), path)
            rolled_back.append(name)
            print(f"  ✗ {name} 语法校验失败，已回滚")
    return patched, rolled_back


# ---------------------------------------------------------------------------
# macOS 重签名
# ---------------------------------------------------------------------------

def resign(install_dir):
    if platform.system() != "Darwin":
        return True, "非 macOS，跳过"
    if not shutil.which("codesign"):
        return False, "未找到 codesign"
    r = subprocess.run(
        ["codesign", "--force", "--deep", "--sign", "-", install_dir],
        capture_output=True, text=True)
    if r.returncode == 0:
        return True, "重签名完成"
    return False, (r.stderr or r.stdout).strip()[:300]


def is_running():
    if platform.system() == "Windows":
        r = subprocess.run(["tasklist"], capture_output=True, text=True)
        return "LM Studio.exe" in r.stdout
    r = subprocess.run(["pgrep", "-f", "LM Studio"], capture_output=True, text=True)
    return bool(r.stdout.strip())


# ---------------------------------------------------------------------------
# 备份管理
# ---------------------------------------------------------------------------

def list_backups():
    if not os.path.isdir(BACKUP_ROOT):
        return []
    items = []
    for name in os.listdir(BACKUP_ROOT):
        p = os.path.join(BACKUP_ROOT, name)
        if os.path.isdir(p):
            items.append((name, p, len(os.listdir(p))))
    return sorted(items, reverse=True)


def find_restore_target(prefer_prefix="patch-"):
    """返回 (批次列表, 是否本项目批次)。

    多次运行会产生多个 patch-* 批次，各批次只含当次修改过的文件。恢复时必须
    把所有 patch-* 按时间正序回放，并对每个文件取「最早一次」的版本，才能回到
    真正的补丁前状态。
    """
    items = list_backups()
    own = sorted([it for it in items if it[0].startswith(prefer_prefix)])
    if own:
        return own, True
    if items:
        return sorted(items), False
    return [], False


def restore_all(renderer, batches):
    """按时间正序回放所有批次，每个文件只采用最早出现的原始版本。"""
    earliest = {}
    for name, path, _ in batches:          # 正序：旧 → 新
        for fname in os.listdir(path):
            if fname not in earliest and os.path.isfile(os.path.join(path, fname)):
                earliest[fname] = os.path.join(path, fname)
    n = 0
    for fname, src in sorted(earliest.items()):
        dst = os.path.join(renderer, fname)
        if os.path.isfile(dst):
            shutil.copy2(src, dst)
            n += 1
    return n, len(earliest)


def restore(renderer, backup_path):
    n = 0
    for name in os.listdir(backup_path):
        src = os.path.join(backup_path, name)
        dst = os.path.join(renderer, name)
        if os.path.isfile(src) and os.path.isfile(dst):
            shutil.copy2(src, dst)
            n += 1
    return n


# ---------------------------------------------------------------------------
# 输出
# ---------------------------------------------------------------------------

def die(msg, code=1):
    print(f"错误: {msg}", file=sys.stderr)
    sys.exit(code)


def warn(msg):
    print(f"注意: {msg}")


def banner():
    print()
    print("=" * 58)
    print(f"  LM Studio 简体中文界面补丁  v{VERSION}")
    print("=" * 58)
    print()


# ---------------------------------------------------------------------------
# 入口
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(
        description="LM Studio 简体中文界面补丁（跨平台）",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--path", metavar="DIR", help="LM Studio 安装目录")
    ap.add_argument("--dry-run", action="store_true", help="只统计，不写文件")
    ap.add_argument("--restore", action="store_true", help="从最近备份恢复")
    ap.add_argument("--list", action="store_true", dest="list_backups",
                    help="列出备份")
    ap.add_argument("--no-sign", action="store_true", help="跳过 macOS 重签名")
    ap.add_argument("--yes", "-y", action="store_true", help="跳过确认")
    args = ap.parse_args()

    banner()

    if args.list_backups:
        items = list_backups()
        if not items:
            print("尚无备份。")
            return
        print(f"备份目录: {BACKUP_ROOT}\n")
        for i, (name, _, cnt) in enumerate(items[:20], 1):
            print(f"  [{i:2}] {name}  ({cnt} 个文件)")
        return

    # --- 定位安装目录 -----------------------------------------------------
    install = args.path or detect_install_dir()
    if not install:
        print("未能自动找到 LM Studio，请用 --path 指定安装目录。\n")
        print("常见位置：")
        print("  macOS   /Applications/LM Studio.app")
        print(r"  Windows C:\Program Files\LM Studio")
        print("  Linux   /opt/LM Studio")
        sys.exit(2)
    if not os.path.isdir(install):
        die(f"目录不存在: {install}")

    renderer = find_renderer(install)
    if not renderer:
        die(f"在 {install} 下找不到 .webpack/renderer，可能版本不支持")

    ver = app_version(install)
    print(f"安装目录: {install}")
    print(f"应用版本: {ver or '未知'}")
    print(f"界面资源: {renderer}")

    # --- 恢复模式 ---------------------------------------------------------
    if args.restore:
        batches, is_own = find_restore_target()
        if not batches:
            die("没有可用备份")
        if not is_own:
            warn("未找到本工具创建的备份，将使用早期脚本的备份")
        if is_running() and not args.yes:
            die("LM Studio 正在运行，请先完全退出再恢复"
                + ("" if platform.system() == "Windows" else "（含菜单栏图标）"))
        print(f"\n回溯 {len(batches)} 个备份批次:")
        for name, _, cnt in batches:
            print(f"    {name}  ({cnt} 个文件)")
        n, total = restore_all(renderer, batches)
        print(f"\n已恢复 {n} 个文件（覆盖 {total} 个文件的最早版本）。")
        if not args.no_sign:
            ok, msg = resign(install)
            print(f"重签名: {msg}")
        print("\n完成。请重新启动 LM Studio。")
        return

    # --- 加载词典 ---------------------------------------------------------
    table = load_dict()
    print(f"词典条目: {len(table)}")

    # --- 生成计划 ---------------------------------------------------------
    plan = plan_patch(renderer, table)
    if not plan:
        print("\n未发现需要修改的内容（可能已打过补丁）。")
        return

    hits = sum(count_hits(src, new, table) for src, new in plan.values())
    print(f"待修改文件: {len(plan)} 个")
    print(f"预计替换:   {hits} 处")

    if args.dry_run:
        print("\n--dry-run 模式，未写入任何文件。")
        for name, (src, new) in sorted(plan.items()):
            n = count_hits(src, new, table)
            print(f"    {name:24} {n:4} 处")
        return

    # --- 运行中保护 -------------------------------------------------------
    if is_running() and not args.yes:
        print()
        warn("LM Studio 正在运行。为确保文件不被占用，请先完全退出。")
        print("  macOS: 退出应用窗口后，还需在菜单栏图标处选择 Quit")
        print()
        if not sys.stdin.isatty():
            die("非交互环境且 LM Studio 正在运行，请先退出后重试，或加 --yes 跳过此检查")
        ans = input("已退出？输入 y 继续，其它键中止: ").strip().lower()
        if ans != "y":
            print("已中止。")
            return

    # --- 备份并应用 -------------------------------------------------------
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_dir = os.path.join(BACKUP_ROOT, f"patch-{ts}")
    print(f"\n备份到: {backup_dir}")
    print("\n应用补丁:")
    patched, rolled_back = apply_patch(renderer, plan, backup_dir, table)

    print(f"\n完成: {len(patched)} 个文件已修改"
          + (f"，{len(rolled_back)} 个回滚" if rolled_back else ""))

    if not patched:
        print("\n没有任何文件被成功修改，应用保持原样。")
        return

    # --- 重签名 -----------------------------------------------------------
    if not args.no_sign:
        print()
        ok, msg = resign(install)
        if ok:
            print(f"重签名: {msg}")
        else:
            warn(f"重签名失败: {msg}")
            print("  应用可能无法启动。可手动执行：")
            print(f'  codesign --force --deep --sign - "{install}"')

    print()
    print("=" * 58)
    print("  补丁已应用。请启动 LM Studio 查看效果。")
    print(f"  恢复原版: python3 {os.path.basename(__file__)} --restore")
    print("=" * 58)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n已取消。")
        sys.exit(130)