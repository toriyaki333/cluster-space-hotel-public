#!/bin/sh
# 新しいワールドの見本の zip を templates/preview から作り直す(2026-12-27 指示 20261227161100260)。見本の表・部品を直したら、commit の前にこれを回す
#   中は <名前>_handoff/preview/…(宇宙ホテルの SpaceHotel_handoff/preview/ と同じ形)。名前は tools/world/world.env の WORLD_ID
REPO=$(cd "$(dirname "$0")/../.." && pwd); cd "$REPO" || exit 1
ID=$(sed -n 's/^WORLD_ID=//p' tools/world/world.env)
[ -n "$ID" ] && [ "$ID" != space-hotel ] || { echo "作らない: 宇宙ホテル(main)の見本は docs/handoff/SpaceHotel_handoff.zip のまま"; exit 1; }
# 2026-12-27 ③: 1枚の説明(docs/world-spec.md)があれば、先にそこから見本の表(rooms・place・views)を作り直す。説明に誤りがあれば止める
if [ -f docs/world-spec.md ]; then python3 -I tools/world/spec_to_preview.py docs/world-spec.md templates/preview || exit 1; fi
python3 -I - "$ID" <<'PY'
import os, sys, zipfile
i = sys.argv[1]; os.makedirs("docs/handoff", exist_ok=True)
z = zipfile.ZipFile(f"docs/handoff/{i}_handoff.zip", "w", zipfile.ZIP_DEFLATED)
for f in sorted(os.listdir("templates/preview")):
    zi = zipfile.ZipInfo(f"{i}_handoff/preview/{f}", (2026, 1, 1, 0, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED   # 日付を決めて、中身が同じなら同じ zip にする
    z.writestr(zi, open(os.path.join("templates/preview", f), "rb").read())
z.close(); print(f"見本の zip: docs/handoff/{i}_handoff.zip")
PY
