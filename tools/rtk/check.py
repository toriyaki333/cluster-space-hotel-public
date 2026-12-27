#!/usr/bin/env python3
"""hook.sh から呼ぶ。rtk を通っていない命令を止め(exit 2)、通す命令は出力を cap.py に通す形に包んで返す。"""
import json
import os
import re
import shlex
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# 短くなる形がある命令 → 案内する形。素のままも、素通し(rtk proxy・rtk run)を付けても止める
SHORT = {"cat": "read", "head": "read --head-lines N", "tail": "read --tail-lines N", "less": "read", "more": "read",
         "sed": "read --head-lines N(書き換えは rtk proxy sed -i)", "egrep": "grep -E", "fgrep": "grep -F", "printenv": "env"}
SHORT.update({x: x for x in ("ls", "grep", "rg", "find", "tree", "diff", "git", "gh", "curl", "wget", "wc", "jq", "env",
                             "npm", "npx", "pnpm", "tsc", "docker", "kubectl", "dotnet", "cargo", "make", "du", "df",
                             "stat", "ps", "pytest", "mypy", "ruff", "pip")})
# 短くなる形が無い命令。rtk proxy を付ける(出力は cap.py が切る)
NO_SHORT = {"node", "nodejs", "python", "python3", "awk", "sort", "uniq", "yarn", "vite"}
# 後ろに本当の命令が来る語
PREFIX = {"time", "command", "exec", "sudo", "nohup", "builtin", "nice", "timeout", "xargs", "do", "then", "else",
          "elif", "if", "while", "until", "!"}
SEP = re.compile(r"&&|\|\||[;|\n&(){}`]")


def strip_prefix(w):
    """変数の代入・timeout などを外して、本当の命令から始まる語の並びにする。"""
    while w:
        if re.match(r"^\w+=", w[0]):
            w = w[1:]
        elif os.path.basename(w[0]) in PREFIX or (os.path.basename(w[0]) == "env" and len(w) > 1):
            w = w[1:]
            while w and re.match(r"^(-\S*|\d+[smh]?)$", w[0]):
                w = w[1:]
        else:
            return [os.path.basename(w[0].lstrip("\\"))] + w[1:]
    return w


def words(cmd):
    """命令の頭に来る語の並びを、区切りごとに返す。"""
    cmd = re.sub(r"<<-?\s*(['\"]?)(\w+)\1([^\n]*)\n.*?(?:^\s*\2\s*$|\Z)", r"\3\n", cmd, flags=re.S | re.M)
    # sh -c '…' / eval '…' / rtk run --shell sh '…' の中身も命令として読む
    cmd = re.sub(r"(?:\b(?:ba|z|da)?sh\s+-\w*c|\beval|--shell[ =]\S+|\brtk\s+run)\s+(['\"])(.*?)\1",
                 lambda m: ";" + m.group(2) + ";", cmd, flags=re.S)
    cmd = re.sub(r"'[^']*'", " Q ", cmd)
    # "…" は中の $( ) だけ残す
    cmd = re.sub(r'"((?:\\.|[^"\\])*)"', lambda m: " Q " + " ".join(re.findall(r"\$\([^)]*\)|`[^`]*`", m.group(1))), cmd, flags=re.S)
    cmd = re.sub(r"\d*>&\d*|&>", " ", cmd)
    for seg in SEP.split(cmd):
        w = strip_prefix(seg.split())
        if w:
            yield w


def short_form(w):
    """短くなる形があれば、案内する rtk の形を返す。表に無い命令は rtk 自身に聞く(rtk rewrite)。"""
    if w[0] == "sed" and any(re.match(r"^(-[a-zA-Z]*i|--in-place)", x) for x in w[1:]):
        return None  # ファイルの書き換え。出力は出ない
    if w[0] in SHORT:
        return "rtk " + SHORT[w[0]]
    r = subprocess.run(["rtk", "rewrite", " ".join(w)], capture_output=True, text=True).stdout.strip()
    return r if r.startswith("rtk ") and not r.startswith(("rtk proxy", "rtk run")) else None


def problem(cmd):
    for w in words(cmd):
        if w[0] != "rtk":
            if w[0] in SHORT:
                return "RTK を通っていない命令(%s)があるので止めた。%s の形で回す(パイプの各段にも)" % (w[0], short_form(w) or "rtk proxy " + w[0])
            if w[0] in NO_SHORT:
                return "RTK を通っていない命令(%s)があるので止めた。%s の形で回す" % (w[0], short_form(w) or "rtk proxy " + w[0])
            continue
        rest = w[1:]
        while rest and rest[0].startswith("-"):
            rest = rest[1:]
        if rest[:1] in (["proxy"], ["run"]):
            inner = rest[1:]
            while inner and inner[0].startswith("-"):
                inner = inner[1:]
            inner = strip_prefix(inner)
            form = short_form(inner) if inner and inner[0] != "rtk" else None
            if form:
                return "rtk %s %s は素通しで短くならないので止めた。%s の形で回す" % (rest[0], inner[0], form)
        if rest[:2] == ["gh", "api"] and not any(re.match(r"^(--jq|-q|--template|-t|--silent)(=|$)", x) for x in w):
            return "rtk gh api は全文が返るので止めた。--jq '.[].name' のように欲しい項目だけに絞る"
    return None


def shell_main():
    """bash-env.sh から呼ぶ。命令の道具が bash -c に渡した全文から、最後の eval の中身(Claude が書いた命令)を取り出して検査する。
    0=通す・2=止める・3=形が変わって読めない・4=フックが既に包んだ命令"""
    try:
        t = shlex.split(os.environ["RTK_SHELL_CMD"])
        cmd = t[len(t) - 1 - t[::-1].index("eval") + 1]
    except (KeyError, ValueError, IndexError):
        return 3
    if cmd.startswith("exec {__cap}>") and "/tools/rtk/cap.py" in cmd:
        return 4
    if "--is-install" in sys.argv:
        return 0 if re.fullmatch(r"sh [\w./-]*tools/rtk/install\.sh", cmd.strip()) else 1
    p = problem(cmd)
    if p:
        print(p + "。命令は1つも動かしていない。理由があっても通さない")
        return 2
    print(re.sub(r"\s+", " ", cmd.strip())[:200])
    return 0


def main():
    if "--shell" in sys.argv:
        return shell_main()
    cmd = (json.load(sys.stdin).get("tool_input") or {}).get("command", "")
    if "--is-install" in sys.argv:
        return 0 if re.fullmatch(r"sh [\w./-]*tools/rtk/install\.sh", cmd.strip()) else 1
    try:
        cmd = json.loads(os.environ["OUT_J"])["hookSpecificOutput"]["updatedInput"]["command"]
    except (KeyError, ValueError, TypeError):
        pass
    p = problem(cmd)
    if p:
        sys.stderr.write(p + "。理由があっても通さない\n")
        return 2
    label = shlex.quote(re.sub(r"\s+", " ", cmd.strip())[:200])
    # cd と終了コードを残すため、パイプではなくファイル番号に流す。命令の中の exit でも cap を待つ(trap)
    wrapped = (
        "exec {__cap}> >(python3 %s %s); __capp=$!\n"
        "trap '__rc=$?; exec >&- 2>&- {__cap}>&-; wait $__capp; exit $__rc' EXIT\n"
        "{ %s\n} >&$__cap 2>&1 {__cap}>&-\n"
        "__rc=$?; trap - EXIT; exec {__cap}>&-; wait $__capp; (exit $__rc)"
    ) % (shlex.quote(os.path.join(HERE, "cap.py")), label, cmd)
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": {"command": wrapped}}}, ensure_ascii=False))
    return 0


sys.exit(main())
