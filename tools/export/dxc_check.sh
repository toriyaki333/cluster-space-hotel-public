#!/bin/sh
# 生成した .shader の CGPROGRAM 部分を DXC で型チェック(Unity の代わりのざっとした確認)
ok=0; ng=0
for f in "$@"; do
  awk '/CGPROGRAM/{f=1;next}/ENDCG/{f=0}f' "$f" | grep -v '#pragma' > /tmp/sh/fake/t.hlsl
  if /tmp/dxc/bin/dxc -nologo -I /tmp/sh/fake -T vs_6_0 -E vert /tmp/sh/fake/t.hlsl -Fo /dev/null 2>/tmp/sh/fake/e1 && /tmp/dxc/bin/dxc -I /tmp/sh/fake -T ps_6_0 -E frag /tmp/sh/fake/t.hlsl -Fo /dev/null 2>/tmp/sh/fake/e2; then ok=$((ok+1)); else ng=$((ng+1)); echo "== $f"; grep -h "error" /tmp/sh/fake/e1 /tmp/sh/fake/e2 | head -5; fi
done
echo "ok=$ok ng=$ng"
