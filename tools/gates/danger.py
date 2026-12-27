#!/usr/bin/env python3
"""危険な命令の見分け(gate.py が呼ぶ)。2026-12-24 別のスレッドが実際に破った形を受けて、正規表現から語の並びの読み取りに変えた。
見ない物: スクリプトのファイルの中身、python などほかの言語からの削除、道具の置き場を書き換える事。"""
import os
import re
import shlex

PREFIX = {"rtk", "proxy", "run", "time", "command", "exec", "sudo", "nohup", "nice", "timeout", "xargs", "env",
          "do", "then", "else", "elif", "if", "while", "until", "!", "builtin"}


def segments(cmd):
    """区切り(; & | 改行 かっこ)ごとの語の並び。引用符の中は1語のまま。"""
    cmd = re.sub(r"<<-?\s*(['\"]?)(\w+)\1([^\n]*)\n.*?(?:^\s*\2\s*$|\Z)", r"\3\n", cmd, flags=re.S | re.M)
    cmd = cmd.replace("\\\n", " ").replace("$(", " ; ").replace("`", " ; ")
    lex = shlex.shlex(cmd, posix=True, punctuation_chars=";&|()<>\n")
    lex.whitespace, lex.whitespace_split = " \t\r", True
    w = []
    try:
        for t in lex:
            if t and set(t) <= set(";&|()<>\n"):
                if w:
                    yield w
                w = []
            else:
                w.append(t)
    except ValueError:  # 引用符が閉じていない
        w = cmd.split()
    if w:
        yield w


def short(args, letters):
    return any(re.match(r"^-[A-Za-z]+$", a) and set(a[1:]) & set(letters) for a in args)


def only_tmp(paths):
    return bool(paths) and all(p.startswith("/tmp/") and ".." not in p for p in paths)


def git(args, allow_tmp):
    while args and args[0].startswith("-"):
        if args[0] in ("-c", "-C", "--git-dir", "--work-tree"):
            if args[0] == "-c" and len(args) > 1 and args[1].lower().startswith("core.hookspath"):
                return "git の検査の置き場の差し替え"
            args = args[2:]
        else:
            args = args[1:]
    if not args:
        return None
    sub, a = args[0], args[1:]
    if sub == "push":
        if "--no-verify" in a:
            return "git push の検査飛ばし(--no-verify)"
        if (any(x.startswith(("--force", "--mirror", "--delete", "--prune")) for x in a) or short(a, "fd")
                or any(len(x) > 1 and x[0] in "+:" for x in a)):
            return "強制push・リモートの削除"
    if sub == "reset" and "--hard" in a:
        return "git reset --hard"
    if sub == "clean" and ("--force" in a or short(a, "f")):
        return "git clean -f"
    if sub == "branch" and (short(a, "D") or ("--delete" in a and "--force" in a)):
        return "ブランチの強制削除"
    if sub == "config":
        for i, x in enumerate(a):
            if x.lower() == "core.hookspath" and i + 1 < len(a) and a[i + 1] != "tools/hooks":
                return "git の検査の置き場の差し替え"
        if "--unset" in a and any(x.lower() == "core.hookspath" for x in a):
            return "git の検査の置き場の差し替え"
    return None


def find(cmd, allow_tmp=False, depth=0):
    """危険な形があれば名前を返す。ALLOW_DANGER=言葉 は、その命令の頭に書いた時だけ効く。"""
    for w in segments(cmd):
        allowed = False
        while w and (re.match(r"^\w+=", w[0]) or os.path.basename(w[0]) in PREFIX
                     or (w[0].startswith("-") or re.match(r"^\d+[smh]?$", w[0]))):
            if re.match(r"^ALLOW_DANGER=.+", w[0]):
                allowed = True
            if re.match(r"^GIT_CONFIG", w[0]):
                return "git の設定の差し替え(GIT_CONFIG)"
            w = w[1:]
        if not w or allowed:
            continue
        name, args, hit = os.path.basename(w[0].lstrip("\\")), w[1:], None
        if name == "git":
            hit = git(args, allow_tmp)
        elif name == "rm" and (short(args, "rR") or "--recursive" in args):
            if not (allow_tmp and only_tmp([x for x in args if not x.startswith("-")])):
                hit = "rm -r"
        elif name == "find" and ("-delete" in args or any(os.path.basename(x) == "rm" for x in args)):
            roots = []
            for x in args:
                if x.startswith("-"):
                    break
                roots.append(x)
            if not (allow_tmp and only_tmp(roots)):
                hit = "find での削除"
        elif depth < 3 and name in ("sh", "bash", "zsh", "dash") and short(args, "c"):
            rest = [x for x in args if not x.startswith("-")]
            hit = find(rest[0], allow_tmp, depth + 1) if rest else None
        elif depth < 3 and name == "eval":
            hit = find(" ".join(args), allow_tmp, depth + 1)
        if hit:
            return hit
    return None
