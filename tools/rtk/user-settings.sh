#!/bin/sh
# 作業場所が /home/user(リポジトリの外)で始まる環境でも RTK の見張りを効かせる(ユーザー設定 ~/.claude/settings.json に書く)。
# 2026-12-22 指示「RTKを通す機械的な仕組みを作らんかい」: リポジトリの .claude/settings.json は、その中で Claude を起動した時しか読まれない。
#   作業場所が /home/user のスレッドでは、見張りも rtk の自動導入も動かず、git・grep が素通りしていた(12/22 星徒詳細のスレッド)。
# 使い方: 環境 Default の「セットアップスクリプト」が回す(何度回しても同じ)。会話の途中で回しても、その会話には効かない(2026-12-22 実測)。
# リポジトリの中で始まった時は、リポジトリ側の見張りが動くので、こちらは何もしない(二重に動かさない)。
# 2026-12-23: 見張りは ~/.claude/rtk-guard に写して使う。リポジトリの物を直に使うと、作業中に枝を替えたり食い違いの印が残ったりした時に、
#   全部の命令が止まる(12/22 に壊れた hook.sh を配って実際に止まった)。写した物を動かして、止める・通すの両方が合った時だけ登録する。
# 2026-12-23: このプロジェクトのスレッドでは、会話側の Claude が入れ物の外で動くので、settings.json のフックは読まれない(20:23 開始のスレッドで実測)。
#   入れ物の中の bash は settings.json の env を受け継ぐので、BASH_ENV に bash-env.sh を入れ、命令の道具の bash が始まる所で止める。
# 試し: bash tools/rtk/user-settings-test.sh
export PATH="$HOME/.local/bin:$PATH"
G="$HOME/.claude/rtk-guard"; F="$HOME/.claude/settings.json"
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
say() { echo "$1"; echo "$1" >> "$HOME/.claude/rtk-guard.log"; }
# 命令の道具と同じ形の bash を起こして、終わりの番号を見る
shtry() { BASH_ENV="$N/tools/rtk/bash-env.sh" bash -c "source $HOME/.claude/shell-snapshots/snapshot-bash-x.sh 2>/dev/null || true && eval '$1' && pwd -P >| /dev/null" > /dev/null 2>&1; echo $?; }
try() { printf '{"tool_name":"Bash","tool_input":{"command":"%s"}}' "$1" | CLAUDE_PROJECT_DIR="$R" sh "$N/tools/rtk/hook.sh" > /dev/null 2>&1; echo $?; }
mkdir -p "$G"
# push 前・commit 前の検査(git のフック)を効かせる。clone したままだと core.hooksPath が空で、tools/hooks があっても動かない(2026-12-23)。
# 隣のリポジトリも全部見る。tools/hooks が無ければ何もしない。別の値が入っていれば上書きしない。失敗しても先へ進む
for H in "$ROOT"/../*/; do
  [ -d "$H/tools/hooks" ] && [ -e "$H/.git" ] || continue
  H=$(cd "$H" && pwd); V=$(git -C "$H" config core.hooksPath 2> /dev/null)
  if [ "$V" = tools/hooks ]; then continue
  elif [ -n "$V" ]; then say "警告 $H の core.hooksPath は別の値($V)なので変えていない。tools/hooks の検査は動かない"
  elif grep -qs 'git lfs' "$H/.git/hooks/pre-push" && ! grep -qs 'git lfs' "$H/tools/hooks/pre-push"; then
    # 切り替えると .git/hooks の LFS(大きいファイルの本体を送る係)が動かなくなり、本体の無い push になる
    say "警告 $H の tools/hooks/pre-push に git lfs が無いので core.hooksPath を設定していない"
  elif git -C "$H" config core.hooksPath tools/hooks 2> /dev/null; then say "push 前の検査を効かせた: $H"
  else say "警告 $H の core.hooksPath を設定できなかった。tools/hooks の検査は動かない"; fi
done
for R in "$ROOT" "$ROOT"/../*; do  # 自分のリポジトリを先に、だめなら隣のリポジトリを試す(公開用に名前を書かない)
  [ -f "$R/tools/rtk/hook.sh" ] || continue
  R=$(cd "$R" && pwd); N=$(mktemp -d "$G/v.XXXXXX"); mkdir "$N/tools"
  cp -R "$R/tools/rtk" "$N/tools/"; [ -d "$R/tools/gates" ] && cp -R "$R/tools/gates" "$N/tools/"
  # RTK が無ければ今この場で入れる(公式リリースを sha256 で確かめる)
  command -v rtk > /dev/null 2>&1 || sh "$N/tools/rtk/install.sh" || say "rtk を入れられなかった(入るまで全ての命令が止まる。逃げ道は無い)"
  OK="$(try 'rtk git status') $(try 'rtk proxy cat a') $(try 'python3 a.py')"
  OK="$OK $(shtry 'rtk --version') $(shtry 'rtk proxy cat a') $(shtry 'git status')"
  WANT="0 2 2 0 2 2"; command -v rtk > /dev/null 2>&1 || WANT="2 2 2 2 2 2"
  if [ "$OK" = "$WANT" ] && sh -n "$N/tools/rtk/hook.sh"; then break; fi
  say "NG $R の見張りは使えない(期待 $WANT 実際 $OK)。次のリポジトリを試す"; N=
done
[ -n "$N" ] || { say "使える見張りが無いので登録しなかった"; exit 1; }
R="$R" N="$N" F="$F" python3 - <<'PY' || { say "settings.json に書けなかった"; exit 1; }
import json, os
r, n, f = os.environ["R"], os.environ["N"], os.environ["F"]
# 今ある設定は消さない。読めない時は書かずに止める
s = json.load(open(f)) if os.path.exists(f) and os.path.getsize(f) else {}
guard = 'if [ -f "$CLAUDE_PROJECT_DIR/tools/rtk/hook.sh" ]; then cat >/dev/null; exit 0; fi; '
h = s.setdefault("hooks", {})
def put(ev, entry, key):
    h[ev] = [e for e in h.get(ev, []) if key not in json.dumps(e)] + [entry]
put("PreToolUse", {"matcher": "Bash", "hooks": [{"type": "command",
    "command": guard + 'CLAUDE_PROJECT_DIR=%s exec sh %s/tools/rtk/hook.sh' % (r, n)}]}, "tools/rtk/hook.sh")
if os.path.exists(n + "/tools/gates/search_gate.py"):   # 2026-12-23 指示 20261223071400230: 撮った画の読み続けを止める(フックが読まれる形の時)
    put("PreToolUse", {"matcher": "Read", "hooks": [{"type": "command", "command": guard + 'exec python3 %s/tools/gates/search_gate.py' % n}]}, "tools/gates/search_gate.py")
put("SessionStart", {"hooks": [{"type": "command",
    "command": '[ -x "$HOME/.local/bin/rtk" ] || (sh %s/tools/rtk/install.sh >/tmp/rtk-install.log 2>&1 &)' % n}]}, "tools/rtk/install.sh")
e = s.setdefault("env", {})
if "/.claude/rtk-guard/" in e.get("BASH_ENV", "/.claude/rtk-guard/"):  # ほかの用途で入っている時は消さない
    e["BASH_ENV"] = n + "/tools/rtk/bash-env.sh"
else:
    print("BASH_ENV が別の用途で入っているので、命令の側の見張りは入れていない:", e["BASH_ENV"])
# bash は標準入力がソケットで SHLVL が 2 未満だと、BASH_ENV を読まずに ~/.bashrc を読む(本物の claude mcp serve で実測)。両方に入れる
# .bashrc の頭に置く(対話でない時に途中で return する行より前)。今ある中身は消さない
b = os.path.expanduser("~/.bashrc")
old = open(b, encoding="utf-8", errors="surrogateescape").read() if os.path.exists(b) else ""
line = '[ -f "%s/tools/rtk/bash-env.sh" ] && . "%s/tools/rtk/bash-env.sh" # rtk-guard\n' % (n, n)
new = line + "".join(l for l in old.splitlines(True) if not l.endswith("# rtk-guard\n"))
open(b + ".new", "w", encoding="utf-8", errors="surrogateescape").write(new)
if os.path.exists(b): os.chmod(b + ".new", os.stat(b).st_mode & 0o777)
os.replace(b + ".new", b)
json.dump(s, open(f + ".new", "w"), ensure_ascii=False, indent=2); os.replace(f + ".new", f)
PY
say "登録した: $R の見張り(写し $N)"
