// 宇宙ホテル: 1F〜7F の見本の場所を全部 Unity で撮り、見本の画と数字で比べる(2026-12-13、ユーザー「7階までつくる」「見た目もととのえておけよ」)。
// メニュー「宇宙ホテル → 階ごとに見本と比べる」。GitHub の Unity は RunCi(tools/ci/unity_diag.sh の CI_METHOD、.github/workflows/unity-floors.yml)。
// 色のスレッドの SpaceHotelBuilder・SpaceHotelDiag は触らない(このファイルはシーンを読むだけ。シーンが無いか古ければ Builder.Build を呼ぶ)。
//
// 場所の出どころ: 見本 preview/script.js(index.html の script)1615〜1616 行の VIEWS 25 か所(番号は docs/ref の 01〜25 と同じ順)。
//   5F・6F は見本に場所が無いので、17「吹き抜けのバルコニー」と同じ置き方を FL[4]・FL[5] に移した場所(26〜29)。
//   その見本の画は tools/export/shoot_extra.js が見本を同じ場所から撮った物(docs/ref/extra)。
// 階の分け方: 目の高さ − 1.7(足の高さ)が FL=[0,12,19.5,27,34.5,42,49.5](script.js 32 行)のどの段か。
// 数字(見本と Unity を同じ 800×450 で):
//   輪郭: 160×90 に縮めた明るさ(log)の輪郭(Sobel)の相関。1=同じ、0=無関係。明るさ・色の違いに左右されにくい(形の比べ)
//   明暗: 32×18 に縮めた明るさ(log)の相関(明るい所・暗い所の並びの比べ)
//   偶然: 同じ回の Unity の画と、別の場所の見本の画との輪郭の相関の平均(これより十分高ければ、形が合っている)
//   色: 平均 RGB と、明るさの 10/50/90% の位置(SpaceHotelDiag と同じ数え方。明るさ = 0.2126R+0.7152G+0.0722B)
// 4項目の表(2026-12-13 ユーザー「比べるのは何 ひかりかただけ？」「うっかりやん」。4項目そろって初めて「比べた」。selftest 7i が列を見張る):
//   形 = 輪郭の相関(上と同じ。1 が同じ)
//   色 = 画を横4×縦3 のマスに分け、マスごとの平均 RGB の差 (|ΔR|+|ΔG|+|ΔB|)/3 を 12 マスで平均(0 が同じ、0〜255)
//   明るさ = 平均の明るさの差 Unity − 見本(0 が同じ、0〜255。負なら Unity が暗い)
//   物 = 置いてある物の位置と有無。位置: 輪郭の画(160×90)を上下左右 ±6 ずらして一番合うずれ(800 幅の画素に直す。0,0 が同じ)。
//        有無: 輪郭の画を横8×縦4 のマスに分け、輪郭の量が見本と2倍以上違い、多い方が画全体のマス平均以上のマスの数(0/32 が同じ)
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace SpaceHotel
{
    public static class SpaceHotelFloors
    {
        const float HK = 1.3f, PI = Mathf.PI;
        const int SW = 800, SH = 450;          // 見本の画(docs/ref)と同じ大きさ
        const int EW = 160, EH = 90;           // 輪郭を比べる大きさ
        const int LW = 32, LH = 18;            // 明暗の並びを比べる大きさ
        static readonly float[] FL = { 0, 12, 19.5f, 27, 34.5f, 42, 49.5f };
        const float RY = 19.5f + 1.7f;         // script.js 1594 行 RY=ROOMY+1.7

        // (番号, 名前, 見本の位置 x,y,z, yaw, pitch)。見本の画は docs/ref/番号_*.jpg、26〜は docs/ref/extra/番号_*.jpg
        // 2026-12-22 指示 20261222120100199: 試しのプレイヤー(SpaceHotelProbe)に同じ場所を渡す(番号・x・y・z・yaw・pitch をタブ区切り)
        public static string ViewsText() => string.Join("\n", Array.ConvertAll(Views, v => string.Join("\t", v.no, v.x.ToString("R", System.Globalization.CultureInfo.InvariantCulture), v.y.ToString("R", System.Globalization.CultureInfo.InvariantCulture), v.z.ToString("R", System.Globalization.CultureInfo.InvariantCulture), v.yaw.ToString("R", System.Globalization.CultureInfo.InvariantCulture), v.pitch.ToString("R", System.Globalization.CultureInfo.InvariantCulture))));
        static readonly (string no, string name, float x, float y, float z, float yaw, float pitch)[] Views =
        {
            ("01", "ロビー入口から", 0, 1.7f, -29, PI, .06f),
            ("02", "入口の廊下", 0, 1.7f, -30.6f, 0, .02f),
            ("03", "天球儀", 0, 13.7f, -15.6f, PI, .16f),
            ("04", "吹き抜けの星座", -3, RY + 12, -16.2f, PI - .15f, .35f),
            ("05", "1F水槽バー", 2, 1.7f, 9.8f, .2f, -.08f),
            ("06", "バーの天井のクラゲ", 0, 1.6f, 3.6f, 0, 1.2f),
            ("07", "バーのお酒の棚", .4f, 1.6f, 3.35f, .08f, .12f),
            ("08", "バーのケーキと飲み物", .3f, 1.5f, 4.75f, .06f, -.42f),
            ("09", "1F窓ぎわのくぼみ席", 1, 1.7f, 22.3f, PI + .25f, -.42f),
            ("10", "1F青のラウンジ", -18.3f, 1.6f, 14.3f, 2.23f, -.18f),
            ("11", "1F受付", 15.4f, 1.7f, -7.2f, -1.134f, .06f),
            ("12", "1F売店", 3, 1.8f, -5.5f, -.73f, -.02f),
            ("13", "窓の外のホテル棟", 27.6f, 49.5f + 1.7f, 15.9f, -2.09f, -.02f),
            ("14", "外の棟のバルコニー", 28.4f, 12 + 1.7f, 13.8f, -2.03f, .12f),
            ("15", "吹き抜けを見上げる", 6, 1.7f, 6, PI / 4, 1),
            ("16", "エレベーター", -3, 1.7f, 0, PI / 2, .32f),
            ("17", "吹き抜けのバルコニー", -3, 27 + 1.7f, -16.2f, PI - .15f, .12f),
            ("18", "2F結晶の天井", 0, 13.7f, 25, PI, .55f),
            ("19", "2Fクラゲの水槽", 0, 13.7f, -16.2f, 0, .08f),
            ("20", "客室フロア", -2, RY, -16.3f, -PI / 2 - .3f, .05f),
            ("21", "客室の扉", -1.2f, RY, 15.6f, -2.75f, .05f),
            ("22", "7Fソファ席", -17, 49.5f + 1.8f, -12, 2.2f, -.15f),
            ("23", "7Fピアノのステージ", -2.5f, 49.5f + 1.9f, -21.5f, -1.9f, -.22f),
            ("24", "7F二段の展望フロア", -2.1f, 49.5f + 1.7f, 20.9f, 2.01f, -.25f),
            ("25", "7F展望ラウンジ", 0, 49.5f + 1.7f, 28.5f, PI, -.06f),
            // 見本に場所が無い階(5F・6F)。17 と同じ置き方を移した(tools/export/shoot_extra.js と同じ値)
            ("26", "5F吹き抜けのバルコニー", -3, 34.5f + 1.7f, -16.2f, PI - .15f, .12f),
            ("27", "5F吹き抜けの向かい側", 3, 34.5f + 1.7f, 16.2f, -.15f, .12f),
            ("28", "6F吹き抜けのバルコニー", -3, 42 + 1.7f, -16.2f, PI - .15f, .12f),
            ("29", "6F吹き抜けの向かい側", 3, 42 + 1.7f, 16.2f, -.15f, .12f),
        };

        public static string FloorOf(float eyeY)
        {
            float feet = eyeY - 1.7f; int f = 0;
            for (int i = 0; i < FL.Length; i++) if (feet >= FL[i] - .3f) f = i;
            return (f + 1) + "F";
        }

        static string SS => Environment.GetEnvironmentVariable("SPACEHOTEL_SS") is string s && s != "" ? s : Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "宇宙ホテルSS");
        static string OutDir => Path.Combine(SS, "Unity_floors");

        [MenuItem("宇宙ホテル/階ごとに見本と比べる")]
        public static void Menu() { Run(); if (!Application.isBatchMode) EditorUtility.RevealInFinder(OutDir); }

        // GitHub の Unity の入口: unity_diag.sh が置いた run_diag.txt の「名前=値」(FAST・FALLOFF・CELL・見本の場所)を環境変数にしてから撮る。
        // 終わったら run_diag_done.txt(unity_diag.sh が待つ印)を書く
        public static void RunCi()
        {
            var t0 = DateTime.Now;
            var f = Path.Combine(SS, "run_diag.txt");
            if (File.Exists(f))
            {
                foreach (var raw in File.ReadAllLines(f))
                {
                    var line = raw.Trim(); int eq = line.IndexOf('=');
                    if (eq > 0) Environment.SetEnvironmentVariable(line.Substring(0, eq).Trim(), line.Substring(eq + 1).Trim());
                }
                File.Delete(f);
            }
            // tools/ci/floors.env(撮る階・にじみの試し)。Actions の画面の入力(SPACEHOTEL_FLOORS が既にある時)が先
            var fe = Environment.GetEnvironmentVariable("SPACEHOTEL_FLOORS_ENV");
            if (!string.IsNullOrEmpty(fe) && File.Exists(fe))
                foreach (var raw in File.ReadAllLines(fe))
                {
                    var line = raw.Trim(); int eq = line.IndexOf('=');
                    if (line.StartsWith("#") || eq <= 0) continue;
                    var k = line.Substring(0, eq).Trim();
                    if (string.IsNullOrEmpty(Environment.GetEnvironmentVariable(k))) Environment.SetEnvironmentVariable(k, line.Substring(eq + 1).Trim());
                }
            try { Run(); }
            catch (Exception e) { Debug.LogError("[宇宙ホテル] 階ごとの比べが止まりました: " + e); }
            Directory.CreateDirectory(SS);
            File.WriteAllText(Path.Combine(SS, "run_diag_done.txt"), $"{DateTime.Now:yyyy-MM-dd HH:mm:ss} 終わり({(DateTime.Now - t0).TotalSeconds:0.0} 秒)");
        }

        // ---------- 重さ(2026-12-15 [道具] 指示 20261215125900089) ----------
        // 数え方: カメラの見える範囲(錐台)に箱が入る形を数える(隠れて見えない物も数える。Unity の既定と同じく遮る物の省きは無い)。
        //   光の描き足し = 光を受ける材質(ForwardAdd の段がある shader)の形の箱に、範囲が届く点・スポットの光の数(Important の光は
        //   みなピクセル単位で、光ごとに描き直す。Unity 2022.3 の資料 RenderTech-ForwardRendering「Lights that have their Render Mode set to Important are always per-pixel」)。
        //   描く回数 = 形の材質の数 + 光の描き足し。三角形は描き足しも足す。UnityStats は同じ Render の後に読めた時だけ並べる(読めなければ「-」)。
        public class Weight { public int vis, add, draws, fold, inst, occ; public long tri, triOld, triVis, setp = -1, dcall = -1, batch = -1; public int matN; public Dictionary<string, int> matBy = new Dictionary<string, int>(); public string stats = "-"; public Dictionary<string, int> by = new Dictionary<string, int>(); }
        static Weight Measure(Camera cam)
        {
            var w = new Weight(); var planes = GeometryUtility.CalculateFrustumPlanes(cam);
            var lights = UnityEngine.Object.FindObjectsByType<Light>(FindObjectsSortMode.None).Where(l => l.enabled && l.gameObject.activeInHierarchy && (l.type == LightType.Point || l.type == LightType.Spot)).ToArray();
            // 2026-12-21 指示 20261221092700167: 同じ形・同じ材質で GPU インスタンシングが効く形(材質の enableInstancing と、instancing の版を既定で作る Surface Shader の StdN。ShaderUtil.HasInstancing は公開されていない)は、
            //   Unity がまとめて1回で描く(Unity 2021.3 の資料 GPUInstancing「draw multiple copies of the same mesh at once」・gpu-instancing-shader)。2つ目からは描く回数に足さず w.inst に数える。
            //   実機の回数は未測(この Unity は UnityStats が 0 のまま)なので、まとめた分は報告に分けて出す
            var instSeen = new HashSet<string>(); var matSeen = new HashSet<int>();   // SetPass の見当: 描く形の材質の種類(Built-in の描き方は材質が変わるたびに切り替える)
            foreach (var r in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None))
            {
                if (!r.enabled || !r.gameObject.activeInHierarchy || !GeometryUtility.TestPlanesAABB(planes, r.bounds)) continue;
                if (!r.isVisible && r.GetComponentInParent<LODGroup>() != null) continue;   // 2026-12-22 指示 20261222120100199: 遠くで切り替える形(LOD)は、この Render で Unity が描いた段だけ数える(近い形と粗い形を両方数えない)
                Mesh m = r is SkinnedMeshRenderer sk ? sk.sharedMesh : r.GetComponent<MeshFilter>()?.sharedMesh; if (m == null) continue;
                long t = 0; for (int i = 0; i < m.subMeshCount; i++) t += m.GetIndexCount(i) / 3;
                int nm = Math.Max(1, r.sharedMaterials.Length), na = 0;
                bool lit = r.sharedMaterials.Any(x => x != null && x.shader != null && x.shader.passCount > 0 && Enumerable.Range(0, x.shader.passCount).Any(i => x.shader.FindPassTagValue(i, new UnityEngine.Rendering.ShaderTagId("LightMode")).name == "ForwardAdd"));
                if (lit) foreach (var l in lights) if (r.bounds.SqrDistance(l.transform.position) < l.range * l.range) na++;
                // まとめた光(2026-12-15 指示 20261215141000091、Builder.FoldLights): 材質の _SLP{i}(位置・届く範囲)で、前の形なら光ごとに描き足していた数を数える
                int nf = 0; var fm = r.sharedMaterials.FirstOrDefault(x => x != null && x.HasProperty("_SLP0"));
                if (fm != null) for (int i = 0; i < 32; i++) { var P = fm.GetVector("_SLP" + i); if (P.w > 0 && r.bounds.SqrDistance(new Vector3(P.x, P.y, P.z)) < P.w * P.w) nf++; }
                int nd = nm + na;
                if (r is MeshRenderer && r.sharedMaterials.Length > 0 && r.sharedMaterials.All(x => x != null && x.enableInstancing && x.shader != null && x.shader.name == "SpaceHotel/StdN")
                    && !instSeen.Add(m.GetInstanceID() + "|" + string.Join(",", r.sharedMaterials.Select(x => x.GetInstanceID())) + "|" + na)) { w.inst += nd; nd = 0; }
                if (r.isVisible) { w.occ += nd; w.triVis += t * (1 + na); }   // O の試し: この Render で Unity が描いた形(隠れた物の省きも入る)
                foreach (var mm in r.sharedMaterials) if (mm != null && matSeen.Add(mm.GetInstanceID()))
                {   // 材質の種類の内訳(どこを減らせば SetPass の見当が下がるか): シェーダーの名前の後ろ/材質の名前の頭(まとめの種類)
                    string sh = mm.shader != null ? mm.shader.name.Replace("SpaceHotel/", "") : "-"; sh = System.Text.RegularExpressions.Regex.Replace(sh, @"^G\d+(Sky)?$", "G");
                    string kk = sh + "/" + System.Text.RegularExpressions.Regex.Match(mm.name, @"^(cT|cA|cS|cK|cq|c|m|inst)").Value;
                    w.matBy.TryGetValue(kk, out int q); w.matBy[kk] = q + 1;
                }
                w.vis++; w.add += na; w.fold += nf; w.draws += nd; w.tri += t * (1 + na); w.triOld += t * (1 + na + nf);
                // 2026-12-20 指示 20261220120400116「目標もきめてね」: 描く回数の内訳(一番上の1つ下の子の名前ごと、末尾の番号は外してまとめる)。どこを削れば目標に届くかを数字で選ぶため
                var tt = r.transform; while (tt.parent != null && tt.parent.parent != null) tt = tt.parent;   // 一番上(SpaceHotel_1F など)の1つ下の子。一番上だけでは全部が1つにまとまった(予約表 r9)
                string top = System.Text.RegularExpressions.Regex.Replace(tt.name, @"[\d_#().-]+$", ""); int cur; w.by.TryGetValue(top, out cur); w.by[top] = cur + nd;
            }
            w.matN = matSeen.Count;
            var us = typeof(Editor).Assembly.GetType("UnityEditor.UnityStats");
            if (us != null)
            {
                Func<string, object> g = n => us.GetProperty(n, System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Static)?.GetValue(null);
                if (g("triangles") != null) w.stats = $"三角形 {g("triangles"):N0}・batches {g("batches")}・SetPass {g("setPassCalls")}";
            }
            return w;
        }
        static string WeightTable(List<Shot> shots)
        {
            var sb = new StringBuilder();
            var ws = shots.Where(x => x.w != null).ToList(); if (ws.Count == 0) return "";
            var mx = ws.OrderByDescending(x => x.w.tri).First();
            sb.AppendLine($"重さ(全 {ws.Count} か所): 描く回数 平均 {ws.Average(x => x.w.draws):0}・最大 {ws.Max(x => x.w.draws)} / 三角形(光の描き足し込み) 平均 {ws.Average(x => x.w.tri) / 1e6:0.00}M・最大 {mx.w.tri / 1e6:0.00}M({mx.no}) / 光の描き足し 平均 {ws.Average(x => x.w.add):0}");
            var mo = ws.OrderByDescending(x => x.w.triOld).First();
            if (ws.Any(x => x.w.fold > 0)) sb.AppendLine($"まとめる前の形なら(点光源を光ごとに描き足す): 描く回数 平均 {ws.Average(x => x.w.draws + x.w.fold):0}・最大 {ws.Max(x => x.w.draws + x.w.fold)} / 三角形 平均 {ws.Average(x => x.w.triOld) / 1e6:0.00}M・最大 {mo.w.triOld / 1e6:0.00}M({mo.no}) / まとめた光の描き足し 平均 {ws.Average(x => x.w.fold):0}");
            sb.AppendLine($"隠れた物・遠くで消えた物を省いた描く回数(Unity が描いた形 isVisible): 平均 {ws.Average(x => x.w.occ):0}・最大 {ws.Max(x => x.w.occ)}({ws.OrderByDescending(x => x.w.occ).First().no}) / 三角形 平均 {ws.Average(x => x.w.triVis) / 1e6:0.00}M・最大 {ws.Max(x => x.w.triVis) / 1e6:0.00}M");
            sb.AppendLine("場所ごと(Unity が描いた形): " + string.Join("・", ws.Select(x => $"{x.no} {x.w.occ}回 {x.w.triVis / 1e6:0.00}M")));
            if (ws.Any(x => x.w.inst > 0)) sb.AppendLine($"インスタンシングで1回にまとめた分(描く回数に足していない、実機の数は未測): 平均 {ws.Average(x => x.w.inst):0}・最大 {ws.Max(x => x.w.inst)}");
            var wsp = ws.Where(x => x.w.setp >= 0).ToList();
            if (wsp.Count > 0) { var ms = wsp.OrderByDescending(x => x.w.setp).First();
                sb.AppendLine($"Unity の数え(ProfilerRecorder、Render 1 回ずつ、{wsp.Count} か所): SetPass 平均 {wsp.Average(x => x.w.setp):0}・最大 {ms.w.setp}({ms.no}) / Draw Calls 平均 {wsp.Average(x => x.w.dcall):0}・最大 {wsp.Max(x => x.w.dcall)} / Batches 平均 {wsp.Average(x => x.w.batch):0}・最大 {wsp.Max(x => x.w.batch)}");
                sb.AppendLine("Unity の数え 場所ごと: " + string.Join("・", wsp.Select(x => $"{x.no} SetPass {x.w.setp}・Draw {x.w.dcall}・Batch {x.w.batch}"))); }
            else sb.AppendLine("Unity の数え(ProfilerRecorder): 読めない(Render の前後で数が増えない)");
            { var mm = ws.OrderByDescending(x => x.w.matN).First(); sb.AppendLine($"SetPass の見当(計算、描く形の材質の種類の数): 平均 {ws.Average(x => x.w.matN):0}・最大 {mm.w.matN}({mm.no})");
              sb.AppendLine($"材質の種類の内訳({mm.no}、シェーダー/まとめの種類、多い順): " + string.Join("・", mm.w.matBy.OrderByDescending(kv => kv.Value).Select(kv => $"{kv.Key} {kv.Value}"))); }
            var md = ws.OrderByDescending(x => x.w.draws).First();
            sb.AppendLine($"描く回数の内訳({md.no} {md.name}、多い順): " + string.Join("・", md.w.by.OrderByDescending(kv => kv.Value).Take(8).Select(kv => $"{kv.Key} {kv.Value}")));
            sb.AppendLine("| 場所 | 名前 | 見える形 | 光の描き足し | まとめた光 | 描く回数 | 三角形 | UnityStats |");
            foreach (var s in ws.OrderBy(x => x.no)) sb.AppendLine($"| {s.no} | {s.name} | {s.w.vis} | {s.w.add} | {s.w.fold} | {s.w.draws} | {s.w.tri / 1e6:0.00}M | {s.w.stats} |");
            return sb.ToString();
        }
        class Shot { public string no, name, floor; public float[] edge, lum; public float edgeR = float.NaN, lumR = float.NaN; public string uStat = "", rStat = ""; public double sec; public bool hasRef; public C4 c4; public Weight w; }

        public static void Run()
        {
            var t0 = DateTime.Now;
            Directory.CreateDirectory(OutDir);
            Shader.SetGlobalFloat("_SHFixT", 10f);   // 見本の画は動く物の時刻 10 秒で撮り直した(2026-12-14 [色]、make_site.py の window.__T・gen_shaders.py の _SHFixT)
            foreach (var old in Directory.GetFiles(OutDir, "*.jpg")) File.Delete(old);
            var r = new StringBuilder();
            r.AppendLine($"宇宙ホテル 階ごとに見本と比べる {DateTime.Now:yyyy-MM-dd HH:mm:ss}");
            // シーン: 保存した物を開く。無いか、作った時の Builder が今と違えば作り直す(色のスレッドの直しを必ず入れて撮るため)
            var tb = DateTime.Now;
            if (GameObject.Find("SpaceHotel_1F") == null && File.Exists(SpaceHotelBuilder.SCENE_PATH)) EditorSceneManager.OpenScene(SpaceHotelBuilder.SCENE_PATH);
            var root = GameObject.Find("SpaceHotel_1F");
            string stamp = SpaceHotelBuilder.BuilderStamp(), was = "シーン無し";
            if (root != null) { was = "印なし"; foreach (var c in root.GetComponentsInChildren<Transform>(true)) if (c.name.StartsWith("BuiltBy_")) was = c.name.Substring(8); }
            if (root == null || was != stamp || root.GetComponentsInChildren<Renderer>(true).Any(x => x.sharedMaterial == null))
            {
                if (root != null) UnityEngine.Object.DestroyImmediate(root);
                SpaceHotelBuilder.Build();
                root = GameObject.Find("SpaceHotel_1F");
            }
            if (root == null) { r.AppendLine("止めた: シーンを作れませんでした"); Write(r); return; }
            // 2F〜7F の後処理(BuildUpperPost)が無いか古ければ足して保存する(Builder の印は Builder のファイルだけなので、こちらは名前の印で見る)
            if (!root.GetComponentsInChildren<Transform>(true).Any(x => x.name == $"{UPPER_NAME}_{UpperStamp()}"))
            {
                BuildUpperPost(root.transform);
                EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene(), SpaceHotelBuilder.SCENE_PATH);
                r.AppendLine($"2F〜 の後処理を足した: {UPPER_NAME}_{UpperStamp()}");
            }
            r.AppendLine($"シーン: Builder {stamp}(前のシーン {was})、用意 {(DateTime.Now - tb).TotalSeconds:0.0} 秒、形 {root.GetComponentsInChildren<Renderer>(true).Length} 個");
            r.AppendLine(SpaceHotelBuilder.LiftReport);   // 2026-12-15 [2F〜7F] エレベーターのボタン・扉の壁の数(指示 20261215121400076)
            r.AppendLine($"環境: FAST={Env("SPACEHOTEL_FAST")} FALLOFF={Env("SPACEHOTEL_FALLOFF")} CELL={Env("SPACEHOTEL_CELL")} SUN={Env("SPACEHOTEL_SUN")} / 描く物 {SystemInfo.graphicsDeviceName} / CPU {SystemInfo.processorCount} 個");

            string refDir = Environment.GetEnvironmentVariable("SPACEHOTEL_REF_DIR") ?? "";
            if (refDir == "" || !Directory.Exists(refDir)) refDir = Path.GetFullPath("docs/ref");
            string src = File.Exists("Assets/SpaceHotel/Data/source_version.txt") ? File.ReadAllText("Assets/SpaceHotel/Data/source_version.txt").Trim() : "";
            string refVer = File.Exists(Path.Combine(refDir, "version.txt")) ? File.ReadAllText(Path.Combine(refDir, "version.txt")).Trim() : "";
            string exVer = File.Exists(Path.Combine(refDir, "extra", "version.txt")) ? File.ReadAllText(Path.Combine(refDir, "extra", "version.txt")).Trim() : "";
            r.AppendLine($"見本の画の版: データ {Short(src)} / 見本 {Short(refVer)} / 足した場所(5F・6F) {Short(exVer)} → {(src != "" && src == refVer ? "同じ" : "違う(数字は参考)")}{(exVer != "" && exVer != src ? "・足した場所は違う版" : "")}");

            // 撮る階: SPACEHOTEL_FLOORS=2F,3F のように絞れる(空なら全部)
            var only = (Environment.GetEnvironmentVariable("SPACEHOTEL_FLOORS") ?? "").Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries).Select(s => s.Trim()).ToArray();
            var shots = new List<Shot>();
            bloomRows.Clear(); bloom4.Clear();
            // SPACEHOTEL_BLOOMSET=名前:diffusion,intensity,threshold(線形),softKnee;…(PPv2 の Bloom の値。threshold は線形の値で書き、ここで sRGB に直して入れる)
            var bloomSets = new List<(string name, float diff, float inten, float thr, float knee)>();
            foreach (var part in (Environment.GetEnvironmentVariable("SPACEHOTEL_BLOOMSET") ?? "").Split(new[] { ';' }, StringSplitOptions.RemoveEmptyEntries))
            {
                var nv = part.Split(':'); if (nv.Length != 2) continue; var x = nv[1].Split(',');
                float d, i, t, k;
                if (x.Length == 4 && float.TryParse(x[0], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out d) && float.TryParse(x[1], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out i)
                    && float.TryParse(x[2], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out t) && float.TryParse(x[3], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out k))
                    bloomSets.Add((nv[0].Trim(), d, i, t, k));
            }
            if (UPPERFIX) r.AppendLine("上の階の直し: あり(2F〜7F の場所だけ、霧なし・色の仕上げの .88 を外す。見本 script.js 1687 行)");
            if (bloomSets.Count > 0) r.AppendLine((BLOOMFOG0 ? "(2F〜 は霧なしで撮る) " : "") + "にじみの試し: " + string.Join(" / ", bloomSets.Select(b => $"{b.name}=広がり{b.diff}・強さ{b.inten}・しきい値(線形){b.thr}・ひざ{b.knee}")));
            var go = new GameObject("_FloorsCamera");
            // r19(2026-12-14): カメラの的を 16bit 小数にする(SPACEHOTEL_RT=32 で前の ARGB32)。色のスレッドの v45 r34(a6e46bc)で、ARGB32 の的では
            //   後処理の前に明るさが 1 で切れ、にじみが効いていなかった(12 の明るさ −9.8→−0.2)。cluster の本番のカメラは HDR なので 16bit の方が本番に近い。
            //   読んだ線形の値を sRGB に直して 8bit の画にする(色のスレッドの SpaceHotelDiag と同じやり方)
            bool rt32 = (Environment.GetEnvironmentVariable("SPACEHOTEL_RT") ?? "").Trim() == "32";
            // 2026-12-14: 見本の画と書き出しは動く物の時刻 10 秒(色のスレッドの make_site.py・gen_shaders.py の _SHFixT)。撮る間だけ自作シェーダーの時刻を 10 に止め、最後に 0(本番どおり)へ戻す
            Shader.SetGlobalFloat("_SHFixT", FIXT);
            r.AppendLine($"自作シェーダーの時刻: {FIXT}(_SHFixT、見本の画と同じ。0 は止めない)");
            var rt = new RenderTexture(SW, SH, 24, rt32 ? RenderTextureFormat.ARGB32 : RenderTextureFormat.ARGBHalf) { antiAliasing = 1 };
            var tex = new Texture2D(SW, SH, TextureFormat.RGB24, false);
            var ftex = rt32 ? null : new Texture2D(SW, SH, TextureFormat.RGBAFloat, false, true);
            r.AppendLine($"カメラの的: {(rt32 ? "ARGB32" : "ARGBHalf")}(r19 から 16bit 小数。SPACEHOTEL_RT=32 で ARGB32)");
            Action grab = () =>
            {
                RenderTexture.active = rt;
                if (ftex == null) { tex.ReadPixels(new Rect(0, 0, SW, SH), 0, 0); tex.Apply(); return; }
                ftex.ReadPixels(new Rect(0, 0, SW, SH), 0, 0); ftex.Apply(); var px = ftex.GetPixels();
                for (int j = 0; j < px.Length; j++) px[j] = new Color(Mathf.LinearToGammaSpace(Mathf.Clamp01(px[j].r)), Mathf.LinearToGammaSpace(Mathf.Clamp01(px[j].g)), Mathf.LinearToGammaSpace(Mathf.Clamp01(px[j].b)));
                tex.SetPixels(px); tex.Apply();
            };
            try
            {
                var cam = go.AddComponent<Camera>();
                cam.fieldOfView = 64; cam.nearClipPlane = .05f; cam.farClipPlane = 6000;   // script.js 27 行 PerspectiveCamera(64, …, .05, 6000)
                cam.clearFlags = CameraClearFlags.Skybox; cam.backgroundColor = new Color(.01f, .01f, .04f); cam.allowHDR = true;   // 2026-12-15 指示 20261215120000086: 空はスカイボックス(cluster のカメラと同じく RenderSettings.skybox を描く)
                bool pp = false;
#if UNITY_POST_PROCESSING_STACK_V2
                var ids = AssetDatabase.FindAssets("t:PostProcessResources");
                if (ids.Length > 0)
                {
                    var res = AssetDatabase.LoadAssetAtPath<UnityEngine.Rendering.PostProcessing.PostProcessResources>(AssetDatabase.GUIDToAssetPath(ids[0]));
                    var pl = go.AddComponent<UnityEngine.Rendering.PostProcessing.PostProcessLayer>();
                    pl.Init(res);
                    int ppl = LayerMask.NameToLayer("PostProcessing");
                    pl.volumeLayer = ppl >= 0 ? (1 << ppl) : 1;
                    pl.volumeTrigger = go.transform;
                    pp = true;
                }
#endif
                r.AppendLine($"後処理: {(pp ? "あり" : "無い(見本と比べる色は参考)")}");
                cam.targetTexture = rt;
                // 2026-12-22 指示 20261222120100199(コーディネーター「GitHub の Unity で SetPass の回数を測り、採否と要約にも」): Unity の Rendering の数え
                //   (ProfilerRecorder、ProfilerCategory.Render の "SetPass Calls Count"・"Draw Calls Count"・"Batches Count")を、Render の前と後の CurrentValue の差で1か所ずつ読む。
                //   資料: https://docs.unity.com/en-us/engine/6000.0/manual/analysis/graphics-performance-profiling/profile-rendering/profiler-rendering(ProfilerRecorder.StartNew の例)。読めなければ -1 のまま「読めない」と出す
                var rSp = Unity.Profiling.ProfilerRecorder.StartNew(Unity.Profiling.ProfilerCategory.Render, "SetPass Calls Count");
                var rDc = Unity.Profiling.ProfilerRecorder.StartNew(Unity.Profiling.ProfilerCategory.Render, "Draw Calls Count");
                var rBt = Unity.Profiling.ProfilerRecorder.StartNew(Unity.Profiling.ProfilerCategory.Render, "Batches Count");
                foreach (var v in Views)
                {
                    string floor = FloorOf(v.y);
                    if (only.Length > 0 && Array.IndexOf(only, floor) < 0 && Array.IndexOf(only, v.no) < 0) continue;
                    go.transform.position = new Vector3(v.x * HK, v.y, -v.z * HK);   // 見本の x,z は 1.3 倍、z は反転(SpaceHotelDiag.Place と同じ)
                    go.transform.rotation = Quaternion.Euler(-v.pitch * Mathf.Rad2Deg, -v.yaw * Mathf.Rad2Deg, 0);
                    bool fixOn = UPPERFIX && floor != "1F" && UpperApply();   // 上の階の直しの試し(頭の説明)
                    var ts = DateTime.Now;
                    long sp0 = rSp.Valid ? rSp.CurrentValue : -1, dc0 = rDc.Valid ? rDc.CurrentValue : -1, bt0 = rBt.Valid ? rBt.CurrentValue : -1;
                    cam.Render();
                    long sp1 = rSp.Valid ? rSp.CurrentValue : -1, dc1 = rDc.Valid ? rDc.CurrentValue : -1, bt1 = rBt.Valid ? rBt.CurrentValue : -1;
                    grab();
                    var s = new Shot { no = v.no, name = v.name, floor = floor, sec = (DateTime.Now - ts).TotalSeconds, w = Measure(cam) };
                    if (sp0 >= 0 && sp1 > sp0) { s.w.setp = sp1 - sp0; s.w.dcall = dc1 - dc0; s.w.batch = bt1 - bt0; }
                    var up = tex.GetPixels32();   // 下の行から
                    s.edge = Edge(up, SW, SH); s.lum = Small(up, SW, SH, LW, LH); s.uStat = Stats(up);
                    var refFile = FindRef(refDir, v.no);
                    Color32[] rp = null;
                    if (refFile != null)
                    {
                        var rtex = new Texture2D(2, 2, TextureFormat.RGB24, false);
                        if (ImageConversion.LoadImage(rtex, File.ReadAllBytes(refFile)) && rtex.width == SW && rtex.height == SH)
                        {
                            rp = rtex.GetPixels32(); s.hasRef = true; s.rStat = Stats(rp);
                            s.edgeR = Corr(s.edge, Edge(rp, SW, SH)); s.lumR = Corr(s.lum, Small(rp, SW, SH, LW, LH));
                        }
                        UnityEngine.Object.DestroyImmediate(rtex);
                    }
                    if (rp != null) s.c4 = Compare4(up, rp, s.edge);
                    shots.Add(s);
                    SideBySide(rp, up, Path.Combine(OutDir, $"{v.no}_{floor}_{v.name}.jpg"));
                    if (rp != null) { var a = Num(up); var b = Num(rp); bloomRows.Add(("今", v.no, s.edgeR, s.lumR, Math.Abs(a[0] - b[0]) + Math.Abs(a[1] - b[1]) + Math.Abs(a[2] - b[2]), Math.Abs(a[3] - b[3]), s.sec)); }
                    // 光のにじみ(bloom)の試し: SPACEHOTEL_BLOOMSET の組ごとに、同じ場所でもう一度撮る(シーンは変えず、撮ったら戻す)
                    if (rp != null) foreach (var bs in bloomSets)
                    {
                        if (!BloomApply(bs.diff, bs.inten, bs.thr, bs.knee, floor != "1F")) { r.AppendLine("にじみの試し: 後処理の Bloom が見つからない(飛ばした)"); break; }
                        var tb2 = DateTime.Now;
                        // SPACEHOTEL_BLOOMFOG=0(2026-12-14 r26): にじみの組を霧なしで撮る(2F〜 のみ)。r25 で霧を切ると明るすぎた(平均 +2.4)ので、霧なし＋にじみの強さを並べるため
                        bool bfo = RenderSettings.fog; if (BLOOMFOG0 && floor != "1F") RenderSettings.fog = false;
                        cam.Render(); grab();
                        RenderSettings.fog = bfo;
                        var sec2 = (DateTime.Now - tb2).TotalSeconds;
                        var up2 = tex.GetPixels32(); var a = Num(up2); var b = Num(rp);
                        bloomRows.Add((bs.name, v.no, Corr(Edge(up2, SW, SH), Edge(rp, SW, SH)), Corr(Small(up2, SW, SH, LW, LH), Small(rp, SW, SH, LW, LH)), Math.Abs(a[0] - b[0]) + Math.Abs(a[1] - b[1]) + Math.Abs(a[2] - b[2]), Math.Abs(a[3] - b[3]), sec2));
                        var e2 = Edge(up2, SW, SH); bloom4.Add((bs.name, v.no, floor, Corr(e2, Edge(rp, SW, SH)), Compare4(up2, rp, e2)));
                        SideBySide(rp, up2, Path.Combine(OutDir, $"{v.no}_{floor}_にじみ{bs.name}.jpg"));
                        // r35(2026-12-14): にじみの組ごとの 4×3 マスの明るさ。見本の「にじみなし」(light_contrib.txt)と並べ、形の明るさとにじみの広がりを分けるため
                        lightRows.Add($"  {v.no}: にじみ{bs.name} → 平均 {up2.Average(c => (double)L(c)):0.0} マス {string.Join(" ", Cells12(up2, SW, SH).Select(x => x.ToString("0")))} / そのまま マス {string.Join(" ", Cells12(up, SW, SH).Select(x => x.ToString("0")))}");
                        BloomRestore();
                    }
                    if (fixOn) UpperRestore();
                    // 光の試し(SPACEHOTEL_LIGHTTEST=場所の番号): 近い光を1つずつ消して撮り、どの光が画をどれだけ明るくしているか(平均の明るさの差)を出す
                    if (rp != null && (Environment.GetEnvironmentVariable("SPACEHOTEL_LIGHTTEST") ?? "").Split(',').Select(x => x.Trim()).Contains(v.no))   // 2026-12-14 から番号を , で並べられる
                    {
                        double baseL = Num(up)[3]; double baseM = up.Average(c => (double)L(c)); var baseG = Cells12(up, SW, SH);
                        lightRows.Add($"  {v.no}: マス(見本と同じ式) {string.Join(" ", baseG.Select(x => x.ToString("0")))}");
                        foreach (var lt in UnityEngine.Object.FindObjectsByType<Light>(FindObjectsSortMode.None).Where(x => x.enabled && x.type != LightType.Directional).OrderBy(x => (x.transform.position - go.transform.position).magnitude).Take(10))   // 見本側(tools/export/light_contrib.js)も近い 10 個
                        {
                            lt.enabled = false;
                            cam.Render(); grab();
                            var up4 = tex.GetPixels32(); double m4 = up4.Average(c => (double)L(c));
                            var lp = lt.transform.position; lightRows.Add($"  {v.no}: {lt.name} 見本の位置 ({lp.x / HK:0.0},{lp.y:0.0},{-lp.z / HK:0.0}) 強さ {lt.intensity:0.00} 範囲 {lt.range:0.000} 色 {lt.color} 距離 {(lt.transform.position - go.transform.position).magnitude:0.0} → 消すと平均の明るさ {baseM:0.0}→{m4:0.0} マスの差 {string.Join(" ", Cells12(up4, SW, SH).Select((x, j) => (x - baseG[j]).ToString("0")))}");
                            SideBySide(rp, up4, Path.Combine(OutDir, $"{v.no}_{floor}_光なし_{lt.name}.jpg"));
                            lt.enabled = true;
                        }
                        // 2026-12-14: 4×3 マスの真ん中に何が写っているか(当たり判定のある一番手前の形の材質)。見本側 light_contrib.js の「マス」の行と並べるため。
                        //   点は見本の世界の位置(Unity の z を反転)。当たり判定は不透明の形だけなので、透明な物は抜けて奥が出る
                        float th = Mathf.Tan(cam.fieldOfView * .5f * Mathf.Deg2Rad), asp = SW / (float)SH;
                        for (int j = 0; j < 12; j++)
                        {
                            float nx = ((j % 4) + .5f) / 4 * 2 - 1, ny = 1 - ((j / 4) + .5f) / 3 * 2;
                            var dir = (go.transform.rotation * new Vector3(nx * th * asp, ny * th, 1)).normalized;
                            string what = "なし";
                            if (Physics.Raycast(go.transform.position, dir, out var hh, 500))
                            {
                                var rr = hh.collider.GetComponent<Renderer>(); var mm = rr != null ? rr.sharedMaterial : null;
                                Func<string, string> F = k => mm != null && mm.HasProperty(k) ? mm.GetFloat(k).ToString("0.00") : "-";
                                what = $"{hh.collider.name} {(mm != null ? mm.shader.name : "-")} 色{(mm != null && mm.HasProperty("_Color") ? mm.GetColor("_Color").ToString() : "-")} 発光{(mm != null && mm.HasProperty("_EmissionColor") ? mm.GetColor("_EmissionColor").ToString() : "-")} つや{F("_Glossiness")} 金属{F("_Metallic")} 映り{F("_EnvI")} 弱まり{F("_Falloff")} 距離{hh.distance:0.0} 点({hh.point.x:0.0},{hh.point.y:0.0},{-hh.point.z:0.0})";
                            }
                            lightRows.Add($"  {v.no}: マス{j}({"上中下"[j / 4]}{j % 4 + 1}) {what}");
                        }
                    }
                    // 隠す試し(SPACEHOTEL_HIDETEST=場所の番号、2026-12-14 r22): 14 の手前のオーロラの幕(見本の auroraIn = 書き出した G14)を隠して撮る・霧を切って撮る。
                    //   見本側 tools/export/light_contrib.js(MODE=hide)の同じ試しと 4×3 マスで並べ、幕と奥の壁のどちらが暗いかを分けるため。幕は時刻で動くので Unity の時刻も出す
                    if (rp != null && (Environment.GetEnvironmentVariable("SPACEHOTEL_HIDETEST") ?? "").Split(',').Select(x => x.Trim()).Contains(v.no))
                    {
                        var g0 = Cells12(up, SW, SH);
                        lightRows.Add($"  {v.no}: 隠す試し Unity の時刻 _Time {Shader.GetGlobalVector("_Time")}・起動から {Time.realtimeSinceStartup:0.0} 秒 / マス(そのまま) {string.Join(" ", g0.Select(x => x.ToString("0")))} 平均 {up.Average(c => (double)L(c)):0.0}");
                        // 隠すシェーダー(SPACEHOTEL_HIDESH=G7,G8 のように。既定 G14)。r29 から霧も切って撮る(見本は 2F〜 で霧 0)
                        var hsh = (Environment.GetEnvironmentVariable("SPACEHOTEL_HIDESH") ?? "G14").Split(',').Select(x => "SpaceHotel/" + x.Trim()).ToList();
                        var hid = UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None).Where(x => x.enabled && x.sharedMaterial != null && hsh.Contains(x.sharedMaterial.shader.name)).ToList();
                        foreach (var h in hid) h.enabled = false;
                        bool fo4 = RenderSettings.fog; RenderSettings.fog = false;
                        cam.Render(); grab(); var u5 = tex.GetPixels32();
                        RenderSettings.fog = fo4;
                        lightRows.Add($"  {v.no}: 霧なしで {string.Join("・", hsh)}({hid.Count} 個)を隠す → 平均 {u5.Average(c => (double)L(c)):0.0} マス {string.Join(" ", Cells12(u5, SW, SH).Select(x => x.ToString("0")))}");
                        SideBySide(rp, u5, Path.Combine(OutDir, $"{v.no}_{floor}_幕なし.jpg"));
                        foreach (var h in hid) h.enabled = true;
                        bool fo5 = RenderSettings.fog; RenderSettings.fog = false;
                        cam.Render(); grab(); var u6 = tex.GetPixels32();
                        lightRows.Add($"  {v.no}: 霧を切る → 平均 {u6.Average(c => (double)L(c)):0.0} マス {string.Join(" ", Cells12(u6, SW, SH).Select(x => x.ToString("0")))}");
                        RenderSettings.fog = fo5;
                        // r34(2026-12-14): 映り込みを切る試し(SPACEHOTEL_NOENV=1)。03 天球儀の輪が Unity で青く光り、真ん中のマスの青が見本より +27〜+45。
                        //   金属の輪は既定の映り込み(Builder の SpaceHotelEnv = 見本の scene.environment を写した物)を映すので、Unity と見本の両方で映り込みを切って
                        //   差が消えるかを見る(見本側は tools/export/light_contrib.js の「映り込みなし」)。Unity の自作の映り込みは mip をぼかし直していない見当
                        if (Environment.GetEnvironmentVariable("SPACEHOTEL_NOENV") == "1")
                        {
                            lightRows.Add($"  {v.no}: そのまま(霧あり)の青のマス {string.Join(" ", Cells12B(up, SW, SH).Select(x => x.ToString("0")))}");
                            float ri = RenderSettings.reflectionIntensity; RenderSettings.reflectionIntensity = 0; DynamicGI.UpdateEnvironment();
                            cam.Render(); grab(); var u7 = tex.GetPixels32();
                            RenderSettings.reflectionIntensity = ri; DynamicGI.UpdateEnvironment();
                            lightRows.Add($"  {v.no}: 映り込みを切る(霧あり) → 平均 {u7.Average(c => (double)L(c)):0.0} マス {string.Join(" ", Cells12(u7, SW, SH).Select(x => x.ToString("0")))} / 青のマス {string.Join(" ", Cells12B(u7, SW, SH).Select(x => x.ToString("0")))}");
                            SideBySide(rp, u7, Path.Combine(OutDir, $"{v.no}_{floor}_映り込みなし.jpg"));
                        }
                    }
                    // 霧の試し(SPACEHOTEL_FOGTEST=1): 2F〜7F の場所で、霧だけ切ってもう一度撮る(見本は 2F〜 で霧 0。Unity の霧は全体に1つなので、全体で切るかを決めるため)
                    if (rp != null && FOGTEST && floor != "1F")
                    {
                        bool fo = RenderSettings.fog; RenderSettings.fog = false; var tf = DateTime.Now;
                        cam.Render(); grab();
                        var up3 = tex.GetPixels32(); var c3 = Compare4(up3, rp, Edge(up3, SW, SH));
                        fogRows.Add((v.no, floor, s.c4, c3, (DateTime.Now - tf).TotalSeconds));
                        SideBySide(rp, up3, Path.Combine(OutDir, $"{v.no}_{floor}_霧なし.jpg"));
                        RenderSettings.fog = fo;
                    }
                }
            }
            finally
            {
                Shader.SetGlobalFloat("_SHFixT", 0f);
                RenderTexture.active = null; UnityEngine.Object.DestroyImmediate(go); UnityEngine.Object.DestroyImmediate(rt); UnityEngine.Object.DestroyImmediate(tex); if (ftex != null) UnityEngine.Object.DestroyImmediate(ftex);
            }

            // 偶然の高さ: Unity の画と別の場所の見本(輪郭)の相関の平均
            var refEdges = new Dictionary<string, float[]>();
            foreach (var s in shots.Where(x => x.hasRef))
            {
                var f = FindRef(refDir, s.no); var t = new Texture2D(2, 2, TextureFormat.RGB24, false);
                if (ImageConversion.LoadImage(t, File.ReadAllBytes(f))) refEdges[s.no] = Edge(t.GetPixels32(), SW, SH);
                UnityEngine.Object.DestroyImmediate(t);
            }
            double chanceSum = 0; int chanceN = 0;
            foreach (var s in shots) foreach (var kv in refEdges) if (kv.Key != s.no) { chanceSum += Corr(s.edge, kv.Value); chanceN++; }
            double chance = chanceN > 0 ? chanceSum / chanceN : double.NaN;

            r.AppendLine($"偶然の高さ(別の場所の見本との輪郭の相関の平均): {chance:0.000}");
            r.AppendLine("場所ごと(輪郭・明暗は 1 が見本と同じ。色は 平均RGB 明るさ10/50/90%):");
            foreach (var g in shots.GroupBy(x => x.floor).OrderBy(x => x.Key))
            {
                var wr = g.Where(x => x.hasRef).ToList();
                r.AppendLine($"[{g.Key}] 輪郭の平均 {(wr.Count > 0 ? wr.Average(x => x.edgeR).ToString("0.000") : "見本なし")}・明暗の平均 {(wr.Count > 0 ? wr.Average(x => x.lumR).ToString("0.000") : "-")}({wr.Count}/{g.Count()} か所に見本)");
                foreach (var s in g)
                    r.AppendLine($"  {s.no} {s.name}: 輪郭 {(s.hasRef ? s.edgeR.ToString("0.000") : "-")}・明暗 {(s.hasRef ? s.lumR.ToString("0.000") : "-")} / 見本 {(s.hasRef ? s.rStat : "なし")} / Unity {s.uStat} / {s.sec:0.0} 秒");
            }
            r.AppendLine("4項目の表(形=輪郭の相関[1 が同じ]・色=4×3 マスの平均RGBの差[0 が同じ]・明るさ=平均の明るさの差 Unity−見本[0 が同じ]・物=輪郭が一番合うずれ(画素)と輪郭の量が2倍以上違うマス[0/32 が同じ]):");
            r.AppendLine("| 場所 | 階 | 名前 | 形 | 色 | 明るさ | 物 |");
            foreach (var s in shots.OrderBy(x => x.no))
                r.AppendLine(s.hasRef
                    ? $"| {s.no} | {s.floor} | {s.name} | 形 {s.edgeR:0.000} | 色 {s.c4.color:0.0} | 明るさ {s.c4.lum:+0.0;-0.0;0.0} | 物 ずれ({s.c4.dx},{s.c4.dy})・違うマス {s.c4.cells}/32 |"
                    : $"| {s.no} | {s.floor} | {s.name} | 形 見本なし | 色 見本なし | 明るさ 見本なし | 物 見本なし |");
            // 2026-12-15 [道具] 指示 20261215125900089「品質下げずに軽量化してほしい」: 場所ごとの重さ(カメラに入る形・三角形・光の描き足し)
            if (shots.Count > 0) { r.Append(WeightTable(shots)); }
            if (lightRows.Count > 0) { r.AppendLine("光の試し(近い光を1つずつ消す):"); foreach (var l in lightRows) r.AppendLine(l); }
            if (fogRows.Count > 0)
            {
                r.AppendLine("霧の試し(2F〜7F、今 → 霧なし。色・明るさは 0 が見本と同じ):");
                foreach (var f in fogRows) r.AppendLine($"  {f.no} {f.floor}: 色 {f.on.color:0.0} → {f.off.color:0.0}・明るさ {f.on.lum:+0.0;-0.0;0.0} → {f.off.lum:+0.0;-0.0;0.0}・{f.sec:0.0} 秒");
                r.AppendLine($"  平均: 色 {fogRows.Average(x => x.on.color):0.0} → {fogRows.Average(x => x.off.color):0.0}・明るさ {fogRows.Average(x => x.on.lum):+0.0;-0.0} → {fogRows.Average(x => x.off.lum):+0.0;-0.0}");
            }
            if (bloomRows.Any(x => x.set != "今"))
            {
                r.AppendLine("にじみの組ごと(見本のある場所の平均。輪郭・明暗は大きいほど、色の差・明るさの差は小さいほど見本に近い):");
                foreach (var g in bloomRows.GroupBy(x => x.set))
                    r.AppendLine($"  {g.Key}: 明暗 {g.Average(x => x.lumR):0.000}・輪郭 {g.Average(x => x.edgeR):0.000}・平均の色の差(R+G+B) {g.Average(x => x.dRgb):0.0}・明るさの中央値の差 {g.Average(x => x.dMed):0.0}・{g.Count()} 枚・1枚 {g.Average(x => x.sec):0.0} 秒");
                r.AppendLine("  場所ごと(組: 明暗/色の差/中央値の差): ");
                foreach (var g in bloomRows.GroupBy(x => x.no))
                    r.AppendLine($"    {g.Key}: " + string.Join("  ", g.Select(x => $"{x.set} {x.lumR:0.00}/{x.dRgb:0}/{x.dMed:0}")));
            }
            if (bloom4.Count > 0)
            {
                // CLAUDE.md: 比べは4項目(形・色・明るさ・物)。にじみの組ごとにも同じ4項目を出す(「今」は上の4項目の表)
                r.AppendLine("にじみの組ごとの4項目(式は上の4項目の表と同じ):");
                r.AppendLine("| 組 | 場所 | 階 | 形 | 色 | 明るさ | 物 |");
                foreach (var x in bloom4.OrderBy(x => x.no).ThenBy(x => x.set))
                    r.AppendLine($"| {x.set} | {x.no} | {x.floor} | 形 {x.edgeR:0.000} | 色 {x.c4.color:0.0} | 明るさ {x.c4.lum:+0.0;-0.0;0.0} | 物 ずれ({x.c4.dx},{x.c4.dy})・違うマス {x.c4.cells}/32 |");
                foreach (var g in bloom4.GroupBy(x => x.set))
                    r.AppendLine($"  {g.Key} の平均: 形 {g.Average(x => x.edgeR):0.000}・色 {g.Average(x => x.c4.color):0.0}・明るさ {g.Average(x => x.c4.lum):+0.0;-0.0;0.0}・違うマス {g.Average(x => x.c4.cells):0.0}");
            }
            if (Environment.GetEnvironmentVariable("SPACEHOTEL_WALK") == "1") WalkFloors(r, refDir);
            r.AppendLine($"合計: {(DateTime.Now - t0).TotalSeconds:0.0} 秒(撮る {shots.Sum(x => x.sec):0.0} 秒・{shots.Count} 枚)");
            Write(r);
        }

        // 上の階の直しの試し(SPACEHOTEL_UPPERFIX=1)。見本 script.js 1687 行: カメラの高さが 11 未満(1F)だけ霧 .016・色の仕上げ .88(ロビー)、
        // 11 以上(2F〜)は霧 0・仕上げ 1。Builder は 1F の値(霧 S.fogD・LUT に ×.88)を全部の階に使っている。
        // 試しでは撮る間だけ霧を切り、LUT の値を ÷.88 にした写しに替える(Builder の MakeLut は最後に ×.88 だけなので、割れば仕上げ 1 の表になる)
        static readonly List<string> lightRows = new List<string>();
        // 自作シェーダーの時刻(見本の画を撮った時刻、make_site.py の window.__T=10)。SPACEHOTEL_FIXT で変えられる。0 なら止めない
        static float FIXT { get { float t; return float.TryParse(Environment.GetEnvironmentVariable("SPACEHOTEL_FIXT") ?? "", System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out t) ? t : 10f; } }
        static bool BLOOMFOG0 => Environment.GetEnvironmentVariable("SPACEHOTEL_BLOOMFOG") == "0";
        static bool FOGTEST => Environment.GetEnvironmentVariable("SPACEHOTEL_FOGTEST") == "1";
        static readonly List<(string no, string floor, C4 on, C4 off, double sec)> fogRows = new List<(string no, string floor, C4 on, C4 off, double sec)>();
        static bool UPPERFIX => Environment.GetEnvironmentVariable("SPACEHOTEL_UPPERFIX") == "1";
        static bool fogOld; static Texture lutOld; static Texture3D lutUp;
#if UNITY_POST_PROCESSING_STACK_V2
        static UnityEngine.Rendering.PostProcessing.ColorGrading cgS;
        static bool UpperApply()
        {
            fogOld = RenderSettings.fog; RenderSettings.fog = false;
            var vol = UnityEngine.Object.FindObjectsByType<UnityEngine.Rendering.PostProcessing.PostProcessVolume>(FindObjectsSortMode.None).FirstOrDefault(v => v.isGlobal);
            cgS = null;
            if (vol != null && vol.sharedProfile != null && vol.sharedProfile.TryGetSettings(out cgS) && cgS.externalLut.value is Texture3D src)
            {
                if (lutUp == null)
                {
                    var px = src.GetPixels();
                    for (int i = 0; i < px.Length; i++) px[i] = new Color(Mathf.Clamp01(px[i].r / .88f), Mathf.Clamp01(px[i].g / .88f), Mathf.Clamp01(px[i].b / .88f), px[i].a);
                    lutUp = new Texture3D(src.width, src.height, src.depth, src.format, false) { wrapMode = src.wrapMode, filterMode = src.filterMode };
                    lutUp.SetPixels(px); lutUp.Apply();
                }
                lutOld = cgS.externalLut.value; cgS.externalLut.Override(lutUp);
            }
            return true;
        }
        static void UpperRestore() { RenderSettings.fog = fogOld; if (cgS != null && lutOld != null) cgS.externalLut.Override(lutOld); }
#else
        static bool UpperApply() { fogOld = RenderSettings.fog; RenderSettings.fog = false; return true; }
        static void UpperRestore() { RenderSettings.fog = fogOld; }
#endif

        // ================= 2F〜7F の後処理(場所ごとの PostProcessVolume) =================
        // 見本 script.js 1687 行: カメラの高さが 11 以上なら色の仕上げ 1(1F のロビーは .88)・霧 0(1F は .016)。
        // cluster でも場所ごとの後処理が効く(https://zenn.dev/kanonji/articles/2a3eba20dbd40e: Is Global を切り、Box Collider を Is Trigger)。
        // 霧は Unity では全体に1つ(RenderSettings)なので、ここでは触らない(色のスレッドと相談)。
        // 箱: 高さ 11〜80(見本の判定 y≥11 から、屋根 56 より上まで)、横は見本の建物より広い 400×400。混ぜ幅 1(見本は dt×3 でなじませる)
        public const string UPPER_NAME = "PostProcess_2F上";
        // にじみ: 値の出どころ = docs/debug/floors/2026-12-13-359fbe5-r5/floors_report.txt(2F〜7F の 11 か所、上の階の直しあり)で
        //   一番見本に近かった t5同(広がり 10・強さ 4.5・しきい値 線形 .5): 平均の色の差 50.7→21.7、明暗の相関 .886→.908
        //   (しきい値を下げる訳: 見本 UnrealBloomPass はしきい値 .78 を超えた画素を丸ごと残し、PPv2 は .78 を引いた分だけ残すため)
        //   → 2026-12-14 r12・r13 で変えた: PPv2 の強さは 2^(intensity/10)−1(Bloom.cs 212 行 https://github.com/Unity-Technologies/PostProcessing/blob/v2/PostProcessing/Runtime/Effects/Bloom.cs)で
        //   4.5 は 0.37 倍しか無く、4F 04 の灯りのまわりがにじまなかった。強さ 17(3.2 倍)・しきい値 .78(見本 script.js 1574 行と同じ)が4項目で一番近い:
        //   docs/debug/floors/2026-12-13-63a371c-r14 の 6 か所(03・04・13・14・17・25)の色の差の平均 18.2→15.8、04 は 31.2→15.3・明るさ −25.7→−3.9
        //   → 2026-12-14 r19 で直した: r12〜r18 は撮る的が ARGB32 で明るさが 1 で切れていた(色のスレッドの v45 r34 で判明)。16bit の的では 17/.78 は明るすぎ
        //   (6 か所の色の差の平均 31.0)。色のスレッドの v44 の組(しきい値 .82・ひざ 0・強さ 7・広がり 10)が一番近い: 平均 12.5(docs/debug/floors/2026-12-14-a04dba2-r19)。
        //   ひざは全体の後処理(.1)を引き継がないよう、ここで 0 を上書きする
        //   → r20(docs/debug/floors/2026-12-14-c08e733-r20、2F〜7F 17 か所): 強さ 7 の平均の色の差 9.2・明るさ −6.1、8 は 8.5・−4.3、9 は 8.3・−2.4 → 9 にした
        //   → r31(docs/debug/floors/2026-12-14-75b8b63-r31、仕上げ 1 の色の表・新しい見本・霧あり): 6 = 色 7.6・明るさ −4.3、7 = 7.5・−2.2、8 = 8.2・−0.1、9(r30)= 9.6・+2.2 → 7 にした
        public static float UpBloomIntensity = 5.2f,   // 2026-12-14 霧なしに決めたので 7→5(2F〜7F の r30 6359b97 F5)。v65 [色]: 建物全体で1つ(1F と同じ 5.2、SpaceHotelBuilder の Bloom の頭に理由)
             UpBloomThreshold = .82f, UpBloomDiffusion = 10f, UpBloomKnee = 0f;
        public static string UpperStamp() => $"{UpBloomIntensity}_{UpBloomThreshold}_{UpBloomDiffusion}_{UpBloomKnee}_v5";
        public static void BuildUpperPost(Transform root)
        {
#if UNITY_POST_PROCESSING_STACK_V2
            foreach (var c in root.GetComponentsInChildren<Transform>(true).Where(x => x.name.StartsWith(UPPER_NAME)).ToList()) UnityEngine.Object.DestroyImmediate(c.gameObject);
            var gvol = root.GetComponentsInChildren<UnityEngine.Rendering.PostProcessing.PostProcessVolume>(true).FirstOrDefault(v => v.isGlobal);
            if (gvol == null || gvol.sharedProfile == null) { Debug.LogWarning("[宇宙ホテル] 全体の後処理が無いので 2F〜 の後処理は作りません"); return; }
            var go = new GameObject($"{UPPER_NAME}_{UpperStamp()}"); go.transform.SetParent(root, false);
            go.layer = gvol.gameObject.layer;
            go.transform.localPosition = new Vector3(0, (11 + 80) / 2f, 0);
            var box = go.AddComponent<BoxCollider>(); box.isTrigger = true; box.size = new Vector3(400, 80 - 11, 400);
            var vol = go.AddComponent<UnityEngine.Rendering.PostProcessing.PostProcessVolume>();
            vol.isGlobal = false; vol.priority = 1; vol.blendDistance = 1; vol.weight = 1;
            var prof = ScriptableObject.CreateInstance<UnityEngine.Rendering.PostProcessing.PostProcessProfile>();
            // r30(2026-12-14): 前は全体の色の表(仕上げ .88)を .88 で割っていたが、.88 は仕上げの途中(pow 1.4 の前)に掛かるので割っても仕上げ 1 にならない
            //   (色のスレッドの見当: 線形で 1.31〜1.49 倍のところ 1.14 倍で暗め)。色のスレッドの v54(97d709f)と同じく SpaceHotelBuilder.MakeLut(1) で作る(1F の表は変えない)
            {
                var lut = SpaceHotelBuilder.MakeLut(1f); lut.name = "UpperGradeLut";
                AssetDatabase.CreateAsset(lut, "Assets/SpaceHotel/Built/UpperGradeLut.asset");
                var cg = prof.AddSettings<UnityEngine.Rendering.PostProcessing.ColorGrading>();
                cg.gradingMode.Override(UnityEngine.Rendering.PostProcessing.GradingMode.External); cg.externalLut.Override(lut);
            }
            if (!float.IsNaN(UpBloomIntensity))
            {
                var b = prof.AddSettings<UnityEngine.Rendering.PostProcessing.Bloom>();
                b.intensity.Override(UpBloomIntensity); b.threshold.Override(Mathf.LinearToGammaSpace(UpBloomThreshold)); b.diffusion.Override(UpBloomDiffusion); b.softKnee.Override(UpBloomKnee);
            }
            AssetDatabase.CreateAsset(prof, "Assets/SpaceHotel/Built/UpperPost.asset");
            foreach (var st in prof.settings) { st.hideFlags = HideFlags.HideInInspector | HideFlags.HideInHierarchy; AssetDatabase.AddObjectToAsset(st, prof); }
            AssetDatabase.SaveAssets();
            vol.sharedProfile = prof;
#endif
        }

        // ================= 各階の歩ける床(当たり判定)の確かめ(SPACEHOTEL_WALK=1) =================
        // 見本の歩ける床の高さ(tools/export/walk_heights.js が見本の heights(x,z) をそのまま呼んで書き出した docs/ref/extra/walk_heights.json)の
        // 点ごとに、Unity で床の高さ+1m から下へ光線を飛ばし、当たり判定に 0.3m 以内で当たるかを見る。
        // 歩きの座標 → Unity: (x×1.3, 高さ, −z×1.3)(撮る場所と同じ置き方)。階は 目の高さ = 床+1.7 で FloorOf。
        [Serializable] class WalkPt { public float x, z; public float[] h; }
        [Serializable] class WalkData { public float step; public WalkPt[] pts; }
        static void WalkFloors(StringBuilder r, string refDir)
        {
            var f = Path.Combine(refDir, "extra", "walk_heights.json");
            if (!File.Exists(f)) { r.AppendLine("歩ける床: 見本の高さ(docs/ref/extra/walk_heights.json)が無い(飛ばした)"); return; }
            var data = JsonUtility.FromJson<WalkData>(File.ReadAllText(f));
            Physics.SyncTransforms();
            var rows = new Dictionary<string, int[]>(); var bad = new Dictionary<string, List<string>>();
            // r33(2026-12-14): 合わない点の近く(横 1.5m・床の高さ ±1m)の形を書き出す。乗り場のふち・7F の小物で、当たり判定が無いのか、見本の歩ける範囲が形より広いのかを分けるため
            var detail = new List<string>(); var rends = UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None);
            Func<Vector3, float, string, string> Near = (q, hh, what) =>
            {
                var near = rends.Where(x => { var b = x.bounds; var c = b.ClosestPoint(new Vector3(q.x, hh, q.z)); return Vector2.Distance(new Vector2(c.x, c.z), new Vector2(q.x, q.z)) < 1.5f && Math.Abs(c.y - hh) < 1f; })
                    .Take(6).Select(x => $"{x.name}[{(x.GetComponent<Collider>() != null ? "当たり判定あり" : "なし")}・{(x.sharedMaterial != null ? x.sharedMaterial.shader.name : "-")}・範囲 x{x.bounds.min.x:0.0}〜{x.bounds.max.x:0.0} y{x.bounds.min.y:0.00}〜{x.bounds.max.y:0.00} z{-x.bounds.max.z:0.0}〜{-x.bounds.min.z:0.0}]");
                return $"    点 Unity ({q.x:0.00},{hh:0.0},{-q.z:0.00}・見本の向きの z) {what} / 近くの形: {string.Join(" ", near)}";
            };
            foreach (var p in data.pts) foreach (var h in p.h)
            {
                string fl = FloorOf(h + 1.7f);
                if (!rows.ContainsKey(fl)) { rows[fl] = new int[3]; bad[fl] = new List<string>(); }
                var from = new Vector3(p.x * HK, h + 1f, -p.z * HK);
                if (!Physics.Raycast(from, Vector3.down, out var hit, 2f)) { rows[fl][1]++; if (bad[fl].Count < 12) bad[fl].Add($"({p.x:0},{p.z:0},{h:0.0})無"); if (detail.Count < 40) detail.Add(Near(from, h, "無")); continue; }
                if (Math.Abs(hit.point.y - h) > .3f) { rows[fl][2]++; if (bad[fl].Count < 12) bad[fl].Add($"({p.x:0},{p.z:0},{h:0.0})→{hit.point.y:0.0}"); if (detail.Count < 40) detail.Add(Near(from, h, $"当たった物 {hit.collider.name} 高さ {hit.point.y:0.00}")); continue; }
                rows[fl][0]++;
            }
            r.AppendLine("歩ける床(見本の歩ける点で Unity の当たり判定を下へ調べた。合う=床の高さ±0.3m に当たる):");
            if (detail.Count > 0) { r.AppendLine("  合わない点の近くの形(r33):"); foreach (var d in detail) r.AppendLine(d); }
            foreach (var kv in rows.OrderBy(x => x.Key))
            {
                int n = kv.Value.Sum();
                r.AppendLine($"  {kv.Key}: {n} 点・合う {kv.Value[0]}({100.0 * kv.Value[0] / Math.Max(1, n):0.0}%)・当たり判定が無い {kv.Value[1]}・高さ違い {kv.Value[2]}" + (bad[kv.Key].Count > 0 ? " 例 " + string.Join(" ", bad[kv.Key]) : ""));
            }
        }

        // 2026-12-15 [色]: 1 つの階の合わない点を全部、当たった物の名前と範囲つきで書く(受付前の床 (24〜29,−9〜−19) の 15 点が 1m 上の何に当たるかを見るため。Diag の SET walk=1F から呼ぶ)
        internal static string WalkDump(string refDir, string floor)
        {
            var f = Path.Combine(refDir, "extra", "walk_heights.json");
            if (!File.Exists(f)) return "    歩ける床: " + f + " が無い";
            var data = JsonUtility.FromJson<WalkData>(File.ReadAllText(f));
            Physics.SyncTransforms();
            var sb = new StringBuilder(); int ok = 0, n = 0; var names = new Dictionary<string, int>();
            foreach (var p in data.pts) foreach (var h in p.h)
            {
                if (FloorOf(h + 1.7f) != floor) continue; n++;
                var from = new Vector3(p.x * HK, h + 1f, -p.z * HK);
                if (!Physics.Raycast(from, Vector3.down, out var hit, 2f)) { sb.AppendLine($"      ({p.x:0.0},{p.z:0.0},{h:0.0}) 無"); continue; }
                if (Math.Abs(hit.point.y - h) <= .3f) { ok++; continue; }
                var b = hit.collider.bounds; string nm = hit.collider.name;
                names[nm] = names.TryGetValue(nm, out var c) ? c + 1 : 1;
                sb.AppendLine($"      ({p.x:0.0},{p.z:0.0},{h:0.0})→{hit.point.y:0.00} {nm}[{hit.collider.GetType().Name}・範囲 x{b.min.x:0.0}〜{b.max.x:0.0} y{b.min.y:0.00}〜{b.max.y:0.00} z{b.min.z:0.0}〜{b.max.z:0.0}]");
            }
            return $"    歩ける床 {floor}: {n} 点・合う {ok}・当たった物 " + string.Join(" ", names.OrderByDescending(x => x.Value).Select(x => $"{x.Key}×{x.Value}")) + "\n" + sb.ToString().TrimEnd();
        }

        public struct C4 { public double color, lum; public int dx, dy, cells; }
        // 4項目のうち 色・明るさ・物(式は頭の説明)。up・rp は 800×450 の下の行から、eu は Unity の輪郭
        static C4 Compare4(Color32[] up, Color32[] rp, float[] eu)
        {
            var c = new C4();
            const int CX = 4, CY = 3; int bw = SW / CX, bh = SH / CY; double cs = 0;
            for (int cy = 0; cy < CY; cy++) for (int cx = 0; cx < CX; cx++)
            {
                double ur = 0, ug = 0, ub = 0, rr = 0, rg = 0, rb = 0; int n = 0;
                for (int y = cy * bh; y < (cy + 1) * bh; y++) for (int x = cx * bw; x < (cx + 1) * bw; x++)
                { var a = up[y * SW + x]; var b = rp[y * SW + x]; ur += a.r; ug += a.g; ub += a.b; rr += b.r; rg += b.g; rb += b.b; n++; }
                cs += (Math.Abs(ur - rr) + Math.Abs(ug - rg) + Math.Abs(ub - rb)) / (3.0 * n);
            }
            c.color = cs / (CX * CY);
            double lu = 0, lr = 0; for (int i = 0; i < up.Length; i++) { lu += L(up[i]); lr += L(rp[i]); }
            c.lum = (lu - lr) / up.Length;
            var er = Edge(rp, SW, SH); int w = EW - 2, h = EH - 2; float best = -2; int bx = 0, by = 0;
            for (int dy = -6; dy <= 6; dy++) for (int dx = -6; dx <= 6; dx++)
            {
                double ma = 0, mb = 0; int n = 0;
                for (int y = Math.Max(0, -dy); y < Math.Min(h, h - dy); y++) for (int x = Math.Max(0, -dx); x < Math.Min(w, w - dx); x++) { ma += eu[(y + dy) * w + x + dx]; mb += er[y * w + x]; n++; }
                ma /= n; mb /= n; double sab = 0, saa = 0, sbb = 0;
                for (int y = Math.Max(0, -dy); y < Math.Min(h, h - dy); y++) for (int x = Math.Max(0, -dx); x < Math.Min(w, w - dx); x++) { double da = eu[(y + dy) * w + x + dx] - ma, db = er[y * w + x] - mb; sab += da * db; saa += da * da; sbb += db * db; }
                float cr = saa > 0 && sbb > 0 ? (float)(sab / Math.Sqrt(saa * sbb)) : 0;
                if (cr > best) { best = cr; bx = dx; by = dy; }
            }
            c.dx = bx * SW / EW; c.dy = by * SH / EH;
            const int GX = 8, GY = 4; var gu = new double[GX * GY]; var gr = new double[GX * GY];
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { int k = Math.Min(GY - 1, y * GY / h) * GX + Math.Min(GX - 1, x * GX / w); gu[k] += eu[y * w + x]; gr[k] += er[y * w + x]; }
            double mean = (gu.Sum() + gr.Sum()) / (2.0 * GX * GY);
            for (int k = 0; k < GX * GY; k++) { double hi = Math.Max(gu[k], gr[k]), lo = Math.Min(gu[k], gr[k]); if (hi >= mean && hi > 2 * lo) c.cells++; }
            return c;
        }

        static readonly List<(string set, string no, string floor, float edgeR, C4 c4)> bloom4 = new List<(string set, string no, string floor, float edgeR, C4 c4)>();
        static readonly List<(string set, string no, float edgeR, float lumR, double dRgb, double dMed, double sec)> bloomRows = new List<(string set, string no, float edgeR, float lumR, double dRgb, double dMed, double sec)>();

        // 4×3 マスごとの明るさの平均(上の段から。式は見本側 light_contrib.js と同じ 0.299R+0.587G+0.114B。GetPixels32 は下の行から並ぶ)
        static double[] Cells12(Color32[] p, int w, int h)
        {
            var g = new double[12]; var n = new int[12];
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++)
                {
                    var c = p[y * w + x]; int j = (2 - Math.Min(2, y * 3 / h)) * 4 + Math.Min(3, x * 4 / w);
                    g[j] += .299 * c.r + .587 * c.g + .114 * c.b; n[j]++;
                }
            for (int j = 0; j < 12; j++) g[j] /= Math.Max(1, n[j]);
            return g;
        }

        // 4×3 マスごとの青の平均(r34、03 の輪の青みを見るため。並びは Cells12 と同じ)
        static double[] Cells12B(Color32[] p, int w, int h)
        {
            var g = new double[12]; var n = new int[12];
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++)
                {
                    var c = p[y * w + x]; int j = (2 - Math.Min(2, y * 3 / h)) * 4 + Math.Min(3, x * 4 / w);
                    g[j] += c.b; n[j]++;
                }
            for (int j = 0; j < 12; j++) g[j] /= Math.Max(1, n[j]);
            return g;
        }

        // 平均の R,G,B と明るさの中央値
        static double[] Num(Color32[] p)
        {
            double r = 0, g = 0, b = 0; var l = new float[p.Length];
            for (int i = 0; i < p.Length; i++) { r += p[i].r; g += p[i].g; b += p[i].b; l[i] = L(p[i]); }
            Array.Sort(l); int n = p.Length;
            return new[] { r / n, g / n, b / n, (double)l[n / 2] };
        }

#if UNITY_POST_PROCESSING_STACK_V2
        static UnityEngine.Rendering.PostProcessing.Bloom bloomS; static float[] bloomOld; static bool[] bloomOn;
        // upper=true(2F〜): 2F〜 の場所ごとの後処理(BuildUpperPost)の Bloom を変える。そこが優先(priority 1)なので、全体の方を変えても 2F〜 の画は変わらない
        // (r11 までの 2F〜 のにじみの試しは、場所ごとの後処理を入れた r6 以降は全体の方を変えていた。r6 以降にじみの試しは回していない)
        static bool BloomApply(float diff, float inten, float thrLin, float knee, bool upper)
        {
            var vols = UnityEngine.Object.FindObjectsByType<UnityEngine.Rendering.PostProcessing.PostProcessVolume>(FindObjectsSortMode.None);
            var vol = upper ? vols.FirstOrDefault(v => !v.isGlobal && v.name.StartsWith("PostProcess_2F上")) ?? vols.FirstOrDefault(v => v.isGlobal) : vols.FirstOrDefault(v => v.isGlobal);
            bloomS = null; if (vol == null || vol.sharedProfile == null || !vol.sharedProfile.TryGetSettings(out bloomS)) return false;
            bloomOld = new[] { bloomS.diffusion.value, bloomS.intensity.value, bloomS.threshold.value, bloomS.softKnee.value };
            bloomOn = new[] { bloomS.diffusion.overrideState, bloomS.intensity.overrideState, bloomS.threshold.overrideState, bloomS.softKnee.overrideState };   // 戻す時に上書きの有無も戻す(場所ごとの方は softKnee を上書きしていない)
            bloomS.diffusion.Override(diff); bloomS.intensity.Override(inten); bloomS.threshold.Override(Mathf.LinearToGammaSpace(thrLin)); bloomS.softKnee.Override(knee);
            return true;
        }
        static void BloomRestore()
        {
            if (bloomS == null || bloomOld == null) return;
            bloomS.diffusion.Override(bloomOld[0]); bloomS.intensity.Override(bloomOld[1]); bloomS.threshold.Override(bloomOld[2]); bloomS.softKnee.Override(bloomOld[3]);
            if (bloomOn != null) { bloomS.diffusion.overrideState = bloomOn[0]; bloomS.intensity.overrideState = bloomOn[1]; bloomS.threshold.overrideState = bloomOn[2]; bloomS.softKnee.overrideState = bloomOn[3]; }
        }
#else
        static bool BloomApply(float diff, float inten, float thrLin, float knee, bool upper) => false;
        static void BloomRestore() { }
#endif

        static void Write(StringBuilder r)
        {
            Directory.CreateDirectory(OutDir);
            File.WriteAllText(Path.Combine(OutDir, "floors_report.txt"), r.ToString(), Encoding.UTF8);
            Debug.Log(r.ToString());
        }

        static string Env(string k) { var v = Environment.GetEnvironmentVariable(k); return string.IsNullOrEmpty(v) ? "-" : v; }
        static string Short(string h) => h == "" ? "(無い)" : h.Substring(0, Math.Min(8, h.Length));

        static string FindRef(string refDir, string no)
        {
            foreach (var d in new[] { refDir, Path.Combine(refDir, "extra") })
                if (Directory.Exists(d))
                {
                    var f = Directory.GetFiles(d, no + "_*.jpg").OrderBy(x => x).FirstOrDefault();
                    if (f != null) return f;
                }
            return null;
        }

        static float L(Color32 c) => .2126f * c.r + .7152f * c.g + .0722f * c.b;

        // 箱で縮めた明るさ(log)。行は上から(GetPixels32 は下の行からなので上下を返す)
        static float[] Small(Color32[] p, int w, int h, int ow, int oh)
        {
            var o = new float[ow * oh]; int bx = w / ow, by = h / oh;
            for (int y = 0; y < oh; y++)
                for (int x = 0; x < ow; x++)
                {
                    double s = 0;
                    for (int j = 0; j < by; j++) { int row = h - 1 - (y * by + j); for (int i = 0; i < bx; i++) s += L(p[row * w + x * bx + i]); }
                    o[y * ow + x] = (float)Math.Log(1 + s / (bx * by));
                }
            return o;
        }

        static float[] Edge(Color32[] p, int w, int h)
        {
            var a = Small(p, w, h, EW, EH); var e = new float[(EW - 2) * (EH - 2)];
            for (int y = 1; y < EH - 1; y++)
                for (int x = 1; x < EW - 1; x++)
                {
                    float gx = a[(y - 1) * EW + x + 1] + 2 * a[y * EW + x + 1] + a[(y + 1) * EW + x + 1] - a[(y - 1) * EW + x - 1] - 2 * a[y * EW + x - 1] - a[(y + 1) * EW + x - 1];
                    float gy = a[(y + 1) * EW + x - 1] + 2 * a[(y + 1) * EW + x] + a[(y + 1) * EW + x + 1] - a[(y - 1) * EW + x - 1] - 2 * a[(y - 1) * EW + x] - a[(y - 1) * EW + x + 1];
                    e[(y - 1) * (EW - 2) + x - 1] = Mathf.Sqrt(gx * gx + gy * gy);
                }
            return e;
        }

        static float Corr(float[] a, float[] b)
        {
            int n = Math.Min(a.Length, b.Length); double ma = 0, mb = 0;
            for (int i = 0; i < n; i++) { ma += a[i]; mb += b[i]; }
            ma /= n; mb /= n; double sab = 0, saa = 0, sbb = 0;
            for (int i = 0; i < n; i++) { double da = a[i] - ma, db = b[i] - mb; sab += da * db; saa += da * da; sbb += db * db; }
            return saa > 0 && sbb > 0 ? (float)(sab / Math.Sqrt(saa * sbb)) : 0;
        }

        static string Stats(Color32[] p)
        {
            double r = 0, g = 0, b = 0; var l = new float[p.Length];
            for (int i = 0; i < p.Length; i++) { r += p[i].r; g += p[i].g; b += p[i].b; l[i] = L(p[i]); }
            Array.Sort(l); int n = p.Length;
            return $"RGB[{r / n:0},{g / n:0},{b / n:0}] {l[n / 10]:0}/{l[n / 2]:0}/{l[n * 9 / 10]:0}";
        }

        // 左に見本、右に Unity(それぞれ 640×360 に縮める)。見本が無ければ左は黒
        const int HW = 640, HH = 360;
        static void SideBySide(Color32[] refP, Color32[] uni, string path)
        {
            var o = new Color[HW * 2 * HH];
            for (int y = 0; y < HH; y++)
                for (int x = 0; x < HW; x++)
                {
                    int sx = x * SW / HW, sy = y * SH / HH, si = sy * SW + sx;   // 下の行から(GetPixels32 と SetPixels は同じ向き)
                    o[y * HW * 2 + HW + x] = uni[si];
                    o[y * HW * 2 + x] = refP != null ? (Color)refP[si] : Color.black;
                }
            var t = new Texture2D(HW * 2, HH, TextureFormat.RGB24, false);
            t.SetPixels(o); t.Apply();
            File.WriteAllBytes(path, t.EncodeToJPG(80));
            UnityEngine.Object.DestroyImmediate(t);
        }
    }
}
