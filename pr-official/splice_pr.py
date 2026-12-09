#!/usr/bin/env python3
"""Insert missing zh-CN keys into lmstudio-ai/localization by text splicing.

Why not json.dump: the upstream files contain blank lines between key groups and
specific indent conventions. Re-serialising rewrites nearly every line, turning a
94-key addition into a huge unreviewable diff. This script keeps every existing
byte untouched and only splices in the new key lines at the correct position.

Why a lexer: many keys are *literal* dotted strings, e.g. the top-level key
"llm.prediction.reasoning.budgetTokens/title" and the literal "presets" child
"saveChanges.manual.hold.0". Splitting on "." cannot distinguish those from real
nesting, so paths are resolved against the actual `en/` tree instead.

Output: pr-official/zh-CN/*.json  (copy of upstream file + inserted lines)
"""
import collections
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = "/tmp/localization"
EN_DIR = os.path.join(REPO, "en")
ZH_DIR = os.path.join(REPO, "zh-CN")
OUT = os.path.join(HERE, "zh-CN")

sys.path.insert(0, HERE)
from build_pr import T          # reuse the translation table


# ---------------------------------------------------------------- lexer ----

class Node:
    __slots__ = ("kind", "start", "end", "entries")

    def __init__(self, kind, start, end, entries=None):
        self.kind = kind            # "obj" | "arr" | "str" | "lit"
        self.start = start
        self.end = end
        self.entries = entries or []


def scan(text):
    """Parse JSON into a position-annotated tree."""
    n = len(text)

    def skip(i):
        while i < n and text[i] in " \t\r\n":
            i += 1
        return i

    def string(i):
        j = i + 1
        while j < n:
            c = text[j]
            if c == "\\":
                j += 2
                continue
            if c == '"':
                return j + 1
            j += 1
        raise ValueError("unterminated string at %d" % i)

    def value(i):
        i = skip(i)
        c = text[i]
        if c == "{":
            return obj(i)
        if c == "[":
            return arr(i)
        if c == '"':
            return Node("str", i, string(i))
        j = i
        while j < n and text[j] not in ",}] \t\r\n":
            j += 1
        return Node("lit", i, j)

    def obj(i):
        start = i
        i = skip(i + 1)
        entries = []
        if text[i] == "}":
            return Node("obj", start, i + 1, entries)
        while True:
            i = skip(i)
            kstart = i
            kend = string(i)
            key = json.loads(text[kstart:kend])
            i = skip(kend)
            if text[i] != ":":
                raise ValueError("expected ':' at %d" % i)
            i = skip(i + 1)
            vstart = i
            v = value(i)
            entries.append((key, vstart, v.end, v))
            i = skip(v.end)
            if i < n and text[i] == ",":
                i = skip(i + 1)
                if text[i] == "}":
                    return Node("obj", start, i + 1, entries)
                continue
            if i < n and text[i] == "}":
                return Node("obj", start, i + 1, entries)
            raise ValueError("expected ',' or '}' at %d" % i)

    def arr(i):
        start = i
        i = skip(i + 1)
        entries = []
        if text[i] == "]":
            return Node("arr", start, i + 1, entries)
        while True:
            i = skip(i)
            v = value(i)
            entries.append((None, i, v.end, v))
            i = skip(v.end)
            if i < n and text[i] == ",":
                i += 1
                continue
            if i < n and text[i] == "]":
                return Node("arr", start, i + 1, entries)
            raise ValueError("expected ',' or ']' at %d" % i)

    root = value(0)
    if skip(root.end) != n:
        raise ValueError("trailing data at %d" % skip(root.end))
    return root


# ------------------------------------------------------------- helpers ----

def collect_leaves(node, path=(), acc=None):
    acc = [] if acc is None else acc
    if node.kind == "obj":
        for k, vstart, vend, v in node.entries:
            p = path + (k,)
            if v.kind == "obj":
                collect_leaves(v, p, acc)
            elif v.kind == "arr":
                acc.append((p, v))
            else:
                acc.append((p, v))
    return acc


def collect_paths(node, path=(), acc=None):
    """All paths present in a tree, objects included."""
    acc = set() if acc is None else acc
    if node.kind == "obj":
        for k, vstart, vend, v in node.entries:
            p = path + (k,)
            acc.add(p)
            collect_paths(v, p, acc)
    return acc


def line_indent(text, pos):
    ls = text.rfind("\n", 0, pos) + 1
    i = ls
    while i < len(text) and text[i] == " ":
        i += 1
    return text[ls:i]


def compositions(parts):
    """All ways to group dotted parts into a path tuple."""
    n = len(parts)
    for r in range(n):
        for cuts in itertools.combinations(range(1, n), r):
            groups = []
            prev = 0
            for c in cuts:
                groups.append(".".join(parts[prev:c]))
                prev = c
            groups.append(".".join(parts[prev:]))
            yield tuple(groups)


def resolve_paths(transl_strings, missing_paths):
    """Map literal dotted keys from the translation table onto real en paths."""
    resolved = {}
    ambiguous = []
    for s in transl_strings:
        cands = [c for c in compositions(s.split(".")) if c in missing_paths]
        if len(cands) == 1:
            resolved[cands[0]] = s
        elif not cands:
            ambiguous.append((s, "NO MATCH"))
        else:
            # prefer the shallowest split that is a genuine gap key
            cands.sort(key=len)
            resolved[cands[0]] = s
            ambiguous.append((s, "multi: %s" % (cands,)))
    return resolved, ambiguous


# ---------------------------------------------------------- insertion ----

def render(node, indent, tflat, path, first_prefix):
    """Render an en subtree as a list of lines with translated leaves.

    Inner entries get trailing commas; the closing brace does not — the caller
    decides whether the whole block needs one.
    """
    if node.kind != "obj":
        val = tflat.get(path)
        if not isinstance(val, str):
            return None
        return [first_prefix + json.dumps(val, ensure_ascii=False)]

    out = [first_prefix + "{"]
    keys = [(k, v) for k, _, _, v in node.entries]
    for idx, (k, v) in enumerate(keys):
        p = path + (k,)
        comma = "," if idx < len(keys) - 1 else ""
        if v.kind == "obj":
            sub = render(v, indent + "  ", tflat, p,
                         '%s"%s": ' % (indent + "  ", k))
            if sub is None:
                return None
            sub = list(sub)
            sub[-1] += comma
            out.extend(sub)
        else:
            val = tflat.get(p)
            if not isinstance(val, str):
                return None
            out.append('%s"%s": %s%s' % (indent + "  ", k,
                                         json.dumps(val, ensure_ascii=False),
                                         comma))
    out.append(indent + "}")
    return out


def splice_file(fname, text, en_root, zh_root, tflat, tflat_prefixes):
    """Return (new_text, inserted_keys, skipped_keys)."""
    ins = []                       # (start, end, replacement)
    inserted = []
    skipped = []

    def walk(en_node, zh_node, path):
        if en_node.kind != "obj":
            return
        zh_entries = {}
        if zh_node is not None and zh_node.kind == "obj":
            for k, vstart, vend, v in zh_node.entries:
                zh_entries[k] = (vstart, vend, v)

        # first entry's indent tells us the child indent of this object
        if zh_node is not None and zh_node.kind == "obj" and zh_node.entries:
            child_indent = line_indent(text, zh_node.entries[0][1])
        else:
            child_indent = None

        anchor = None              # key of last existing sibling seen
        groups = collections.OrderedDict()   # anchor -> [(k, value)]
        for k, vstart, vend, v in en_node.entries:
            p = path + (k,)
            if k in zh_entries:
                anchor = k
                z = zh_entries[k][2]
                if v.kind == "obj":
                    walk(v, z, p)
            elif v.kind == "obj" and p in tflat_prefixes:
                # zh 完全没有这个子对象 —— 整块渲染后插入
                sub = render(v, child_indent or "  ", tflat, p, "")
                if sub is None:
                    skipped.append(p)
                else:
                    body = list(sub)
                    body[0] = '%s"%s": %s' % (child_indent, k, body[0].lstrip())
                    groups.setdefault(anchor, []).append((k, (body, None)))
            else:
                tval = tflat.get(p)
                if isinstance(tval, str):
                    groups.setdefault(anchor, []).append((k, (None, tval)))
                else:
                    skipped.append(p)

        if not groups:
            return

        for anc, items in groups.items():
            if child_indent is None:
                skipped.extend([(path + (k,)) for k, _ in items])
                continue

            # 只有「插到对象末尾」时最后一行才不该带逗号
            if anc is None:
                at_end = not zh_node.entries
            else:
                zkeys = [k for k, _, _, _ in zh_node.entries]
                at_end = zkeys and zkeys[-1] == anc

            # 每个 key 一个「块」；块内逗号已在 render 阶段按 en 顺序排好
            chunks = []
            for k, payload in items:
                body, val = payload
                if body is None:
                    chunks.append(['%s"%s": %s' %
                                   (child_indent, k,
                                    json.dumps(val, ensure_ascii=False))])
                else:
                    chunks.append(list(body))

            rendered = []
            for ci, ch in enumerate(chunks):
                ch = list(ch)
                if ci < len(chunks) - 1 or not at_end:
                    ch[-1] += ","
                rendered.extend(ch)

            inserted.extend([path + (k,) for k, _ in items])

            # 定位插入点：锚点值的末尾（含其后的逗号，若有）
            if anc is None:
                pos = zh_node.start + 1
                while pos < len(text) and text[pos] in " \t\r\n":
                    pos += 1
                head = "\n"
            else:
                pos = zh_entries[anc][1]
                while pos < len(text) and text[pos] in " \t":
                    pos += 1
                if pos < len(text) and text[pos] == ",":
                    pos += 1
                    head = "\n"
                else:
                    # 锚点是对象的最后一项：先给它补逗号
                    head = ",\n"
            block = head + "\n".join(rendered)
            ins.append((pos, pos, block))

    walk(en_root, zh_root, ())

    new = text
    for start, end, block in sorted(ins, key=lambda x: x[0], reverse=True):
        new = new[:start] + block + new[end:]
    return new, inserted, skipped


def _literal(path):
    return ".".join(path)


# ---------------------------------------------------------------- main ----

def main():
    os.makedirs(OUT, exist_ok=True)
    grand_total = 0
    problems = []

    for fname in sorted(os.listdir(EN_DIR)):
        if not fname.endswith(".json"):
            continue
        zp = os.path.join(ZH_DIR, fname)
        if not os.path.exists(zp):
            continue

        en_text = open(os.path.join(EN_DIR, fname), "rb").read().decode("utf-8")
        raw = open(zp, "rb").read()
        text = raw.decode("utf-8")
        crlf = "\r\n" in text
        if crlf:
            text = text.replace("\r\n", "\n")

        en_root = scan(en_text.replace("\r\n", "\n"))
        zh_root = scan(text)

        en_leaves = dict(collect_leaves(en_root))
        zh_paths = collect_paths(zh_root)
        missing = [p for p in en_leaves if p not in zh_paths]

        table = T.get(fname, {})
        missing_set = set(missing)
        resolved, ambig = resolve_paths(list(table.keys()), missing_set)
        for s, why in ambig:
            problems.append((fname, s, why))

        tflat = {p: table[s] for p, s in resolved.items()}
        prefixes = {p[:i] for p in missing_set for i in range(1, len(p))}
        prefixes -= zh_paths
        new, inserted, skipped = splice_file(fname, text, en_root, zh_root,
                                             tflat, prefixes)

        try:
            json.loads(new)
        except Exception as e:
            problems.append((fname, "-", "INVALID JSON: %s" % e))
            print("%-18s SKIPPED (invalid json)" % fname)
            continue

        if crlf:
            new = new.replace("\n", "\r\n")
        open(os.path.join(OUT, fname), "wb").write(new.encode("utf-8"))

        grand_total += len(inserted)
        print("%-18s missing=%3d inserted=%3d" % (fname, len(missing),
                                                  len(inserted)))
        for p in skipped:
            print("    skip:", " / ".join(p))

    print("\ntotal inserted: %d" % grand_total)
    if problems:
        print("\n--- problems ---")
        for p in problems:
            print("  ", p)


if __name__ == "__main__":
    main()
