# 予約表の軽い道(tools/world/route.py)を、わざと作った「変えたファイル」で本当に動かす(2026-12-21 本人「それは効率悪いやり方やな？」)
import importlib.util, sys
R = sys.argv[1]; sp = importlib.util.spec_from_file_location("route", f"{R}/tools/world/route.py"); r = importlib.util.module_from_spec(sp); sp.loader.exec_module(r)
refp = r.ref_paths(R); fm = {"tools/export/armchair7f.js": ["7F"], "tools/export/dining2f.js": ["2F"]}; S = ",ref,export,check,floors,"; bad = []
def c(name, got, exp):
    if got != exp: bad.append(f"{name}: {got}({exp} のはず)")
st, fl, _ = r.decide(["Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs", "docs/worklog.md"], S, refp, fm)
c("Builder だけの直しは見本を撮り直さない", "ref" in st, False); c("Builder だけの直しは全部の階", fl, "")
st, fl, _ = r.decide(["tools/export/armchair7f.js", "docs/worklog.md"], S, refp, fm)
c("7F の椅子の直しは見本を撮り直す", "ref" in st, True); c("7F の椅子の直しは 7F だけ比べる", fl, "7F")
st, fl, _ = r.decide(["tools/export/armchair7f.js", "tools/export/make_site.py"], S, refp, fm)
c("階の決まっていないファイルが混ざれば全部の階", fl, "")
st, fl, _ = r.decide([], S, refp, fm)
c("差が読めない時は全部回す", "ref" in st, True)
if bad: print("\n".join(bad)); sys.exit(1)
print("route: 6 つとも合う")
