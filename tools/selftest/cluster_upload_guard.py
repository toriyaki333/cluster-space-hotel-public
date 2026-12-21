# cluster に上げる所の見張り(2026-12-15 [色]、指示 00063・00064「アップロードの際は非公開にしといてね」)。
# 1) 上げる C# が呼ぶ CCK の関数は決めた物だけ(公開の設定を変える物は呼ばない)
#    サムネイル(2026-12-15 r3、cluster が無いワールドへの上げを断った)は PatchVenueSettingService だけで付け、
#    名前・説明はワールドの今の物(Prop(venue, "Name")・Prop(venue, "Description"))をそのまま渡す。直の PatchVenue・PatchVenuePayload は使わない
# 2) UploadVenueService は isBeta false・isPreview false(本番の上げ)で作る
# 3) 上げる workflow は upload.env の push だけで動き、UPLOAD=1 の時は「# 指示: 番号」の行がある
import re, sys, pathlib
R = pathlib.Path(sys.argv[1]); bad = []
cs = (R / "tools/ci/SpaceHotelClusterUpload.cs").read_text(encoding="utf-8")
code = "\n".join(l.split("//")[0] for l in cs.splitlines())
ok_calls = {"GetGroups", "PostRegisterNewVenue", "GetGroupVenues", "RunAsync", "Create", "GetRenderPipelinePresetId", "FindDisplayItemIds"}
calls = set(re.findall(r'GetMethod\("(\w+)"', code))
if calls - ok_calls: bad.append(f"決めていない CCK の関数を呼ぶ: {sorted(calls - ok_calls)}")
for w in ("Publish", "isPublic", "Release", "PatchVenuePayload", "PatchVenue(", "\"PatchVenue\""):
    if w in code: bad.append(f"上げる C# に {w} がある")
pv = re.findall(r'PatchVenueSettingService"\)\)\s*,([^;]*)', code)
for a in pv:
    if not re.match(r'\s*tok\s*,\s*venue\s*,\s*Prop\(venue, "Name"\)\s*,\s*Prop\(venue, "Description"\)\s*,\s*urls\s*,\s*th\s*\)', a):
        bad.append("PatchVenueSettingService に、ワールドの今の名前・説明以外を渡している")
if code.count("PatchVenueSettingService") != len(pv): bad.append("PatchVenueSettingService を決めた形以外で作っている")
m = re.search(r'RPC\.UploadVenueService"\)\)\s*,\s*tok\s*,\s*venue\s*,\s*desc\s*,\s*(\w+)\s*,\s*(\w+)', code)
if not m or m.groups() != ("false", "false"): bad.append("UploadVenueService が isBeta false・isPreview false で作られていない")
# 2026-12-21 指示 20261221141300177「テスト用にアップロードしといて」: 2 つ目はテスト用(isPreview true)だけ。
#   通常の上げの後・TEST=1 の時だけ・CCK の引数の名前が Preview なのを読んでから(当てずっぽうで true を渡さない)
ms = re.findall(r'RPC\.UploadVenueService"\)\)\s*,\s*tok\s*,\s*venue\s*,\s*desc\s*,\s*(\w+)\s*,\s*(\w+)', code)
if len(ms) > 2 or (len(ms) == 2 and ms[1] != ("false", "true")): bad.append("UploadVenueService の 2 つ目がテスト用(isBeta false・isPreview true)ではない")
wf = (R / ".github/workflows/cluster-upload.yml").read_text(encoding="utf-8")
if len(ms) == 2:
    i_t = code.find('"SPACEHOTEL_TEST_UPLOAD") != "1"'); i_n = code.find('IndexOf("Preview"'); i_2 = code.rfind('RPC.UploadVenueService")), tok')
    if not (0 <= i_t < i_2 and 0 <= i_n < i_2): bad.append("テスト用の上げが TEST=1 と引数の名前(Preview)を確かめる前にある")
    if "SPACEHOTEL_TEST_UPLOAD=$(sed -n 's/^TEST=//p' tools/cluster/upload.env)" not in wf: bad.append("cluster-upload.yml が upload.env の TEST を渡していない")
wf = (R / ".github/workflows/cluster-upload.yml").read_text(encoding="utf-8")
# 4) CCK の画面が上げる前に確かめる前提(3.4.0 UploadVenueView.cs IsVenueUploadSettingValid: サムネイルがあること)を満たしてから上げる
#    (2026-12-15 r3: 前提を読まずに書き、cluster に「venue thumbnail is required」で断られた)
if not ("ThumbnailUrls" in code and "if (has)" in code and 0 <= code.find("PatchVenueSettingService") < code.rfind("up();") and "CLUSTER_THUMBNAIL" in code):
    bad.append("上げる前にサムネイルを確かめて付ける所が無い(CCK の IsVenueUploadSettingValid の前提)")
if "CLUSTER_THUMBNAIL: /work/tools/cluster/thumbnail.jpg" not in wf or "-e CLUSTER_THUMBNAIL" not in wf: bad.append("cluster-upload.yml がサムネイルの絵を渡していない")
if not (R / "tools/cluster/thumbnail.jpg").exists():
    bad.append("tools/cluster/thumbnail.jpg が無い")
on = re.search(r"^on:\n((?:  .*\n)+)", wf, re.M)
# 2026-12-20 指示 20261220142800131: 予約表からの呼び出し(workflow_dispatch)も許す。ただし、その取り込みで upload.env が変わった時だけ上げる確かめが gate にあること
ol = [x.strip() for x in on.group(1).strip().splitlines() if not x.strip().startswith("#")] if on else []
if ol[:3] != ["push:", "branches: [main]", "paths: [tools/cluster/upload.env]"] or any(x not in ("workflow_dispatch:", "inputs:") and not x.startswith(("merge:", "bundles:")) for x in ol[3:]):
    bad.append("cluster-upload.yml が upload.env の push(と予約表からの呼び出し)以外でも動く")
if "workflow_dispatch:" in ol and 'git diff --name-only "$M^1" "$M"' not in wf:
    bad.append("予約表からの呼び出しで、取り込みで upload.env が変わったかを確かめていない")
env = (R / "tools/cluster/upload.env").read_text(encoding="utf-8")
if re.search(r"^UPLOAD=1$", env, re.M) and not re.search(r"^# 指示: 20\d{15} .*上げて", env, re.M):
    bad.append("UPLOAD=1 なのに「# 指示: 番号 …上げて…」の行が無い")
if re.search(r"^REUSE_RUN=", env, re.M) and not all(re.search(rf"^{k}=\S+$", env, re.M) for k in ("REUSE_SHA", "VENUE", "GROUP")):
    bad.append("REUSE_RUN(上げ直し)なのに REUSE_SHA・VENUE・GROUP のどれかが無い")
# 5) 同じワールドに上げる(VENUE だけ、REUSE_RUN なし。2026-12-15 指示 20261215113800070)のは、この手順で登録したワールドだけ(既存のワールドは触らない)
vm = re.search(r"^VENUE=(\S+)$", env, re.M)
if vm and not re.search(r"^REUSE_RUN=", env, re.M):
    if not re.search(r"^GROUP=\S+$", env, re.M): bad.append("同じワールドに上げるのに GROUP が無い")
    if not any(vm.group(1) in f.read_text(encoding="utf-8", errors="ignore") for f in R.glob("docs/debug/ci/*cluster-upload*/*.txt")):
        bad.append(f"VENUE {vm.group(1)} はこの手順で登録したワールドではない(上げた回の報告に無い)")
    if "needs.gate.outputs.venue == ''" not in wf or "grep -rqs" not in wf: bad.append("cluster-upload.yml が同じワールドの時に登録を飛ばさない・登録したワールドかを確かめない")
if not re.search(r"^UPLOAD=[01]$", env, re.M): bad.append("upload.env に UPLOAD=0 か 1 が無い")
for b in bad: print("  " + b)
sys.exit(1 if bad else 0)
