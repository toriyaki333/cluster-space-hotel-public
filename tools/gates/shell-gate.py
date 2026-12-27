#!/usr/bin/env python3
"""tools/rtk/bash-env.sh が呼ぶ。命令の道具の bash が始まる所で、危険な命令を止める(exit 2)。
2026-12-24 本人「ギットに置くだけでは忘れることがある」: /home/user で始まるスレッドは .claude/settings.json のフックが読まれず、
gate.py が1度も動いていなかった。push の時の検査は git の側(tools/hooks/pre-push)が受け持つ。
止められない物(返事・質問・往復数)は、スレッドの最初の命令で1回だけ画面に出す。試し: bash tools/gates/shell-gate-test.sh"""
import json
import os
import shlex
import subprocess
import sys

NOTICE = """[このスレッドの関門] 命令の RTK・危険な命令・push の検査は機械で止まる。
次は機械で止められないので自分で守る: 返事に「確かめた:」「未確認:」/質問は「聞く理由:」がある時だけ/
15往復か要約で新しいスレッドを案内/ミスの報告は「なぜ:」「仕組み:」「やり直し:」/
画面は frontend-design と ui-review を画面ごと/.claude の設定は本人が場所を書いた時だけ変える"""


def main():
    t = shlex.split(os.environ["RTK_SHELL_CMD"])
    cmd = t[len(t) - 1 - t[::-1].index("eval") + 1]
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if sid and os.environ.get("CLAUDE_CODE_PROJECTS_SESSION"):  # プロジェクトのスレッドだけ(環境のセットアップ中は出さない)
        mark = os.path.expanduser("~/.claude/gate-notice-" + sid)
        if not os.path.exists(mark):
            os.makedirs(os.path.dirname(mark), exist_ok=True)
            open(mark, "w").close()
            sys.stderr.write(NOTICE + "\n")
    gate = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gate.py")
    r = subprocess.run([sys.executable, gate], input=json.dumps({"tool_input": {"command": cmd}}), text=True,
                       capture_output=True, env={**os.environ, "GATE_MODE": "shell", "CLAUDE_PROJECT_DIR": os.getcwd()})
    sys.stderr.write(r.stderr)
    return r.returncode


sys.exit(main())
