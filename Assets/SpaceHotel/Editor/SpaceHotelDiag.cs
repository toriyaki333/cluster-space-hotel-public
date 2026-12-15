// 宇宙ホテル 1F の短い試し。メニュー「宇宙ホテル → 短い試し」。
// 2026-12-13 v11: v10 の「暗い・暖色が弱い」の原因を1つずつ外して測るため(当てずっぽうで直さない)。
// シーンは作り直さない(できているシーンをそのまま使う)。800×450 で撮り、明るさの数字を diag_report.txt に書く。
// v13: 見本の 05 は旧い位置で撮られていたので、その位置(05旧)と位置の変わらない 04 で撮る。ほかに画像・形の大きさも書く。
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;   // v23: ReflectionProbeBlendInfo はこの名前空間(スタブが違う所に置いていて、Muse の所でコンパイルが止まった)

namespace SpaceHotel
{
    public static class SpaceHotelDiag
    {
        const float HK = 1.3f;
        // v16 準備: SPACEHOTEL_SIZE=400x225 のように撮る大きさを変えられる(数字を見るだけなら小さくてよい。既定 800×450)
        static readonly int SW = SizeEnv(0, 800), SH = SizeEnv(1, 450);
        static int SizeEnv(int i, int d) { var v = (Environment.GetEnvironmentVariable("SPACEHOTEL_SIZE") ?? "").Split('x'); int n; return v.Length == 2 && int.TryParse(v[i], out n) && n > 0 ? n : d; }   // 数字を比べるだけなので小さく(v10 で 1600×900 でも 1枚の時間は約28%しか減らなかった)

        static readonly (string name, float x, float y, float z, float yaw, float pitch)[] Views =
        {
            ("05_1F売店", 3, 1.8f, -5.5f, -.73f, -.02f),
            ("06_1F青のラウンジ", -18.3f, 1.6f, 14.3f, 2.23f, -.18f),
            ("18_入口の廊下", 0, 1.7f, -30.6f, 0, .02f),
        };

        // v13: 色を比べる場所。見本の 05 の画は旧い位置(history/v32pre_local.js の 1F 売店)で撮られていたので、その位置で撮る。
        // 04 受付は位置が変わっていない。info は「撮る物の既定|見本の数字」。見本の数字は screenshots を 800×450 に縮め、下の Stats と同じ数え方で出した物
        static readonly (string name, float x, float y, float z, float yaw, float pitch, string info)[] ShotViews =
        {
            ("05旧", 8.6f, 1.7f, -12.4f, -.25f, .16f, "ASXY|見本 RGB[26,35,70] 明るさ10/50/90%=3/19/94 暗45% 暖3.2% 青37% 光1.1%"),
            // 2026-12-13: 見本は撮り直した今の版(docs/ref/11_1F受付.jpg、ボタン「1F 受付」と同じ場所)
            ("04", 15.4f, 1.7f, -7.2f, -1.134f, .06f, "A|見本 RGB[25,51,95] 明るさ10/50/90%=3/17/160 暗49% 暖0.1% 青52% 光2.3%"),
            // v36: 床の箱の撮る点を 04 に合わせたので、ほかの 1F の床が崩れていないかを見る場所(位置は SpaceHotelFloors の 10・12 = 見本 script.js 1615〜1616 行、
            // 見本の数字は docs/ref/10・12 をこのファイルの StatsRect と同じ数え方で数えた物。04 の数え方で docs/ref/11 を数えると上の 04 の数字と同じになるのを確かめた)
            ("10", -18.3f, 1.6f, 14.3f, 2.23f, -.18f, "A|見本 RGB[4,6,31] 明るさ10/50/90%=1/2/13 暗92% 暖0.1% 青11% 光0.2%"),
            ("12", 3f, 1.8f, -5.5f, -.73f, -.02f, "A|見本 RGB[25,41,96] 明るさ10/50/90%=8/24/99 暗24% 暖1.6% 青70% 光1.7%"),
            // v48: 1F のほかの場所(見本 script.js 1615 行の VIEWS。名前の r の後ろは docs/ref の番号。04=r11・10=r10・12=r12 は上)
            ("r01", 0f, 1.7f, -29f, 3.14159265f, 0.06f, "A|見本 docs/ref/01_ロビー入口から.jpg"),
            ("r02", 0f, 1.7f, -30.6f, 0f, 0.02f, "A|見本 docs/ref/02_入口の廊下.jpg"),
            ("r05", 2f, 1.7f, 9.8f, .2f, -0.08f, "A|見本 docs/ref/05_1F水槽バー.jpg"),
            ("r06", 0f, 1.6f, 3.6f, 0f, 1.2f, "A|見本 docs/ref/06_バーの天井のクラゲ.jpg"),
            ("r07", 0.4f, 1.6f, 3.35f, .08f, 0.12f, "A|見本 docs/ref/07_バーのお酒の棚.jpg"),
            ("r08", 0.3f, 1.5f, 4.75f, .06f, -0.42f, "A|見本 docs/ref/08_バーのケーキと飲み物.jpg"),
            ("r09", 1f, 1.7f, 22.3f, 3.39159265f, -0.42f, "A|見本 docs/ref/09_1F窓ぎわのくぼみ席.jpg"),
            ("r15", 6f, 1.7f, 6f, .78539816f, 1f, "A|見本 docs/ref/15_吹き抜けを見上げる.jpg"),
            ("r16", -3f, 1.7f, 0f, 1.57079633f, 0.32f, "A|見本 docs/ref/16_エレベーター.jpg"),
        };

        static string OutDir => Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "宇宙ホテルSS", "Unity_1F_diag");

        [MenuItem("宇宙ホテル/短い試し")]
        public static void Run()
        {
            Times.Clear();
            // v53: 見本の画と書き出しは動く物の時刻を 10 秒に止めた(tools/export/make_site.py の window.__T)。見本のシェーダーの time も 10 秒にそろえる
            //   (gen_shaders.py の _SHFixT。0 のままなら本番どおり _Time.y)
            Shader.SetGlobalFloat("_SHFixT", 10f);
            // v15: Muse 側の段(取り込み・コピー)と、Unity の読み直し・コンパイル・作る段は tools/muse/run.sh と SpaceHotelTrigger が測って環境変数で渡す
            T("取り込み(git pull)", EnvSec("SPACEHOTEL_T_PULL"), 5);
            T("コピー", EnvSec("SPACEHOTEL_T_COPY"), 3);
            T("読み直し・コンパイル(C# やデータが変わった回だけ)", EnvSec("SPACEHOTEL_T_RELOAD"), 12);
            double tb = EnvSec("SPACEHOTEL_T_BUILD");
            // v14: シーンが無ければ、ここで作ってから撮る(作ったシーンは保存されるので、次からは作る段 約33秒を省ける)
            // v15: batchmode で開くと空のシーンのことがあるので、保存したシーンを開く(作る段 約33秒を省く)
            if (GameObject.Find("SpaceHotel_1F") == null && File.Exists(SpaceHotelBuilder.SCENE_PATH))
            {
                var tos = DateTime.Now; UnityEditor.SceneManagement.EditorSceneManager.OpenScene(SpaceHotelBuilder.SCENE_PATH);
                T("保存したシーンを開く", (DateTime.Now - tos).TotalSeconds, 2.5);
            }
            // v15 直し: 作った物(Assets/SpaceHotel/Built)が消えていると、シーンはあっても材質が抜けた画になる。抜けていれば作り直す
            var root0 = GameObject.Find("SpaceHotel_1F");
            if (root0 != null && root0.GetComponentsInChildren<Renderer>(true).Any(x => x.sharedMaterial == null))
            {
                Debug.Log("[宇宙ホテル] 材質が抜けているので作り直します"); UnityEngine.Object.DestroyImmediate(root0);
            }
            string why = null;
#if UNITY_POST_PROCESSING_STACK_V2
            // v16 直し: 保存したシーンの後処理が空(設定が保存されていなかった版で作った物)なら、止まらずにここで作り直す(Muse が2回目を回さなくてよいように)
            root0 = GameObject.Find("SpaceHotel_1F");
            if (root0 != null && root0.GetComponentsInChildren<UnityEngine.Rendering.PostProcessing.PostProcessVolume>(true).Any(v => v.sharedProfile == null || v.sharedProfile.settings.Any(x => x == null) || v.sharedProfile.settings.Count < 3))
            {
                Debug.Log("[宇宙ホテル] 保存したシーンの後処理が空なので作り直します"); why = "保存したシーンの後処理が空だったので作り直した(次からは開くだけ)"; UnityEngine.Object.DestroyImmediate(root0);
            }
#endif
            if (GameObject.Find("SpaceHotel_1F") == null)
            {
                Debug.Log("[宇宙ホテル] 保存したシーンが無いので作ります");
                var tbs = DateTime.Now; SpaceHotelBuilder.Build(); tb = Math.Max(tb, 0) + (DateTime.Now - tbs).TotalSeconds;
            }
            T(tb > 0 ? "シーンを作る" : "シーンを作る(保存した物を使ったので省いた)", Math.Max(tb, 0), 0);
            if (GameObject.Find("SpaceHotel_1F") == null) { Debug.LogError("[宇宙ホテル] シーンを作れませんでした"); return; }
            Directory.CreateDirectory(OutDir);
            var r = new StringBuilder();
            if (why != null) r.AppendLine(why);
            // v14: 撮る前の確かめ(数秒)。見本の画の版・光の数と種類・材質と模様の数が合わなければ撮らずに止める
            var tc = DateTime.Now;
            bool ok = PreCheck(r);
            T("撮る前の確かめ", (DateTime.Now - tc).TotalSeconds, 2);
            if (!ok)
            {
                File.WriteAllText(Path.Combine(OutDir, "diag_report.txt"), TimeTable() + "\n" + r, Encoding.UTF8);
                Debug.LogError(r.ToString()); return;
            }
            r.AppendLine($"宇宙ホテル 短い試し {DateTime.Now:yyyy-MM-dd HH:mm:ss} 始め");
            var t0 = DateTime.Now;
            Sizes(r); r.AppendLine($"  (大きさを数えた時間: {(DateTime.Now - t0).TotalSeconds:0.0} 秒)");
            { var dp = Environment.GetEnvironmentVariable("SPACEHOTEL_DIAG") ?? ""; if (dp.IndexOf('5') >= 0 || dp.IndexOf('6') >= 0) { var tq = DateTime.Now; PrepOwnSizes(r); T("床の映り込みを縮めた写しを作る(試しだけ)", (DateTime.Now - tq).TotalSeconds, 10); } }
            var t1 = DateTime.Now;
            InFront(r); r.AppendLine($"  (前の物を調べた時間: {(DateTime.Now - t1).TotalSeconds:0.0} 秒)");
            T("大きさ・前の物を数える", (DateTime.Now - t0).TotalSeconds, 1);
            var t2 = DateTime.Now;
            Variants(r); r.AppendLine($"  (撮った物の合計: {(DateTime.Now - t2).TotalSeconds:0.0} 秒)");
            r.AppendLine($"合計: {(DateTime.Now - t0).TotalSeconds:0.0} 秒 / 終わり {DateTime.Now:HH:mm:ss}");
            File.WriteAllText(Path.Combine(OutDir, "diag_report.txt"), TimeTable() + "\n" + r, Encoding.UTF8);
            Debug.Log(r.ToString());
            if (!UnityEngine.Application.isBatchMode) EditorUtility.RevealInFinder(OutDir);
        }

        // ---------- v15: 段ごとの時間 ----------
        // ユーザー 2026-12-13「1分かからんのがベスト」「徹底できてない？」: 毎回、段ごとの実測を目標と並べて diag_report.txt の先頭に書く。
        // 目標の合計は 60 秒(push 10 秒を含む。push は tools/muse/run.sh が測って最後に足す)。超えた段に「←超え」
        static readonly List<(string stage, double sec, double goal)> Times = new List<(string stage, double sec, double goal)>();
        static void T(string stage, double sec, double goal) { Times.Add((stage, sec, goal)); }
        static double EnvSec(string k)
        {
            double v;
            return double.TryParse(Environment.GetEnvironmentVariable(k) ?? "", System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out v) ? v : -1;
        }
        static string TimeTable()
        {
            var s = new StringBuilder();
            s.AppendLine("時間(実測の秒 / 目標。1回の目標は push を含めて合計60秒):");
            double tot = 0, goal = 10;   // goal の 10 は push の分
            foreach (var t in Times)
            {
                goal += t.goal;
                if (t.sec < 0) { s.AppendLine($"  {t.stage}: 測れず / {t.goal:0.#}"); continue; }
                tot += t.sec;
                s.AppendLine($"  {t.stage}: {t.sec:0.0} / {t.goal:0.#}{(t.sec > t.goal + .05 ? "  ←超え" : "")}");
            }
            s.AppendLine($"  push の前までの合計: {tot:0.0} / {goal - 10:0.#}{(tot > goal - 10 ? "  ←超え" : "")}(push は run.sh が最後に足す)");
            s.AppendLine($"  機械: 描く物 {SystemInfo.graphicsDeviceName} / {SystemInfo.graphicsDeviceVersion} / CPU {SystemInfo.processorCount} 個 / LP_NUM_THREADS={Environment.GetEnvironmentVariable("LP_NUM_THREADS") ?? "(なし)"}");
            return s.ToString();
        }

        // ---------- 撮る前の確かめ ----------
        // 2026-12-13 の再発防止: 古い版の見本の画と比べた(05・06)/見本の太陽を入れ忘れた/後処理が効いていない画を撮った(これは Variants の中で確かめる)
        const string DATA = "Assets/SpaceHotel/Data";
        static bool PreCheck(StringBuilder r)
        {
            bool ok = true;
            r.AppendLine("撮る前の確かめ:");
            // ① 見本の画の版: 見本を撮り直した所(SPACEHOTEL_REF_DIR、tools/export/shoot_ref.js の出力)の version.txt と、書き出したデータの版が同じか
            string src = File.Exists(DATA + "/source_version.txt") ? File.ReadAllText(DATA + "/source_version.txt").Trim() : "";
            string refDir = Environment.GetEnvironmentVariable("SPACEHOTEL_REF_DIR") ?? "";
            string refVer = refDir != "" && File.Exists(Path.Combine(refDir, "version.txt")) ? File.ReadAllText(Path.Combine(refDir, "version.txt")).Trim() : "";
            bool vOk = src != "" && refVer == src;
            // v15: 見本の撮り直しがまだ無い時(Muse の機械にブラウザが無い)は止めずに続け、見本との比べは使えないと書く。撮り直しがあって版が違う時だけ止める
            bool noRef = refVer == "";
            r.AppendLine($"  見本の画の版: データ {Short(src)} / 見本の画 {Short(refVer)}({(refDir == "" ? "SPACEHOTEL_REF_DIR が無い" : refDir)}) → {(vOk ? "同じ" : noRef ? "見本の撮り直しがまだ無い(続けるが、見本の数字と比べて色を判断しない)" : "違う(止める)")}");
            ok &= vOk || noRef;
            // ② 光: 書き出したデータの光の種類ごとの数と、シーンの光の数(半球光・環境光は映り込みの部屋が受け持つので数えない)
            string json = Encoding.UTF8.GetString(Ungz(DATA + "/scene.json.gz"));
            var root = GameObject.Find("SpaceHotel_1F");
            var ls = root != null ? root.GetComponentsInChildren<Light>(true) : new Light[0];
            foreach (var pair in new[] { ("PointLight", LightType.Point), ("SpotLight", LightType.Spot), ("DirectionalLight", LightType.Directional) })
            {
                int want = Count(json, "\"type\":\"" + pair.Item1 + "\""), have = ls.Count(l => l.type == pair.Item2);
                // v28: v19 から Builder は太陽を作らない(SPACEHOTEL_SUN=1 の時だけ)。GitHub で作り直したシーンが太陽 0 で止まった
                if (pair.Item2 == LightType.Directional && Environment.GetEnvironmentVariable("SPACEHOTEL_SUN") != "1") want = 0;
                r.AppendLine($"  光 {pair.Item1}: 見本 {want} / Unity {have} → {(want == have ? "同じ" : "違う")}");
                ok &= want == have;
            }
            // ③ 模様: データが指す画像のファイル(重複なし)が全部あるか
            var files = new HashSet<string>(System.Text.RegularExpressions.Regex.Matches(json, "\"file\":\"([^\"]+)\"").Cast<System.Text.RegularExpressions.Match>().Select(m => m.Groups[1].Value));
            int missing = files.Count(f => !File.Exists(DATA + "/Tex/" + f));
            r.AppendLine($"  模様: 見本 {files.Count} 枚 / 無い物 {missing} 枚 → {(missing == 0 ? "そろっている" : "足りない")}");
            ok &= missing == 0;
            // ④ 材質: 形が使う材質の番号(重複なし)が、シーンに全部あるか(材質の名前は m番号_種類)
            var used = new HashSet<int>();
            int di = json.IndexOf("\"draws\":"), de = json.IndexOf("],\"texs\"", di);
            if (di >= 0 && de > di)
                foreach (System.Text.RegularExpressions.Match m in System.Text.RegularExpressions.Regex.Matches(json.Substring(di, de - di), "\"k\":(\\d+),\"g\":-?\\d+,\"m\":(\\d+)"))
                    if (m.Groups[1].Value != "4") used.Add(int.Parse(m.Groups[2].Value));   // 4 は床の鏡(Builder は専用の Mirror 材質にする)
            var have2 = new HashSet<int>();
            if (root != null)
                foreach (var rd in root.GetComponentsInChildren<Renderer>(true))
                    foreach (var mt in rd.sharedMaterials)
                    {
                        if (mt == null || !mt.name.StartsWith("m")) continue;
                        int u = mt.name.IndexOf('_'); int n;
                        if (u > 1 && int.TryParse(mt.name.Substring(1, u - 1), out n)) have2.Add(n);
                    }
            int lack = used.Count(n => !have2.Contains(n));
            r.AppendLine($"  材質: 見本 {used.Count} 種 / シーンに無い物 {lack} 種 → {(lack == 0 ? "そろっている" : "足りない(注意。形の無い材質もあり得るので、止めずに続ける)")}");
            if (lack > 0) r.AppendLine("    無い番号: " + string.Join(",", used.Where(n => !have2.Contains(n)).Take(20)));
            if (!ok) r.AppendLine("止めた: 上の「違う・足りない」を直してから、もう一度(見本の画は tools/export/shoot_ref.js で撮り直す)");
            // ⑤ v28: シーンを作った時の Builder が今と同じか(Muse が v19 の前のシーンを使い回していた。違えば BUILD=1 で作り直す)
            {
                string now = SpaceHotelBuilder.BuilderStamp(), was = "印なし";
                if (root != null) foreach (var c in root.GetComponentsInChildren<Transform>(true)) if (c.name.StartsWith("BuiltBy_")) was = c.name.Substring(8);
                bool same = was == now;
                r.AppendLine($"  シーンを作った時の Builder: {was} / 今 {now} → {(same ? "同じ" : "違う(古いシーン。BUILD=1 で作り直す)")}");
                ok &= same;
            }
            return ok;
        }
        static string Short(string h) => h == "" ? "(無い)" : h.Substring(0, Math.Min(8, h.Length));
        static int Count(string s, string w) { int n = 0, i = 0; while ((i = s.IndexOf(w, i)) >= 0) { n++; i += w.Length; } return n; }
        static byte[] Ungz(string path)
        {
            using (var fs = File.OpenRead(path))
            using (var gz = new System.IO.Compression.GZipStream(fs, System.IO.Compression.CompressionMode.Decompress))
            using (var ms = new MemoryStream()) { gz.CopyTo(ms); return ms.ToArray(); }
        }

        static void Place(Transform tr, (string name, float x, float y, float z, float yaw, float pitch) v)
        {
            // SpaceHotelChecker と同じ: x,z は 1.3 倍、z は反転。yaw→ -Y回転、pitch→ -X回転
            tr.position = new Vector3(v.x * HK, v.y, -v.z * HK);
            tr.rotation = Quaternion.Euler(-v.pitch * Mathf.Rad2Deg, -v.yaw * Mathf.Rad2Deg, 0);
        }

        // ---------- ① 5枚: 1つずつ外す ----------
        static void Variants(StringBuilder r)
        {
            var go = new GameObject("_DiagCamera");
            var lights = UnityEngine.Object.FindObjectsByType<Light>(FindObjectsSortMode.None).Where(l => l.enabled).ToArray();
            var probes = UnityEngine.Object.FindObjectsByType<ReflectionProbe>(FindObjectsSortMode.None).Where(p => p.enabled).ToArray();
            r.AppendLine($"光: {lights.Length} 個(点 {lights.Count(l => l.type == LightType.Point)}・スポット {lights.Count(l => l.type == LightType.Spot)}・向き {lights.Count(l => l.type == LightType.Directional)})、一度に描く光の数の上限 {QualitySettings.pixelLightCount}");
            r.AppendLine($"映り込みの箱: {probes.Length} 個");
            // v23: 鏡の床が箱の映り込みを本当に受けているか(v22 で箱の映り込みの生の値がほぼ 0 だった)
            foreach (var p in probes)
                r.AppendLine($"  箱 {p.name}: 形 {p.mode}・焼いた画 {(p.customBakedTexture != null ? p.customBakedTexture.name : "なし")}・今使う画 {(p.texture != null ? p.texture.name : "なし")}・箱に合わせる {p.boxProjection}・中心 {p.transform.position + p.center}・大きさ {p.size}・強さ {p.intensity}");
            {
                var pb = new List<ReflectionProbeBlendInfo>();
                foreach (var rd in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None))
                    if (rd.name == "Floor_Mirror") { rd.GetClosestReflectionProbes(pb); r.AppendLine($"  Floor_Mirror が受ける箱: {pb.Count} 個 {string.Join(" / ", pb.Select(b => (b.probe != null ? b.probe.name : "?") + " " + b.weight.ToString("0.00")))}・受け方 {rd.reflectionProbeUsage}・床の大きさ {rd.bounds.size}(0 個なら空の既定の映り込み=黒)"); }
                r.AppendLine($"  既定の映り込み: {RenderSettings.defaultReflectionMode}・{(RenderSettings.customReflectionTexture != null ? RenderSettings.customReflectionTexture.name : "画なし")}");
            }
            try
            {
                var cam = go.AddComponent<Camera>();
                cam.fieldOfView = 64; cam.nearClipPlane = .05f; cam.farClipPlane = 6000;
                cam.clearFlags = CameraClearFlags.Skybox; cam.backgroundColor = new Color(.01f, .01f, .04f);   // 2026-12-15 指示 20261215120000086: 空はスカイボックス(cluster のカメラと同じく RenderSettings.skybox を描く)
                cam.allowHDR = true;
                Behaviour layer = null;
                Action<bool> bloomOn = on => { };
                Action<bool> vigOn = on => { };
                Action<int> vigRef = k => { };
#if UNITY_POST_PROCESSING_STACK_V2
                var ids = AssetDatabase.FindAssets("t:PostProcessResources");
                if (ids.Length > 0)
                {
                    var res = AssetDatabase.LoadAssetAtPath<UnityEngine.Rendering.PostProcessing.PostProcessResources>(AssetDatabase.GUIDToAssetPath(ids[0]));
                    var pl = go.AddComponent<UnityEngine.Rendering.PostProcessing.PostProcessLayer>();
                    pl.Init(res);
                    int pp = LayerMask.NameToLayer("PostProcessing");
                    pl.volumeLayer = pp >= 0 ? (1 << pp) : 1;
                    pl.volumeTrigger = go.transform;
                    layer = pl;
                }
                // v35 直し: 2F〜7F の場所ごとの後処理(SpaceHotelFloors.BuildUpperPost、全体でない物)が増えたので、全体の後処理(isGlobal)を選ぶ
                var vol = UnityEngine.Object.FindObjectsByType<UnityEngine.Rendering.PostProcessing.PostProcessVolume>(FindObjectsSortMode.None).FirstOrDefault(v => v.isGlobal);
                UnityEngine.Rendering.PostProcessing.Bloom bloom = null;
                if (vol != null && vol.sharedProfile != null) vol.sharedProfile.TryGetSettings(out bloom);
                if (bloom != null) bloomOn = on => bloom.enabled.Override(on);
                UnityEngine.Rendering.PostProcessing.Vignette vig = null;
                if (vol != null && vol.sharedProfile != null) vol.sharedProfile.TryGetSettings(out vig);
                if (vig != null)
                {
                    vigOn = on => vig.enabled.Override(on);
                    var oMode = vig.mode.value; var oMask = vig.mask.value; var oOp = vig.opacity.value; var oCol = vig.color.value;
                    var maskV = RefVignetteMask(true); var maskW = RefVignetteMask(false);
                    vigRef = k =>
                    {
                        if (k == 0) { vig.mode.Override(oMode); vig.mask.Override(oMask); vig.opacity.Override(oOp); vig.color.Override(oCol); return; }
                        vig.mode.Override(UnityEngine.Rendering.PostProcessing.VignetteMode.Masked); vig.mask.Override(k == 1 ? maskV : maskW);
                        vig.opacity.Override(1); vig.color.Override(Color.black);
                    };
                }
                r.AppendLine($"周辺減光: {(vig != null ? "あり" : "無い")}");
                r.AppendLine($"後処理: {(layer != null ? "あり" : "無い")}、にじみ: {(bloom != null ? "あり" : "無い")}");
                // v11: 作り直さずに開いたシーンで後処理が見つからず、効いていない画を「そのまま」として撮った。見つからなければ撮らずに止める
                if (layer == null || vol == null || bloom == null || vig == null) { r.AppendLine("止めた: 後処理が効いていない(「シーンを作る」を SPACEHOTEL_FAST=1 でやり直してから、もう一度)"); return; }
#endif
                // v45: SPACEHOTEL_RT=half でカメラの的を 16bit 小数にする(v44 r33: 的が ARGB32 の時、PPv2 のにじみの入りが 1 で切った画の写しと合った。的のせいで HDR が切れていないかを確かめる)
                bool rtHalf = (Environment.GetEnvironmentVariable("SPACEHOTEL_RT") ?? "").Trim() == "half";
                var rt = new RenderTexture(SW, SH, 24, rtHalf ? RenderTextureFormat.ARGBHalf : RenderTextureFormat.ARGB32) { antiAliasing = 1 };
                var ftex = rtHalf ? new Texture2D(SW, SH, TextureFormat.RGBAFloat, false, true) : null;
                cam.targetTexture = rt;
                r.AppendLine($"カメラの的: {rt.format}(SPACEHOTEL_RT=half で 16bit 小数)・allowHDR {cam.allowHDR}");
                var tex = new Texture2D(SW, SH, TextureFormat.RGB24, false);
                // v13 準備: F〜H は「どれだけ足りないか」を測る(光・発光を何倍にすると見本に近づくか)。シーンは変えず撮ったあと戻す
                // SPACEHOTEL_DIAG=AFG のように頭の文字で撮る物を選ぶ(空なら場所ごとの既定。v14 は 05旧 でそのまま・太陽なし・明るさ×1.5・×2、04 でそのまま の5枚)
                var names = new[] { "A_そのまま", "B_後処理なし", "C_にじみなし", "D_光なし", "E_旧の弱まり方", "F_光×2", "G_発光×2", "H_光×0.5", "N_周辺減光なし", "V_見本の周辺減光", "W_見本の周辺減光(別の読み方)", "S_太陽なし", "X_明るさ×1.5", "Y_明るさ×2", "R_床の映り込み1・0.5・0(左・中・右)", "L_近くの光(12m以内)なし", "Q_太陽なし・床の映り込み2・0・1(左・中・右)", "M_太陽なし・床を見本と同じ平らな映り込み(試しだけ)", "Z_太陽なし(これからの既定)", "I_太陽なし・鏡を消す(床は大理石だけ)", "J_太陽なし・大理石を消す(床は鏡だけ)", "K_太陽なし・鏡の色を白(鏡が写っているかの確かめ)", "O_太陽なし・平らな映り込み・大理石を消す", "T_太陽なし・床の映り込み1・3・6(左・中・右)", "1_太陽なし・鏡の左=赤・中=箱の映り込みの生・右=平らな映り込みの生(鏡が画に写るかの確かめ)", "2_太陽なし・鏡の左=箱に合わせない映り込み×8・中=平らな映り込みの生・右=箱に合わせた映り込み×8", "5_床の場所ごとの映り込みを 256 に縮める(軽くする案)", "6_床の場所ごとの映り込みを 128 に縮める(軽くする案)", "U_設定どおり(SPACEHOTEL_SET。C# を変えずに試すため)" };
                var offs = new Action[] { () => { }, () => { if (layer != null) layer.enabled = false; }, () => bloomOn(false), () => { foreach (var l in lights) l.enabled = false; }, () => OldFalloff(lights, true), () => ScaleLights(lights, 2), () => ScaleEmission(2), () => ScaleLights(lights, .5f), () => vigOn(false), () => vigRef(1), () => vigRef(2), () => { foreach (var l in lights) if (l.type == LightType.Directional) l.enabled = false; }, () => Exposure(lights, 1.5f), () => Exposure(lights, 2f), () => MirrorSplit(true), () => { foreach (var l in lights) if (l.type != LightType.Directional && Vector3.Distance(l.transform.position, go.transform.position) < 12) l.enabled = false; }, () => { foreach (var l in lights) if (l.type == LightType.Directional) l.enabled = false; MirrorSplit(true, 2, 0, 1); }, () => { foreach (var l in lights) if (l.type == LightType.Directional) l.enabled = false; PlanarOn(cam); }, () => { foreach (var l in lights) if (l.type == LightType.Directional) l.enabled = false; }, () => { foreach (var l in lights) if (l.type == LightType.Directional) l.enabled = false; FloorShow(false, true); }, () => { foreach (var l in lights) if (l.type == LightType.Directional) l.enabled = false; FloorShow(true, false); }, () => { foreach (var l in lights) if (l.type == LightType.Directional) l.enabled = false; MirrorWhite(true); }, () => { foreach (var l in lights) if (l.type == LightType.Directional) l.enabled = false; FloorShow(false, true); PlanarOn(cam); }, () => { foreach (var l in lights) if (l.type == LightType.Directional) l.enabled = false; MirrorSplit(true, 1, 3, 6); }, () => { foreach (var l in lights) if (l.type == LightType.Directional) l.enabled = false; PlanarOn(cam); MirrorDbg(1); }, () => { foreach (var l in lights) if (l.type == LightType.Directional) l.enabled = false; PlanarOn(cam); MirrorDbg(2); }, () => OwnSize(256), () => OwnSize(128), () => SetApply(lights, cam) };
                var ons = new Action[] { () => { }, () => { if (layer != null) layer.enabled = true; }, () => bloomOn(true), () => { foreach (var l in lights) l.enabled = true; }, () => OldFalloff(lights, false), () => ScaleLights(lights, .5f), () => ScaleEmission(.5f), () => ScaleLights(lights, 2), () => vigOn(true), () => vigRef(0), () => vigRef(0), () => { foreach (var l in lights) if (l.type == LightType.Directional) l.enabled = true; }, () => Exposure(lights, 1 / 1.5f), () => Exposure(lights, .5f), () => MirrorSplit(false), () => { foreach (var l in lights) l.enabled = true; }, () => { foreach (var l in lights) l.enabled = true; MirrorSplit(false); }, () => { foreach (var l in lights) l.enabled = true; PlanarOff(); }, () => { foreach (var l in lights) l.enabled = true; }, () => { foreach (var l in lights) l.enabled = true; FloorShow(true, true); }, () => { foreach (var l in lights) l.enabled = true; FloorShow(true, true); }, () => { foreach (var l in lights) l.enabled = true; MirrorWhite(false); }, () => { foreach (var l in lights) l.enabled = true; FloorShow(true, true); PlanarOff(); }, () => { foreach (var l in lights) l.enabled = true; MirrorSplit(false); }, () => { foreach (var l in lights) l.enabled = true; MirrorDbg(0); PlanarOff(); }, () => { foreach (var l in lights) l.enabled = true; MirrorDbg(0); PlanarOff(); }, () => OwnSize(0), () => OwnSize(0), () => SetUndo() };
                // v57(2026-12-14 [色]): SPACEHOTEL_SETS に「|」で区切った設定を並べると、1回で設定ごとに撮る(撮る物は小文字 a・b・c…、名前は a_設定1 など)。
                //   にじみの強さなど 1 つの値を何通りか比べる時に、GitHub の Unity を何回も回さずに済ませるため(1回 約10分)
                var sets = (Environment.GetEnvironmentVariable("SPACEHOTEL_SETS") ?? "").Split('|').Select(x => x.Trim()).Where(x => x != "").ToArray();
                if (sets.Length > 0)
                {
                    var nl = names.ToList(); var ofl = offs.ToList(); var onl = ons.ToList();
                    for (int k = 0; k < sets.Length && k < 26; k++)
                    {
                        var spec = sets[k]; nl.Add($"{(char)('a' + k)}_設定{k + 1}");
                        ofl.Add(() => { setSpec = spec; SetApply(lights, cam); }); onl.Add(() => { SetUndo(); setSpec = null; });
                    }
                    names = nl.ToArray(); offs = ofl.ToArray(); ons = onl.ToArray();
                }
                // v15: 何も描かない画を1回撮って、1枚ごとに必ずかかる秒(後処理・読み出しなど)を測る。1枚の秒のうち、形と光を描く分を分けるため
                {
                    int mask = cam.cullingMask; cam.cullingMask = 0;
                    var te = DateTime.Now; cam.Render(); RenderTexture.active = rt; tex.ReadPixels(new Rect(0, 0, SW, SH), 0, 0); tex.Apply();
                    T("何も描かない画(後処理と読み出しだけ)", (DateTime.Now - te).TotalSeconds, .5);
                    cam.cullingMask = mask;
                }
                string first = null;
                var envPick = (Environment.GetEnvironmentVariable("SPACEHOTEL_DIAG") ?? "").Trim();
                r.AppendLine($"撮る物: {(envPick == "" ? "場所ごとの既定" : envPick)}(SPACEHOTEL_DIAG で全部の場所を同じ物に)。{SW}×{SH}。明るさは 0〜255、暗=16未満、暖=赤〜黄、光=200超(シャンデリアなど)の割合");
                // v16 準備: SPACEHOTEL_VIEWS=04 のように撮る場所を絞れる(速さだけ見る回は1か所でよい)
                var onlyViews = (Environment.GetEnvironmentVariable("SPACEHOTEL_VIEWS") ?? "").Trim();
                foreach (var sv in ShotViews)
                {
                if (onlyViews != "" && Array.IndexOf(onlyViews.Split(','), sv.name) < 0) continue;
                Place(go.transform, (sv.name, sv.x, sv.y, sv.z, sv.yaw, sv.pitch));
                var info = sv.info.Split('|'); var pick = envPick == "" ? info[0] : envPick;
                r.AppendLine($"{sv.name}({pick}): {info[1]}");
                first = null; rank.Clear();
                for (int i = 0; i < names.Length; i++)
                {
                    if (pick.IndexOf(names[i][0]) < 0) continue;
                    offs[i]();
                    try
                    {
                        var ts = DateTime.Now;
                        cam.Render();
                        var secR = (DateTime.Now - ts).TotalSeconds;
                        RenderTexture.active = rt;
                        if (rtHalf)
                        {
                            ftex.ReadPixels(new Rect(0, 0, SW, SH), 0, 0); ftex.Apply(); var px = ftex.GetPixels();
                            for (int j = 0; j < px.Length; j++) px[j] = new Color(Mathf.LinearToGammaSpace(Mathf.Clamp01(px[j].r)), Mathf.LinearToGammaSpace(Mathf.Clamp01(px[j].g)), Mathf.LinearToGammaSpace(Mathf.Clamp01(px[j].b)));
                            tex.SetPixels(px); tex.Apply();
                        }
                        else { tex.ReadPixels(new Rect(0, 0, SW, SH), 0, 0); tex.Apply(); }
                        var sec = (DateTime.Now - ts).TotalSeconds;
                        T($"撮る {sv.name} {names[i]}(描く {secR:0.0}・読み出し {sec - secR:0.0})", sec, 2.5);
                        var tw = DateTime.Now;
                        File.WriteAllBytes(Path.Combine(OutDir, sv.name + "_" + names[i] + ".jpg"), tex.EncodeToJPG(90));
                        if (names[i][0] == 'U' && hdrDump) r.AppendLine(DumpHdr(cam, layer, sv.name));
                        if (names[i][0] == 'U' && lightDump) r.AppendLine(DumpLights(cam));   // v43: 後処理の前の画(HDR)を書き出し、見本の後処理の式をこちらで当てて比べる
                        var st = Stats(tex);
                        T($"  書き出し・数える {sv.name} {names[i][0]}", (DateTime.Now - tw).TotalSeconds, .5);
                        r.AppendLine($"  {names[i]}: {st}  {sec:0.0} 秒");
                        { double sc = Diff(st, info[1]); var fl = new List<string>(); for (int k = 0; k < 3; k++) { var fs = StatsRect(tex, k * SW / 3, (k + 1) * SW / 3, 0, SH / 3); sc += Diff(fs, RefFloor[k]); fl.Add(Rgb(fs)); } rank.Add((sc, names[i], Rgb(st), string.Join(" ", fl))); }
                        // 2026-12-13: R は床(下 1/3)を左・中・右に分けて数え、見本の同じ所と比べる(1枚で3つの強さを測る)
                        if ("RQMT12U".IndexOf(names[i][0]) >= 0) r.AppendLine(mirrorNote);
                        if ("IJKO12U".IndexOf(names[i][0]) >= 0 || char.IsLower(names[i][0])) r.AppendLine(floorNote);
                        if (names[i][0] == 'U' && ballOn) r.AppendLine($"    球(金属感1・光沢1、真ん中): {StatsRect(tex, SW * 45 / 100, SW * 55 / 100, SH * 45 / 100, SH * 55 / 100)}(真っ黒なら、箱が床だけでなく全部の物に届いていない)");
                        if (names[i][0] == 'L') r.AppendLine($"    消した光: {string.Join(" / ", lights.Where(l => !l.enabled).Select(l => $"{l.type} {l.transform.position} 強さ{l.intensity:0.00} 色{l.color}"))}");
                        if ("RLQMZIJKOT12U".IndexOf(names[i][0]) >= 0) for (int k = 0; k < 3; k++) r.AppendLine($"    床の{"左中右"[k]}(映り込みの強さ {(names[i][0] == 'R' ? new[] { "1", "0.5", "0" }[k] : names[i][0] == 'Q' ? new[] { "2", "0", "1" }[k] : names[i][0] == 'T' ? new[] { "1", "3", "6" }[k] : "1")}): {StatsRect(tex, k * SW / 3, (k + 1) * SW / 3, 0, SH / 3)}\n      見本: {RefFloor[k]}");
                        if (i == 0) first = st; else if (first != null && st == first) r.AppendLine("    ↑ そのままと全く同じ数字: 外したつもりの物が効いていない(この行は原因の判断に使わない)");
                        // v15: 1枚撮るたびに書く(途中で止まっても、そこまでの数字が残る。Muse は終わりを待たずに見られる)
                        File.WriteAllText(Path.Combine(OutDir, "diag_report.txt"), TimeTable() + "\n" + r, Encoding.UTF8);
                    }
                    finally { ons[i](); }
                }
                // v21: 見本との差の小さい順(全体と床の左・中・右の平均の色の差 + 明るさの中央値の差。小さいほど見本に近い)
                if (rank.Count > 1)
                {
                    r.AppendLine($"  {sv.name} 見本に近い順(差: 全体と床3か所の RGB の差の合計 + 中央値の差。見本 {Rgb(info[1])}・床 {string.Join(" ", RefFloor.Select(Rgb))}):");
                    int o = 1; foreach (var x in rank.OrderBy(x => x.Item1)) r.AppendLine($"    {o++}. {x.Item2}  差{x.Item1:0}  全体{x.Item3}  床{x.Item4}");
                    File.WriteAllText(Path.Combine(OutDir, "diag_report.txt"), TimeTable() + "\n" + r, Encoding.UTF8);
                }
                }
                RenderTexture.active = null; cam.targetTexture = null;
                UnityEngine.Object.DestroyImmediate(rt); UnityEngine.Object.DestroyImmediate(tex);
            }
            finally { UnityEngine.Object.DestroyImmediate(go); }
        }

        // E: v11 までの弱まり方に一時的に戻す(同じ回で新旧を比べるため)。SPACEHOTEL_FALLOFF=1 で作った時だけ意味がある
        static readonly Dictionary<Light, (float i, float r)> saved = new Dictionary<Light, (float i, float r)>();
        static readonly List<Material> savedMats = new List<Material>();
        static void OldFalloff(Light[] lights, bool old)
        {
            if (old)
            {
                saved.Clear(); savedMats.Clear();
                foreach (var l in lights)
                {
                    if (l.type != LightType.Point) continue;
                    float x2 = l.range * 2, decay = (x2 - Mathf.Floor(x2)) * 50, dist = Mathf.Floor(x2) / 2;
                    if (decay < 1) continue;   // FALLOFF なしで作った光
                    saved[l] = (l.intensity, l.range);
                    // Builder の旧い換算: i/(π·d0^decay·(1/(1+25·.09)))、d0 = 範囲×0.3。今の強さは i/π
                    l.intensity = l.intensity / (Mathf.Pow(dist * .3f, decay) * (1f / (1f + 25f * .09f)));
                    l.range = dist;
                }
                foreach (var rd in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None))
                    foreach (var m in rd.sharedMaterials)
                        if (m != null && m.HasProperty("_Falloff") && m.GetFloat("_Falloff") > .5f && !savedMats.Contains(m)) { m.SetFloat("_Falloff", 0); savedMats.Add(m); }
            }
            else
            {
                foreach (var kv in saved) { kv.Key.intensity = kv.Value.i; kv.Key.range = kv.Value.r; }
                foreach (var m in savedMats) m.SetFloat("_Falloff", 1);
                saved.Clear(); savedMats.Clear();
            }
        }

        // 見本の周辺減光のマスクは Builder と同じ物を使う(V: PPv2 がマスクを sRGB→線形に直す読み方、W: 直さない読み方)
        static Texture2D RefVignetteMask(bool srgb) => SpaceHotelBuilder.RefVignetteMask(srgb);

        // X・Y: 色の表の前の明るさを k 倍にした時の画(露出を上げるのと同じ)。光・発光・光を受けない物の色・空の光・映り込みを全部 k 倍にする。
        // 機械で写したシェーダー(G 番号: 星空・惑星など)は変えない(見当: 05 では画面の少し)
        static void Exposure(Light[] lights, float k)
        {
            ScaleLights(lights, k); ScaleEmission(k);
            RenderSettings.ambientIntensity *= k; RenderSettings.reflectionIntensity *= k;
        }

        // v24 準備: 試しの中身を C# ではなく run_diag.txt の SPACEHOTEL_SET に書く(C# を変えない版はコンパイルが要らず、起動が約28秒→約13秒の見当)。
        // 書き方は ; で区切る: sun=0(太陽を消す) / hide=名前(その名前の描く物を隠す) / mat=材質名か式の名前:値の名前=数(例 mat=Mirror:_Dbg=2) / planar=1(平らな映り込み) / light=倍(点の光の強さ)
        static List<Action> setUndo = new List<Action>();
        static string setSpec;   // v57: SPACEHOTEL_SETS の1つ(null なら SPACEHOTEL_SET)
        static void SetApply(Light[] lights, Camera cam)
        {
            setUndo.Clear();
            var spec = (setSpec ?? Environment.GetEnvironmentVariable("SPACEHOTEL_SET") ?? "").Trim();
            var done = new List<string>();
            foreach (var raw in spec.Split(';'))
            {
                var e = raw.Trim(); int eq = e.IndexOf('='); if (eq <= 0) continue;
                string k = e.Substring(0, eq).Trim(), v = e.Substring(eq + 1).Trim(); int n = 0;
                if (k == "sun" && v == "0") { foreach (var l in lights) if (l.type == LightType.Directional && l.enabled) { var ll = l; ll.enabled = false; setUndo.Add(() => ll.enabled = true); n++; } }
                else if (k == "hide") { foreach (var rd in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None)) if (rd.enabled && rd.name == v) { var r2 = rd; r2.enabled = false; setUndo.Add(() => r2.enabled = true); n++; } }
                else if (k == "mat")
                {
                    int c = v.IndexOf(':'), q = v.LastIndexOf('='); float f;
                    if (c > 0 && q > c && float.TryParse(v.Substring(q + 1), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out f))
                    {
                        string who = v.Substring(0, c), prop = v.Substring(c + 1, q - c - 1); var seen = new HashSet<Material>();
                        foreach (var rd in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None))
                            foreach (var m in rd.sharedMaterials)
                                if (m != null && seen.Add(m) && (m.name == who || m.shader.name.EndsWith(who)) && m.HasProperty(prop)) { var mm = m; float old = mm.GetFloat(prop); mm.SetFloat(prop, f); setUndo.Add(() => mm.SetFloat(prop, old)); n++; }
                    }
                }
                else if (k == "planar" && v == "1") { PlanarOn(cam); setUndo.Add(PlanarOff); n = 1; }
                // v59(2026-12-14 指示 20261214062700055): 霧を全体で切って撮る(2F〜7F の霧なし案と同じ RenderSettings.fog = false)。霧あり・なしの 29 か所の平均を比べるため
                else if (k == "fog" && v == "0") { if (RenderSettings.fog) { RenderSettings.fog = false; setUndo.Add(() => RenderSettings.fog = true); n = 1; } }
                // v25: cluster 公式の形そのまま(Unity の Standard・色は黒・光沢1・金属感0)に床を差し替える。自作の式を使わずに確かめるため
                else if (k == "std")
                {
                    var sh = Shader.Find("Standard");
                    if (sh != null) foreach (var rd in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None)) if (rd.name == v)
                    {
                        var r2 = rd; var keep = r2.sharedMaterials; var m = new Material(sh) { name = "DiagStandard" };
                        m.SetColor("_Color", Color.black); m.SetFloat("_Glossiness", 1); m.SetFloat("_Metallic", 0);
                        r2.sharedMaterial = m; setUndo.Add(() => { r2.sharedMaterials = keep; UnityEngine.Object.DestroyImmediate(m); }); n++;
                    }
                }
                // v28: 上の大理石を Unity の Standard・Transparent にする(模様・色・不透明度は元の材質のまま。金属感 0・光沢 0.9 は見本 index.html 300行)
                else if (k == "stdT")
                {
                    var sh = Shader.Find("Standard");
                    if (sh != null) foreach (var rd in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None)) if (rd.name == v && rd.sharedMaterial != null)
                    {
                        var r2 = rd; var keep = r2.sharedMaterials; var src = r2.sharedMaterial; var m = new Material(sh) { name = "DiagStandardT" };
                        m.SetColor("_Color", src.HasProperty("_Color") ? src.GetColor("_Color") : Color.white);
                        if (src.HasProperty("_MainTex")) { m.SetTexture("_MainTex", src.GetTexture("_MainTex")); m.SetTextureScale("_MainTex", src.GetTextureScale("_MainTex")); m.SetTextureOffset("_MainTex", src.GetTextureOffset("_MainTex")); }
                        m.SetFloat("_Metallic", 0); m.SetFloat("_Glossiness", .9f);
                        // Standard の Rendering Mode = Transparent(Unity の StandardShaderGUI と同じ設定)
                        m.SetFloat("_Mode", 3); m.SetInt("_SrcBlend", (int)BlendMode.One); m.SetInt("_DstBlend", (int)BlendMode.OneMinusSrcAlpha); m.SetInt("_ZWrite", 0);
                        m.DisableKeyword("_ALPHATEST_ON"); m.DisableKeyword("_ALPHABLEND_ON"); m.EnableKeyword("_ALPHAPREMULTIPLY_ON"); m.renderQueue = 3000;
                        r2.sharedMaterial = m; setUndo.Add(() => { r2.sharedMaterials = keep; UnityEngine.Object.DestroyImmediate(m); }); n++;
                    }
                }
                // v28: 箱を床から v m の高さに置き直し、箱の中心(Box Offset)は今の高さのままにして焼き直す(cluster 公式の記事は床から 1.5m)
                else if (k == "probey")
                {
                    float y; if (float.TryParse(v, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out y))
                        foreach (var p in UnityEngine.Object.FindObjectsByType<ReflectionProbe>(FindObjectsSortMode.None))
                        {
                            var pp = p; var pos0 = pp.transform.position; var c0 = pp.center; var tex0 = pp.customBakedTexture; var mode0 = pp.mode;
                            var top = pos0 + c0; pp.transform.position = new Vector3(pos0.x, y, pos0.z); pp.center = top - pp.transform.position;
                            var tb = DateTime.Now; string path = "Assets/SpaceHotel/Built/MirrorProbe_diag_y" + v.Replace(".", "_") + ".exr";
                            try { pp.mode = ReflectionProbeMode.Baked; Lightmapping.BakeReflectionProbe(pp, path); pp.mode = ReflectionProbeMode.Custom; pp.customBakedTexture = AssetDatabase.LoadAssetAtPath<Texture>(path); n++; }
                            catch (Exception ex) { Debug.LogWarning("[宇宙ホテル] 箱を焼き直せませんでした: " + ex.Message); }
                            T("  箱を焼き直す(試しだけ)", (DateTime.Now - tb).TotalSeconds, 10);
                            setUndo.Add(() => { pp.transform.position = pos0; pp.center = c0; pp.mode = mode0; pp.customBakedTexture = tex0; });
                        }
                }
                // v28: 箱の映り込みが「床だけ」届かないのか「全部の物」に届かないのかを分けるため、カメラの前 4m に金属感1・光沢1の球を置く
                else if (k == "ball" && v == "1")
                {
                    var sh = Shader.Find("Standard"); var cam0 = Camera.main != null ? Camera.main : cam;
                    if (sh != null && cam0 != null)
                    {
                        var b = GameObject.CreatePrimitive(PrimitiveType.Sphere); b.name = "_DiagBall";
                        b.transform.position = cam0.transform.position + cam0.transform.forward * 4; b.transform.localScale = new Vector3(.8f, .8f, .8f);
                        var m = new Material(sh); m.SetColor("_Color", Color.white); m.SetFloat("_Metallic", 1); m.SetFloat("_Glossiness", 1);
                        b.GetComponent<Renderer>().sharedMaterial = m; ballOn = true;
                        setUndo.Add(() => { ballOn = false; UnityEngine.Object.DestroyImmediate(b); UnityEngine.Object.DestroyImmediate(m); }); n = 1;
                    }
                }
                // v25: 焼いた箱の中身そのものを、Unity の Skybox/Cubemap(公式の式)で6つの向きに描いて平均の色を書く
                // v40: 1 を超える色(見本の MeshBasicMaterial の光る色。例 シャンデリアの電球 2.6・1.8・.9、index.html 264行)が、Unity の Basic で 1 に切られていないかを、小数の画に描いて読み返して確かめる
                else if (k == "hdrcheck" && v == "1") { probeNote = HdrCheck(); n = 1; }
                // v42: PPv2 のにじみが Unity で弱い(v41: 12 でにじみあり−なし=明るさ1ほど)。値の換算を推測しないため、入っている PPv2 の元のコード(Library/PackageCache)の該当行を書き写す
                else if (k == "src" && v == "1") { probeNote = PpSource(); n = 1; }
                else if (k == "hdr" && v == "1") { hdrDump = true; n = 1; }
                // 2026-12-15 [色]: 受付前の床の当たり判定。その階の合わない点に当たった物の名前を書く(値は変えない)
                else if (k == "walk") { var rd = Environment.GetEnvironmentVariable("SPACEHOTEL_REF_DIR") ?? ""; if (rd == "" || !Directory.Exists(rd)) rd = Path.GetFullPath("docs/ref"); probeNote = SpaceHotelFloors.WalkDump(rd, v); n = 1; }
                // 2026-12-15 [色]: 名前の合う光 1 つだけ強さを掛ける(例 lightn=PointLight_15*1.57)。r08 のカウンターの暗さが近くの光の弱まり方かを見るため
                // 2026-12-15 [色]: 光の焼き込みの前の見積もり(焼かない)。物の数・三角形・面積・点光源の重なり(今の重さ)と、細かさごとのライトマップの大きさ
                else if (k == "barbloom") { float f; var root1 = GameObject.Find("SpaceHotel_1F"); if (root1 != null && float.TryParse(v, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out f)) { var gv1 = root1.GetComponentsInChildren<UnityEngine.Rendering.PostProcessing.PostProcessVolume>(true).FirstOrDefault(x => x.isGlobal); var bgo = SpaceHotelBuilder.BuildBarPost(root1.transform, gv1 != null ? gv1.gameObject.layer : 0, f); if (bgo != null) { setUndo.Add(() => UnityEngine.Object.DestroyImmediate(bgo)); n = 1; } } }   // v71: 1F のバーだけにじみを強くする箱(SpaceHotelBuilder.BuildBarPost)
                else if (k == "bakeest" && v == "1") { probeNote = BakeEst(lights); n = 1; }
                else if (k == "lightn") { int st = v.LastIndexOf('*'); float f; if (st > 0 && float.TryParse(v.Substring(st + 1), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out f) && f > 0) { var who = v.Substring(0, st); foreach (var l in lights) if (l.name == who) { var ll = l; ll.intensity *= f; setUndo.Add(() => ll.intensity /= f); n++; } } }
                else if (k == "lightdump" && v == "1") { lightDump = true; n = 1; }   // v49: 撮る場所に届く光と、目の前の物の材質を書き写すだけ(値ではない)
                else if (k == "probe" && v == "1") { probeNote = ProbeDump() + "\n" + ReflInfo(cam); n = 1; }
                // v39: 全体の後処理の値を変える(例 pp=Bloom.diffusion=max)。max はその値に付いた上限(Range か Max の属性)を実行時に読んで使う。当てずっぽうの数を書かないため
                else if (k == "pp")
                {
                    int d = v.IndexOf('.'), q = v.LastIndexOf('=');
                    var gv = UnityEngine.Object.FindObjectsByType<UnityEngine.Rendering.PostProcessing.PostProcessVolume>(FindObjectsSortMode.None).FirstOrDefault(x => x.isGlobal);
                    if (d > 0 && q > d && gv != null && gv.sharedProfile != null)
                    {
                        string tn = v.Substring(0, d), fn = v.Substring(d + 1, q - d - 1), vs = v.Substring(q + 1);
                        foreach (var st in gv.sharedProfile.settings)
                        {
                            if (st == null || st.GetType().Name != tn) continue;
                            var fi = st.GetType().GetField(fn); var par = fi != null ? fi.GetValue(st) as UnityEngine.Rendering.PostProcessing.ParameterOverride<float> : null;
                            if (par == null) continue;
                            float f = float.NaN;
                            if (vs == "max")
                            {
                                foreach (var at in fi.GetCustomAttributes(true))
                                {
                                    var an = at.GetType().Name; var mf = at.GetType().GetField("max");
                                    if ((an == "RangeAttribute" || an == "MaxAttribute") && mf != null) f = Convert.ToSingle(mf.GetValue(at));
                                }
                            }
                            else float.TryParse(vs, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out f);
                            if (float.IsNaN(f)) { e += "(上限の属性が見つからない。付いている属性: " + string.Join(",", fi.GetCustomAttributes(true).Select(a => a.GetType().Name)) + ")"; continue; }
                            var pp2 = par; float old = pp2.value; pp2.Override(f); setUndo.Add(() => pp2.Override(old)); n++;
                            e += $"({old}→{f})";
                        }
                    }
                }
                else if (k == "light") { float f; if (float.TryParse(v, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out f) && f > 0) { foreach (var l in lights) if (l.type != LightType.Directional) { var ll = l; ll.intensity *= f; setUndo.Add(() => ll.intensity /= f); n++; } } }
                done.Add($"{e}→{n} 個");
            }
            floorNote = (probeNote != "" ? probeNote + "\n" : "") + (done.Count == 0 ? "    設定: SPACEHOTEL_SET が空(この行は判断に使わない)" : "    設定: " + string.Join(" / ", done) + "(0 個の物は効いていない)"); probeNote = "";
        }
        // 光の焼き込みの見積もり(2026-12-15 [色])。焼くと物ごとにライトマップの画素が要る: 画素 = 面積 × (1m あたりの画素)^2 × 1.3(継ぎ目の余白、見当)。
        // 大きさは 1 画素 1 バイト(BC6H。https://learn.microsoft.com/en-us/windows/win32/direct3d11/bc6h-format の 16 画素 16 バイト)で見積もる。
        // 今の重さ: 点光源の届く範囲(range)に入る物ごとに、Built-in の前向き描画は光1つにつき1回描き足す(https://docs.unity3d.com/2020.2/Documentation/Manual/RenderTech-ForwardRendering.html)
        static string BakeEst(Light[] lights)
        {
            double area = 0; long tris = 0, passes = 0; int rn = 0;
            var pts = lights.Where(l => l.enabled && l.type != LightType.Directional).ToArray();
            var per = new Dictionary<string, int>(); var skipped = new List<string>(); var top = new Dictionary<string, double>();
            foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None))
            {
                if (!mr.enabled) continue; var mf = mr.GetComponent<MeshFilter>(); if (mf == null || mf.sharedMesh == null) continue;
                // v70: 空(index.html 176行 半径 3000)・地球(198行 ER=582)は建物(152行 AR=14・TOP=56)の桁外れで焼かない。v69 はこれを数えて面積が 1 億 m2 を超えた
                if (mr.bounds.size.magnitude > 1000f) { skipped.Add($"{mr.name}({mr.bounds.size.magnitude:0}m)"); continue; }
                rn++; var m = mf.sharedMesh; var vs = m.vertices; var t = m.triangles; var M = mr.transform.localToWorldMatrix;
                tris += t.Length / 3; double ar = 0;
                for (int i = 0; i + 2 < t.Length; i += 3)
                {
                    var a = M.MultiplyPoint3x4(vs[t[i]]); var b = M.MultiplyPoint3x4(vs[t[i + 1]]); var c = M.MultiplyPoint3x4(vs[t[i + 2]]);
                    ar += Vector3.Cross(b - a, c - a).magnitude * .5;
                }
                area += ar; top[mr.name + "#" + rn] = ar;
                var bb = mr.bounds;
                foreach (var l in pts) if ((bb.ClosestPoint(l.transform.position) - l.transform.position).magnitude < l.range) { passes++; per[l.name] = per.TryGetValue(l.name, out var q) ? q + 1 : 1; }
            }
            var sb = new StringBuilder();
            sb.AppendLine($"    焼き込みの見積もり: 描く物 {rn} 個・三角形 {tris}・面積 {area:0} m2・点光源 {pts.Length} 個・光で描き足す回数(物×届く光) {passes}");
            foreach (var d in new[] { 1, 2, 5, 10 })
            {
                double px = area * d * d * 1.3; sb.AppendLine($"      1m あたり {d} 画素: {px / 1e6:0.0} M 画素・1024 角 {Math.Ceiling(px / (1024.0 * 1024)):0} 枚・約 {px / 1048576:0.0} MB(1 画素 1 バイト)");
            }
            sb.AppendLine("      数えなかった桁外れの物: " + (skipped.Count == 0 ? "なし" : string.Join(" ", skipped)));
            sb.AppendLine("      面積の大きい上位 8: " + string.Join(" ", top.OrderByDescending(x => x.Value).Take(8).Select(x => $"{x.Key}={x.Value:0}m2")));
            sb.Append("      光ごとの描き足す物の数: " + string.Join(" ", per.OrderByDescending(x => x.Value).Take(12).Select(x => $"{x.Key}={x.Value}")));
            return sb.ToString();
        }

        static string PpSource()
        {
            var sb = new StringBuilder(); sb.AppendLine("    PPv2 の元のコード(にじみの強さ・広がりの換算):");
            var dirs = Directory.Exists("Library/PackageCache") ? Directory.GetDirectories("Library/PackageCache", "com.unity.postprocessing*") : new string[0];
            if (dirs.Length == 0) { sb.AppendLine("      見つからない(Library/PackageCache に com.unity.postprocessing が無い)"); return sb.ToString().TrimEnd(); }
            sb.AppendLine("      " + Path.GetFileName(dirs[0]));
            var files = new[] { "PostProcessing/Runtime/Effects/Bloom.cs", "PostProcessing/Shaders/Builtins/Bloom.shader", "PostProcessing/Shaders/Sampling.hlsl", "PostProcessing/Shaders/Builtins/Uber.shader" };
            var pat = new System.Text.RegularExpressions.Regex(@"intensity|diffusion|Exp2|iterations|logh|sampleScale|Range\(|Min\(|Max\(|_Bloom_Settings|Combine|UpsampleTent|UpsampleBox|bloom\.|bloom \*|_BloomTex");
            foreach (var f in files)
            {
                var path = Path.Combine(dirs[0], f); if (!File.Exists(path)) { sb.AppendLine($"      {f}: 無い"); continue; }
                var lines = File.ReadAllLines(path); int shown = 0;
                for (int i = 0; i < lines.Length && shown < 40; i++) if (pat.IsMatch(lines[i])) { sb.AppendLine($"      {f}:{i + 1}: {lines[i].Trim()}"); shown++; }
            }
            return sb.ToString().TrimEnd();
        }
        static string HdrCheck()
        {
            var sb = new StringBuilder(); sb.AppendLine("    1 を超える色の確かめ(Basic の材質を小数の画に描いて読み返す。設定した色→描いた色):");
            bool fog0 = RenderSettings.fog; RenderSettings.fog = false;
            var rt = new RenderTexture(4, 4, 0, RenderTextureFormat.ARGBFloat); var tx = new Texture2D(4, 4, TextureFormat.RGBAFloat, false, true);
            var seen = new HashSet<string>(); int k2 = 0;
            foreach (var rd in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None))
                foreach (var m in rd.sharedMaterials)
                {
                    if (m == null || m.shader == null || m.shader.name != "SpaceHotel/Basic" || !m.HasProperty("_Color")) continue;
                    var c = m.GetColor("_Color").linear; if (Mathf.Max(c.r, Mathf.Max(c.g, c.b)) <= 1.05f) continue;
                    string key = $"{c.r:F2},{c.g:F2},{c.b:F2}"; if (!seen.Add(key) || k2 >= 8) continue; k2++;
                    Graphics.Blit(null, rt, m, 0); var prev = RenderTexture.active; RenderTexture.active = rt; tx.ReadPixels(new Rect(0, 0, 4, 4), 0, 0); tx.Apply(); RenderTexture.active = prev;
                    var o = tx.GetPixels()[5];
                    sb.AppendLine($"      {m.name}({rd.name}): [{key}] → [{o.r:F2},{o.g:F2},{o.b:F2}]{(Mathf.Abs(o.r - c.r) > .05f || Mathf.Abs(o.g - c.g) > .05f || Mathf.Abs(o.b - c.b) > .05f ? "  ←違う" : "")}");
                }
            sb.AppendLine($"      (LinearToGamma→GammaToLinear の往復: 2.6→{Mathf.GammaToLinearSpace(Mathf.LinearToGammaSpace(2.6f)):F2}、1.8→{Mathf.GammaToLinearSpace(Mathf.LinearToGammaSpace(1.8f)):F2})");
            RenderSettings.fog = fog0; rt.Release(); UnityEngine.Object.DestroyImmediate(rt); UnityEngine.Object.DestroyImmediate(tx);
            return sb.ToString().TrimEnd();
        }
        // v43: 後処理(PPv2)を切って同じカメラで撮り、線形の HDR を 16bit 小数(RGB、下の行から、gzip)で書き出す。
        //      見本の後処理(UnrealBloomPass→ACES→仕上げ)を Python で当て、「場面が違う」のか「後処理が違う」のかを分ける。
        static bool hdrDump;
        static bool lightDump;
        // v49: r09(窓ぎわのくぼみ席)で見本の暖色の光(script.js 166 行 pl(0xffc070,55,26,0,8,27))が Unity で届いていないように見える。
        //   カメラから範囲内の光と、カメラの前 1〜4m の物の材質を書き写す
        static string DumpLights(Camera cam)
        {
            var sb = new StringBuilder(); var cp = cam.transform.position;
            sb.AppendLine($"    光(カメラ {cp} から範囲+5m 以内、近い順):");
            foreach (var l in UnityEngine.Object.FindObjectsByType<Light>(FindObjectsInactive.Include, FindObjectsSortMode.None).OrderBy(l => Vector3.Distance(l.transform.position, cp)))
            {
                float dd = Vector3.Distance(l.transform.position, cp); if (l.type != LightType.Directional && dd > l.range + 5) continue;
                sb.AppendLine($"      {l.name} {l.type} 位置 {l.transform.position} 距離 {dd:0.0} 範囲 {l.range:0.000} 強さ {l.intensity:0.00} 色 {l.color} 有効 {l.enabled}/{l.gameObject.activeInHierarchy} 描き方 {l.renderMode} マスク {l.cullingMask} 重要 {l.lightmapBakeType}");
            }
            sb.AppendLine($"    一度に描く光の上限 {QualitySettings.pixelLightCount}・描き方 {cam.actualRenderingPath}");
            var fw = cam.transform.forward; var seen = new HashSet<Renderer>();
            for (float t = 1; t <= 4; t += .5f)
            {
                var q = cp + fw * t;
                foreach (var rd in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None))
                {
                    if (seen.Contains(rd) || !rd.enabled || !rd.bounds.Contains(q)) continue; seen.Add(rd); var m = rd.sharedMaterial;
                    sb.AppendLine($"    前 {t:0.0}m の物 {rd.name}: 大きさ {rd.bounds.size} 材質 {(m ? m.name : "なし")} シェーダー {(m ? m.shader.name : "-")} _Falloff {(m && m.HasProperty("_Falloff") ? m.GetFloat("_Falloff") : -1)} 色 {(m && m.HasProperty("_Color") ? m.GetColor("_Color").ToString() : "-")} 層 {rd.gameObject.layer} 光プローブ {rd.lightProbeUsage}");
                }
            }
            return sb.ToString().TrimEnd();
        }
        static string DumpHdr(Camera cam, Behaviour layer, string name)
        {
            var old = cam.targetTexture; bool le = layer != null && layer.enabled; if (layer != null) layer.enabled = false;
            var h = new RenderTexture(SW, SH, 24, RenderTextureFormat.ARGBFloat) { antiAliasing = 1 };
            var t = new Texture2D(SW, SH, TextureFormat.RGBAFloat, false, true);
            try
            {
                var ts = DateTime.Now;
                cam.targetTexture = h; cam.Render(); RenderTexture.active = h;
                t.ReadPixels(new Rect(0, 0, SW, SH), 0, 0); t.Apply();
                var px = t.GetPixels(); var b = new byte[px.Length * 6]; int o = 0; float mx = 0, sum = 0;
                for (int j = 0; j < px.Length; j++)
                {
                    var c = px[j]; mx = Mathf.Max(mx, Mathf.Max(c.r, Mathf.Max(c.g, c.b))); sum += .299f * c.r + .587f * c.g + .114f * c.b;
                    ushort u = Mathf.FloatToHalf(c.r); b[o++] = (byte)u; b[o++] = (byte)(u >> 8);
                    u = Mathf.FloatToHalf(c.g); b[o++] = (byte)u; b[o++] = (byte)(u >> 8);
                    u = Mathf.FloatToHalf(c.b); b[o++] = (byte)u; b[o++] = (byte)(u >> 8);
                }
                var fn = Path.Combine(OutDir, name + "_hdr.f16.gz");
                using (var fs = File.Create(fn))
                using (var gz = new System.IO.Compression.GZipStream(fs, System.IO.Compression.CompressionMode.Compress)) gz.Write(b, 0, b.Length);
                return $"    HDR を書き出した: {Path.GetFileName(fn)} {SW}×{SH} RGB 16bit 小数・下の行から、{new FileInfo(fn).Length / 1024} KB、明るさの平均 {sum / px.Length:0.000}・最大 {mx:0.00}、{(DateTime.Now - ts).TotalSeconds:0.0} 秒";
            }
            catch (Exception ex) { return "    HDR の書き出しに失敗: " + ex.Message; }
            finally { cam.targetTexture = old; RenderTexture.active = null; if (layer != null) layer.enabled = le; h.Release(); }
        }
        static string probeNote = "";
        static bool ballOn = false;
        // v28: 箱の映り込みが描く時に届かない原因の候補を、Unity の設定から書く(資料で確かめた候補だけ)
        static string ReflInfo(Camera cam)
        {
            var sb = new StringBuilder("    映り込みの設定:");
            sb.Append($" 画質 {QualitySettings.names[QualitySettings.GetQualityLevel()]}");
            try
            {
                var ts = UnityEditor.Rendering.EditorGraphicsSettings.GetTierSettings(BuildTargetGroup.Standalone, Graphics.activeTier);
                sb.Append($"・箱に合わせる(Tier) {ts.reflectionProbeBoxProjection}・混ぜる(Tier) {ts.reflectionProbeBlending}");
            }
            catch (Exception e) { sb.Append("・Tier 読めず " + e.Message); }
            sb.Append($"・描き方 {(cam != null ? cam.actualRenderingPath.ToString() : "?")}・描く物 {SystemInfo.graphicsDeviceType}");
            sb.Append($"・既定の映り込み {RenderSettings.defaultReflectionMode} 強さ {RenderSettings.reflectionIntensity}");
            foreach (var rd in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None))
                if (rd.name == "Floor_Mirror") sb.Append($"\n    床: 受け方 {rd.reflectionProbeUsage}・基準 {(rd.probeAnchor != null ? rd.probeAnchor.name : "なし")}・まとめ描き {rd.isPartOfStaticBatch}・材質 {(rd.sharedMaterial != null ? rd.sharedMaterial.shader.name : "?")}");
            return sb.ToString();
        }
        static string ProbeDump()
        {
            var sb = new StringBuilder();
            foreach (var p in UnityEngine.Object.FindObjectsByType<ReflectionProbe>(FindObjectsSortMode.None)) DumpCube(sb, "箱の中身 " + p.name, p.texture, p.transform.position);
            // v28: 箱が床に届かない時に代わりに使われる「既定の映り込み」(Lighting の Environment Reflections)の中身も書く
            sb.Append("\n"); DumpCube(sb, "既定の映り込みの中身", RenderSettings.customReflectionTexture, Vector3.zero);
            return sb.ToString();
        }
        static void DumpCube(StringBuilder sb, string label, Texture t, Vector3 at)
        {
            var sh = Shader.Find("Skybox/Cubemap");
            if (t == null) { sb.Append($"    {label}: 画なし"); return; }
            sb.Append($"    {label}: {t.name}・形 {t.dimension}・{t.width}px");
            if (sh == null || t.dimension != TextureDimension.Cube) { sb.Append("(キューブでないので描けない)"); return; }
            var sky = new Material(sh); sky.SetTexture("_Tex", t); sky.SetColor("_Tint", new Color(.5f, .5f, .5f, 1)); sky.SetFloat("_Exposure", 1);
            var keepSky = RenderSettings.skybox; RenderSettings.skybox = sky;
            var go = new GameObject("_ProbeDumpCam"); var c = go.AddComponent<Camera>();
            c.enabled = false; c.clearFlags = CameraClearFlags.Skybox; c.cullingMask = 0; c.fieldOfView = 90; c.allowHDR = false;
            var rt = new RenderTexture(64, 64, 24, RenderTextureFormat.ARGB32); c.targetTexture = rt;
            var tx = new Texture2D(64, 64, TextureFormat.RGBA32, false);
            var dirs = new[] { new Vector3(0, 0, 1), new Vector3(0, 0, -1), new Vector3(-1, 0, 0), new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, -1, 0) };
            var nm = new[] { "前(+z)", "後(-z)", "左(-x)", "右(+x)", "上", "下" };
            for (int i = 0; i < 6; i++)
            {
                go.transform.position = at;
                go.transform.rotation = Quaternion.LookRotation(dirs[i], i >= 4 ? new Vector3(0, 0, 1) : new Vector3(0, 1, 0));
                c.Render(); var prev = RenderTexture.active; RenderTexture.active = rt;
                tx.ReadPixels(new Rect(0, 0, 64, 64), 0, 0); tx.Apply(); RenderTexture.active = prev;
                var px = tx.GetPixels32(); long sr = 0, sg = 0, sbb = 0, mx = 0;
                foreach (var q in px) { sr += q.r; sg += q.g; sbb += q.b; mx = Math.Max(mx, Math.Max((long)q.r, Math.Max((long)q.g, (long)q.b))); }
                sb.Append($" / {nm[i]} [{sr / px.Length},{sg / px.Length},{sbb / px.Length}] 最大{mx}");
            }
            RenderSettings.skybox = keepSky; c.targetTexture = null;
            UnityEngine.Object.DestroyImmediate(tx); UnityEngine.Object.DestroyImmediate(rt); UnityEngine.Object.DestroyImmediate(go); UnityEngine.Object.DestroyImmediate(sky);
            sb.Append("(0〜255。全部 0 に近ければ黒い)");
        }
        static void SetUndo() { for (int i = setUndo.Count - 1; i >= 0; i--) setUndo[i](); setUndo.Clear(); }
        static void ScaleLights(Light[] lights, float k) { foreach (var l in lights) l.intensity *= k; }
        // 発光: Std 系は _EmissionColor、光を受けない Basic は色そのものが光り方なので _Color
        static void ScaleEmission(float k)
        {
            var done = new HashSet<Material>();
            foreach (var rd in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None))
                foreach (var m in rd.sharedMaterials)
                {
                    if (m == null || !done.Add(m)) continue;
                    if (m.HasProperty("_EmissionColor")) m.SetColor("_EmissionColor", m.GetColor("_EmissionColor") * k);
                    else if (m.shader.name == "SpaceHotel/Basic" && m.HasProperty("_Color")) { var c = m.GetColor("_Color"); m.SetColor("_Color", new Color(c.r * k, c.g * k, c.b * k, c.a)); }
                }
        }

        // 作ってすぐ同じ Unity で試す(シーンを保存し直さなくても後処理が効いた状態で撮れる)
        [MenuItem("宇宙ホテル/作って短い試し")]
        public static void BuildAndRun() { SpaceHotelBuilder.Build(); Run(); }

        // 数え方は Claude 側の比べ方(320×180 に縮めて数える)と同じ物差しにする
        static string Stats(Texture2D tex) => StatsRect(tex, 0, SW, 0, SH);
        // 見本 docs/ref/11_1F受付.jpg の床(下 1/3)を左・中・右に分けた数(800×450 にして StatsRect と同じ数え方、2026-12-13 に計算)
        static readonly string[] RefFloor = {
            "RGB[3,6,33] 明るさ10/50/90%=2/4/16 暗90% 暖0.3% 青14% 光0.0%",
            "RGB[19,24,92] 明るさ10/50/90%=4/16/71 暗50% 暖0.0% 青60% 光0.0%",
            "RGB[2,5,31] 明るさ10/50/90%=3/4/12 暗94% 暖0.2% 青14% 光0.0%" };
        // 床の鏡の映り込みの強さを、画面の左・中・右で 1・0.5・0 にする(on=false で元に戻す)
        // v17 で分かった事: v16 の R と v17 の L で床の数が全く同じだった(強さを変えても変わらない)。効かせた材質の数と名前を毎回書き、0 なら「効いていない」と出す
        static string mirrorNote = "";
        static void MirrorSplit(bool on, float k0 = 1, float k1 = 1, float k2 = 1)
        {
            int n = 0; var where = new List<string>();
            foreach (var rd in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None))
                foreach (var m in rd.sharedMaterials)
                    if (m != null && m.HasProperty("_Split")) { m.SetFloat("_Split", on ? 1 : 0); m.SetFloat("_K0", on ? k0 : 1); m.SetFloat("_K1", on ? k1 : 1); m.SetFloat("_K2", on ? k2 : 1); n++; if (where.Count < 3) where.Add($"{rd.name}[{m.name}/{m.shader.name}]"); }
            if (on) mirrorNote = n == 0 ? "    鏡の材質: 0 個(効いていない。この行の床の数は原因の判断に使わない)" : $"    鏡の材質: {n} 個に効かせた {string.Join(" / ", where)}";
        }
        // v19: 見本の床は Reflector(毎フレーム、床で折り返したカメラで描いた画を半分の大きさで貼る)。Unity の床は箱に合わせた映り込み(ReflectionProbe)で代わりにしている。
        // 「映る景色が正しければ床の数は見本に合うか」を1枚で測るため、試しの時だけ見本と同じ作り方の画を作って鏡の材質に渡す(ふだんのシーンは変えない)
        static List<(double, string, string, string)> rank = new List<(double, string, string, string)>();
        static int[] Nums(string st)
        {
            var m = System.Text.RegularExpressions.Regex.Match(st, @"RGB\[(\d+),(\d+),(\d+)\].*?=(\d+)/(\d+)/(\d+)");
            return m.Success ? Enumerable.Range(1, 6).Select(k => int.Parse(m.Groups[k].Value)).ToArray() : null;
        }
        static string Rgb(string st) { var n = Nums(st); return n == null ? "?" : $"[{n[0]},{n[1]},{n[2]}]"; }
        static double Diff(string a, string b)
        {
            var x = Nums(a); var y = Nums(b); if (x == null || y == null) return 999;
            return Math.Abs(x[0] - y[0]) + Math.Abs(x[1] - y[1]) + Math.Abs(x[2] - y[2]) + Math.Abs(x[4] - y[4]);
        }
        // v21: 床の2枚(鏡・大理石)を1枚ずつ消して、どちらが床の色を作っているかを見る
        static string floorNote = ""; static List<Renderer> floorOff = new List<Renderer>();
        static void FloorShow(bool mirror, bool marble)
        {
            foreach (var rd in floorOff) if (rd != null) rd.enabled = true; floorOff.Clear();
            var hit = new List<string>();
            foreach (var rd in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None))
            {
                var b = rd.bounds; bool flat = b.size.y < .05f && b.size.x > 30 && b.size.z > 30 && Math.Abs(b.center.y) < .05f;
                if (!flat) continue;
                bool isMirror = rd.sharedMaterials.Any(m => m != null && m.HasProperty("_Planar"));
                if ((isMirror && !mirror) || (!isMirror && !marble)) { rd.enabled = false; floorOff.Add(rd); hit.Add($"{rd.name}[{(rd.sharedMaterial != null ? rd.sharedMaterial.shader.name : "?")}]"); }
            }
            if (!(mirror && marble)) floorNote = hit.Count == 0 ? "    消した床: 0 枚(効いていない。この行は判断に使わない)" : $"    消した床: {hit.Count} 枚 {string.Join(" / ", hit.Take(4))}";
        }
        static void MirrorDbg(float mode)
        {
            int n = 0;
            foreach (var rd in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None))
                foreach (var m in rd.sharedMaterials)
                    if (m != null && m.HasProperty("_Planar")) { m.SetFloat("_Dbg", mode); n++; if (mode > 0) floorNote = $"    鏡の見え方の試し {mode}: {n} 個に効かせた({rd.name}、{(m.HasProperty("_Dbg") ? "_Dbg あり" : "_Dbg が無い: 古い鏡の式")})"; }
            if (mode > 0 && n == 0) floorNote = "    鏡の材質: 0 個(効いていない。この行は判断に使わない)";
        }
        static Color mirrorTintKeep;
        // v38: 床の場所ごとの映り込み(v37、512 を6枚)を軽くする案の比べ。写しを 256・128 で取り込み直し(元の画は変えない)、変形 5・6 で差し替えて撮る。
        // 大きさは「計算」= 1辺²×6面×形式のビット/8×(縮小版込み 4/3)、「Unity」= Profiler の数え(エディタでは大きめ)
        static Texture[] ownOrig; static readonly Dictionary<int, Texture[]> ownSmall = new Dictionary<int, Texture[]>();
        static Material OwnMat() => AssetDatabase.LoadAssetAtPath<Material>("Assets/SpaceHotel/Built/Mirror.mat");
        static (long est, long uni, string fmt) CubeMB(Texture t)
        {
            var c = t as Cubemap; if (c == null) return (0, 0, "?");
            long est = (long)((long)c.width * c.width * 6 * Bpp(c.format) / 8 * (c.mipmapCount > 1 ? 4.0 / 3 : 1));
            return (est, UnityEngine.Profiling.Profiler.GetRuntimeMemorySizeLong(c), $"{c.width}px {c.format}");
        }
        static void PrepOwnSizes(StringBuilder r)
        {
            var mat = OwnMat(); if (mat == null) { r.AppendLine("床の場所ごとの映り込み: 材質が無い"); return; }
            ownOrig = Enumerable.Range(0, 6).Select(i => mat.GetTexture("_Cube" + i)).ToArray();
            var line = new List<string>();
            var o = ownOrig.Where(t => t != null).Select(CubeMB).ToList();
            line.Add($"512: {o.Count} 枚 計算 {o.Sum(a => a.est) / 1e6:0.00}MB・Unity {o.Sum(a => a.uni) / 1e6:0.00}MB({(o.Count > 0 ? o[0].fmt : "?")})");
            foreach (int size in new[] { 256, 128 })
            {
                var arr = new Texture[6];
                for (int i = 0; i < 6; i++)
                {
                    if (ownOrig[i] == null) continue;
                    string src = AssetDatabase.GetAssetPath(ownOrig[i]), dst = $"Assets/SpaceHotel/Built/diag_own{size}_{i}.exr";
                    AssetDatabase.DeleteAsset(dst); AssetDatabase.CopyAsset(src, dst);
                    var imp = AssetImporter.GetAtPath(dst) as TextureImporter;
                    if (imp != null) { imp.maxTextureSize = size; imp.SaveAndReimport(); }
                    arr[i] = AssetDatabase.LoadAssetAtPath<Texture>(dst);
                }
                ownSmall[size] = arr;
                var m = arr.Where(t => t != null).Select(CubeMB).ToList();
                line.Add($"{size}: {m.Count} 枚 計算 {m.Sum(a => a.est) / 1e6:0.00}MB・Unity {m.Sum(a => a.uni) / 1e6:0.00}MB({(m.Count > 0 ? m[0].fmt : "?")})");
            }
            r.AppendLine("床の場所ごとの映り込みの大きさ(6枚の合計): " + string.Join(" / ", line));
        }
        static void OwnSize(int size)
        {
            var mat = OwnMat(); if (mat == null || ownOrig == null) return;
            Texture[] arr; var use = size == 0 || !ownSmall.TryGetValue(size, out arr) ? ownOrig : arr;
            for (int i = 0; i < 6; i++) if (use[i] != null) mat.SetTexture("_Cube" + i, use[i]);
        }
        static void MirrorWhite(bool on)
        {
            int n = 0;
            foreach (var rd in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None))
                foreach (var m in rd.sharedMaterials)
                    if (m != null && m.HasProperty("_Planar")) { if (on) { mirrorTintKeep = m.GetColor("_Tint"); m.SetColor("_Tint", Color.white); } else m.SetColor("_Tint", mirrorTintKeep); n++; }
            if (on) floorNote = n == 0 ? "    鏡の材質: 0 個(効いていない。この行は判断に使わない)" : $"    鏡の色を白にした材質: {n} 個(床が明るくならなければ、鏡は画に写っていない)";
        }
        static RenderTexture planarRT; static List<Renderer> planarHidden = new List<Renderer>();
        static void PlanarOn(Camera cam)
        {
            var t0 = DateTime.Now;
            int w = Math.Max(SW / 4, 16), h = Math.Max(SH / 4, 16);   // 見本は画面の半分。1分以内に収めるため 1/4(数える数への差は小さい見当)
            planarRT = new RenderTexture(w, h, 24, RenderTextureFormat.ARGBHalf) { antiAliasing = 1 };
            var go = new GameObject("PlanarTestCam"); var rc = go.AddComponent<Camera>();
            rc.CopyFrom(cam); rc.enabled = false; rc.targetTexture = planarRT; rc.allowHDR = true;
            rc.clearFlags = cam.clearFlags; rc.backgroundColor = cam.backgroundColor;
            float y = .002f;                                   // 見本の鏡の高さ(mirror.position.y)
            var R = Matrix4x4.identity; R.m11 = -1; R.m13 = 2 * y;   // y=0.002 の面で折り返す
            rc.worldToCameraMatrix = cam.worldToCameraMatrix * R;
            var vp = rc.worldToCameraMatrix.MultiplyPoint(new Vector3(0, y + .003f, 0));   // 見本の clipBias .003
            var vn = rc.worldToCameraMatrix.MultiplyVector(Vector3.up).normalized;
            rc.projectionMatrix = cam.CalculateObliqueMatrix(new Vector4(vn.x, vn.y, vn.z, -Vector3.Dot(vp, vn)));
            planarHidden.Clear(); int n = 0; var where = new List<string>();
            foreach (var rd in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None))
                foreach (var m in rd.sharedMaterials)
                    if (m != null && m.HasProperty("_Planar")) { if (!planarHidden.Contains(rd)) { planarHidden.Add(rd); } n++; if (where.Count < 3) where.Add($"{rd.name}[{m.name}/{m.shader.name}]"); }
            foreach (var rd in planarHidden) rd.enabled = false;          // 見本も鏡そのものは映り込みに描かない
            // v20: v19 は画が真っ黒(平均 0.000)。描けていないのか読み出せていないのかを1回で分ける:
            //   読み出しは RGBA32(どの機械でも読める形)にし、背景より明るい画素の割合を数える。0% なら斜めの切り取り(床より下を切る)を外して1回だけ描き直す
            string how = "斜めの切り取りあり";
            double lit = RenderPlanar(rc, w, h);
            if (lit == 0) { rc.projectionMatrix = cam.projectionMatrix; how = "斜めの切り取りなし(ありの時は背景だけだった)"; lit = RenderPlanar(rc, w, h); }
            foreach (var rd in planarHidden) { rd.enabled = true; foreach (var m in rd.sharedMaterials) if (m != null && m.HasProperty("_Planar")) { m.SetFloat("_Planar", 1); m.SetTexture("_PlanarTex", planarRT); } }
            var info = $"{rc.cullingMask:X} 背景{rc.clearFlags}";
            UnityEngine.Object.DestroyImmediate(go);
            T("  床の平らな映り込みを描く(試しだけ)", (DateTime.Now - t0).TotalSeconds, 5);
            mirrorNote = n == 0 ? "    鏡の材質: 0 個(効いていない。この行の床の数は原因の判断に使わない)"
                : $"    鏡の材質: {n} 個に効かせた {string.Join(" / ", where)}。映り込みの画 {w}×{h}・{how}・背景より明るい画素 {lit:0.0}%・平均(0〜255) {planarMean}・写す物 {info}{(lit == 0 ? "(真っ黒: 描けていない。この行は判断に使わない)" : "")}";
        }
        static string planarMean = "";
        static double RenderPlanar(Camera rc, int w, int h)
        {
            foreach (var rd in planarHidden) rd.enabled = false;          // 見本も鏡そのものは映り込みに描かない
            GL.invertCulling = true; try { rc.Render(); } finally { GL.invertCulling = false; }
            var tx = new Texture2D(w, h, TextureFormat.RGBA32, false); var prev = RenderTexture.active; RenderTexture.active = planarRT;
            tx.ReadPixels(new Rect(0, 0, w, h), 0, 0); tx.Apply(); RenderTexture.active = prev;
            var px = tx.GetPixels32(); long sr = 0, sg = 0, sb = 0; int lit = 0;
            foreach (var c in px) { sr += c.r; sg += c.g; sb += c.b; if (Math.Max(c.r, Math.Max(c.g, c.b)) > 8) lit++; }
            UnityEngine.Object.DestroyImmediate(tx);
            planarMean = $"R{sr / px.Length} G{sg / px.Length} B{sb / px.Length}";
            return 100.0 * lit / px.Length;
        }
        static void PlanarOff()
        {
            foreach (var rd in planarHidden) if (rd != null) foreach (var m in rd.sharedMaterials) if (m != null && m.HasProperty("_Planar")) { m.SetFloat("_Planar", 0); m.SetTexture("_PlanarTex", null); }
            planarHidden.Clear(); if (planarRT != null) { UnityEngine.Object.DestroyImmediate(planarRT); planarRT = null; }
        }
        static string StatsRect(Texture2D tex, int x0, int x1, int y0, int y1)
        {
            var px = tex.GetPixels32();
            int n = 0; double sr = 0, sg = 0, sb = 0; int dark = 0, warm = 0, blue = 0, bright = 0;
            var L = new List<float>(px.Length / 4);
            for (int y = y0; y < y1; y += 2)
                for (int x = x0; x < x1; x += 2)
                {
                    var c = px[y * SW + x]; n++;
                    sr += c.r; sg += c.g; sb += c.b;
                    float l = .2126f * c.r + .7152f * c.g + .0722f * c.b; L.Add(l);
                    if (l < 16) dark++;
                    if (l > 200) bright++;
                    float h, sat, val; Color.RGBToHSV(new Color(c.r / 255f, c.g / 255f, c.b / 255f), out h, out sat, out val);
                    if (sat > .25f && val > .25f) { if (h < .17f || h > .95f) warm++; else if (h > .5f && h < .75f) blue++; }
                }
            L.Sort();
            return $"RGB[{sr / n:0},{sg / n:0},{sb / n:0}] 明るさ10/50/90%={L[n / 10]:0}/{L[n / 2]:0}/{L[9 * n / 10]:0} 暗{dark * 100f / n:0}% 暖{warm * 100f / n:0.0}% 青{blue * 100f / n:0}% 光{bright * 100f / n:0.0}%";
        }

        // ---------- ② カメラの前にある物 ----------
        // 当たり判定のある物は光線で、見た目だけの物は形の箱(bounds)で調べる。家具は材質ごとに1つにまとめてあるので、箱は大きめに出る
        static void InFront(StringBuilder r)
        {
            Physics.SyncTransforms();
            var rends = UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None);
            var go = new GameObject("_DiagProbe");
            try
            {
                foreach (var v in Views)
                {
                    Place(go.transform, v);
                    var p = go.transform.position; var f = go.transform.forward;
                    r.AppendLine($"{v.name}: カメラ ({p.x:0.00},{p.y:0.00},{p.z:0.00}) 向き ({f.x:0.00},{f.y:0.00},{f.z:0.00})");
                    var hits = Physics.RaycastAll(new Ray(p, f), 60).OrderBy(h => h.distance).Take(5).ToArray();
                    r.AppendLine("  当たり判定(真ん中の線、近い順): " + (hits.Length == 0 ? "なし" : string.Join(" / ", hits.Select(h => $"{h.collider.name} {h.distance:0.0}m"))));
                    var near = new List<(float d, Renderer rd)>();
                    foreach (var rd in rends)
                    {
                        if (!rd.enabled || rd.bounds.size.magnitude > 200) continue;   // 部屋全体を包む大きい箱は外す
                        if (rd.bounds.Contains(p)) { near.Add((0, rd)); continue; }
                        float d; if (rd.bounds.IntersectRay(new Ray(p, f), out d) && d < 30) near.Add((d, rd));
                    }
                    r.AppendLine("  見た目(真ん中の線にかかる箱、近い順): " + (near.Count == 0 ? "なし" : string.Join(" / ", near.OrderBy(a => a.d).Take(8).Select(a => $"{a.rd.name}[{(a.rd.sharedMaterial != null ? a.rd.sharedMaterial.name : "-")}] {a.d:0.0}m"))));
                }
            }
            finally { UnityEngine.Object.DestroyImmediate(go); }
        }

        // ---------- ③ 画像と形の大きさ ----------
        // 「計算」は形式から出した大きさ(小さい縮小版も入れて ×4/3)。「Unity」は Unity が数えた値(エディタでは大きめに出ることがある)
        static void Sizes(StringBuilder r)
        {
            var texs = new List<(long est, long uni, string line)>();
            foreach (var g in AssetDatabase.FindAssets("t:Texture2D", new[] { "Assets/SpaceHotel" }))
            {
                var path = AssetDatabase.GUIDToAssetPath(g);
                var t = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
                if (t == null) continue;
                long est = (long)(t.width * (long)t.height * Bpp(t.format) / 8 * (t.mipmapCount > 1 ? 4.0 / 3 : 1));
                long uni = UnityEngine.Profiling.Profiler.GetRuntimeMemorySizeLong(t);
                bool opaque = true;
                var imp = AssetImporter.GetAtPath(path) as TextureImporter;
                if (imp != null) opaque = !imp.DoesSourceTextureHaveAlpha();
                texs.Add((est, uni, $"{Path.GetFileName(path)} {t.width}×{t.height} {t.format} 透け{(opaque ? "なし" : "あり")} 計算{est / 1e6:0.00}MB Unity{uni / 1e6:0.00}MB"));
            }
            r.AppendLine($"画像: {texs.Count} 枚 計算 {texs.Sum(a => a.est) / 1e6:0.0}MB / Unity {texs.Sum(a => a.uni) / 1e6:0.0}MB。大きい順10:");
            foreach (var a in texs.OrderByDescending(a => a.est).Take(10)) r.AppendLine("  " + a.line);
            var meshes = new HashSet<Mesh>();
            foreach (var mf in UnityEngine.Object.FindObjectsByType<MeshFilter>(FindObjectsSortMode.None)) if (mf.sharedMesh != null) meshes.Add(mf.sharedMesh);
            var ml = meshes.Select(m => (v: (long)m.vertexCount, uni: UnityEngine.Profiling.Profiler.GetRuntimeMemorySizeLong(m), name: m.name)).ToList();
            r.AppendLine($"形: {ml.Count} 個 頂点 {ml.Sum(a => a.v):N0} Unity {ml.Sum(a => a.uni) / 1e6:0.0}MB。大きい順5:");
            foreach (var a in ml.OrderByDescending(a => a.uni).Take(5)) r.AppendLine($"  {a.name} 頂点{a.v:N0} {a.uni / 1e6:0.00}MB");
            r.AppendLine($"描く物: {UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None).Length} 個");
        }

        static int Bpp(TextureFormat f)
        {
            switch (f)
            {
                case TextureFormat.DXT1: case TextureFormat.BC4: case TextureFormat.DXT1Crunched: return 4;
                case TextureFormat.DXT5: case TextureFormat.BC5: case TextureFormat.BC7: case TextureFormat.BC6H: case TextureFormat.DXT5Crunched: case TextureFormat.Alpha8: case TextureFormat.R8: return 8;
                case TextureFormat.RGB24: return 24;
                case TextureFormat.RGBAHalf: return 64;
                case TextureFormat.RGBAFloat: return 128;
                default: return 32;
            }
        }
    }
}
