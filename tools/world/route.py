# 予約表の軽い道(2026-12-21 本人「おそい」「それは効率悪いやり方やな？」「もう無駄0こです！って言えるまで改善せなあかん」):
#   直しが変えたファイル(候補と main の差)を見て、回す段を減らす。
#   1) 見本の撮り直し(ref): 見本(ブラウザ版)の画に効くファイルを変えていなければ省く。効くファイル = seats.yml の paths(make_site.py が見本に写す物、
#      selftest が照らしている)+ 見本の zip・shoot_ref.js・shoot-ref.yml。ref は r35 で 13 分
#   2) Unity で比べる階: 変えたファイルが全部 floor_map.json に載っていれば、その階だけ撮って比べる(judge.py は JUDGE_FLOORS の階だけを相手と比べる)
#   記録だけのファイル(docs/・tools/selftest/・tools/world/・*.md)と書き出しの出力(Assets/SpaceHotel/Data/)は数えない
# 使い方: python3 -I tools/world/route.py <リポジトリ> <候補のブランチ> <steps(,ref,export,…,)>  → GITHUB_OUTPUT 向けに steps= と floors= と route= を出す
import fnmatch, json, os, re, subprocess, sys
# 3) 見た目に効かないファイル(上げる印・確かめる印・曲)だけの直しは、Unity の比べ(floors)を省き、floors=none を judge に渡す
#    (2026-12-21 指示 20261221144700178「最適化しとき」: 上げるだけの回 r の比べが 6 分、Unity の席を 1 つ使っていた)
NOVIEW = re.compile(r"^(tools/cluster/(upload|run)\.env|Assets/SpaceHotel/Audio/)")
IGN = re.compile(r"^(docs/|tools/selftest/|tools/world/|Assets/SpaceHotel/Data/)|\.md$")
def ref_paths(R):
    t = open(os.path.join(R, ".github/workflows/seats.yml"), encoding="utf-8").read()
    blk = t.split("paths:", 1)[1].split("workflow_dispatch", 1)[0] if "paths:" in t else ""
    return re.findall(r"^\s+- (\S+)\s*$", blk, re.M) + ["docs/handoff/**", "tools/export/shoot_ref.js", ".github/workflows/shoot-ref.yml"]
def decide(ch, steps, refp, fmap):
    st = [s for s in steps.strip(",").split(",") if s]; why = []
    # 2026-12-21 指示 20261221192400185「黒い床いれて、clusterに反映して」(比べ済みは撮り直さない): 段に floors が無い行は Unity の比べをしない(judge に none を渡す)
    nofl = "floors" not in st
    if not ch: return st, ("none" if nofl else ""), "差が読めないので全部" + ("(段に floors が無いので比べはしない)" if nofl else "")
    if "ref" in st and not any(fnmatch.fnmatch(f, p) for f in ch for p in refp):
        st.remove("ref"); why.append("見本の画に効くファイルが無いので撮り直しを省く")
    if nofl: why.append("段に floors が無いので Unity の比べはしない"); return st, "none", "・".join(why)
    rel = [f for f in ch if not IGN.search(f)]; fl = set()
    if "floors" in st and rel and all(NOVIEW.search(f) for f in rel):
        st.remove("floors"); why.append("見た目に効くファイルが無いので Unity の比べを省く"); return st, "none", "・".join(why)
    if rel and all(f in fmap for f in rel):
        for f in rel: fl |= set(fmap[f])
        why.append("比べる階: " + ",".join(sorted(fl)))
    else: why.append("比べる階: 全部" + (f"(階の決まっていないファイル {sum(1 for f in rel if f not in fmap)} 個)" if rel else ""))
    return st, ",".join(sorted(fl)), "・".join(why)
if __name__ == "__main__":
    R, br, steps = sys.argv[1:4]
    ch = subprocess.run(["git", "-C", R, "-c", "core.quotePath=false", "diff", "--name-only", f"origin/{os.environ.get('BASE', 'main')}...origin/{br}"], capture_output=True, text=True).stdout.split()
    fmap = {k: v for k, v in json.load(open(os.path.join(R, "tools/world/floor_map.json"), encoding="utf-8")).items() if not k.startswith("_")}
    st, fl, why = decide(ch, steps, ref_paths(R), fmap)
    print(f"steps=,{','.join(st)},\nfloors={fl}\nroute={why}")
