// 宇宙ホテル 1F の確認用。メニュー「宇宙ホテル → スクショとチェック」。
// ① 見本と同じ視点のスクショを デスクトップ/宇宙ホテルSS/Unity_1F に保存する
// ② 歩ける床があるか(穴・坂)と、物どうしの重なりを調べ、同じ所に check_report.txt を書く
using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace SpaceHotel
{
    public static class SpaceHotelChecker
    {
        const float HK = 1.3f;
        const float WR = 34f;
        const int SW = 1600, SH = 900;   // スクショの大きさ = 見本の screenshots と同じ

        // 見本の VIEWS のうち 1F の物(名前, 見本の位置 x,y,z, yaw, pitch)。2F より上が要る「吹き抜けを見上げる」は、まだ上が無いので外した。
        static readonly (string name, float x, float y, float z, float yaw, float pitch)[] Views =
        {
            ("01_ロビー入口から", 0, 1.7f, -29, Mathf.PI, .06f),
            ("02_1F水槽バー", 2, 1.7f, 9.8f, .2f, -.08f),
            ("04_1F受付", 15.4f, 1.7f, -7.2f, -1.134f, .06f),
            ("05_1F売店", 3, 1.8f, -5.5f, -.73f, -.02f),
            ("06_1F青のラウンジ", -18.3f, 1.6f, 14.3f, 2.23f, -.18f),
            ("09_エレベーター", -3, 1.7f, 0, Mathf.PI / 2, .32f),
            ("1F窓ぎわのくぼみ席", 1, 1.7f, 22.3f, Mathf.PI + .25f, -.42f),
            ("18_入口の廊下", 0, 1.7f, -30.6f, 0, .02f),
        };

        static string OutDir => System.IO.Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "宇宙ホテルSS", "Unity_1F");

        [MenuItem("宇宙ホテル/スクショとチェック")]
        public static void Run()
        {
            if (GameObject.Find("SpaceHotel_1F") == null) { Debug.LogError("[宇宙ホテル] 先に「シーンを作る」を実行してください"); return; }
            Directory.CreateDirectory(OutDir);
            var report = new StringBuilder();
            report.AppendLine($"宇宙ホテル 1F チェック {DateTime.Now:yyyy-MM-dd HH:mm:ss}");
            var tAll = DateTime.Now;
            var tm = new StringBuilder(); var t = DateTime.Now;   // どこで時間を使ったかを残す(v8 で確認が遅かったため)
            Action<string> lap = name => { tm.AppendLine($"  {name}: {(DateTime.Now - t).TotalSeconds:0.0} 秒"); t = DateTime.Now; };
            Shots(report); lap("スクショ");
            PassageCheck(report); lap("通り道");   // 通り道が塞がれていないか(速い版でも必ず調べる)
            if (Environment.GetEnvironmentVariable("SPACEHOTEL_NOCHECK") == "1") report.AppendLine("床・重なりの確認: 飛ばした(SPACEHOTEL_NOCHECK=1)");
            else { WalkCheck(report); lap("床"); OverlapCheck(report); lap("重なり"); }
            report.AppendLine($"かかった時間(チェック): 合計 {(DateTime.Now - tAll).TotalSeconds:0.0} 秒(終わった時刻 {DateTime.Now:HH:mm:ss})"); report.Append(tm);
            var bt = System.IO.Path.Combine(OutDir, "build_time.txt");
            if (File.Exists(bt)) { report.AppendLine("かかった時間(シーンを作る):"); report.Append(File.ReadAllText(bt, Encoding.UTF8)); }
            File.WriteAllText(System.IO.Path.Combine(OutDir, "check_report.txt"), report.ToString(), Encoding.UTF8);
            Debug.Log(report.ToString());
            EditorUtility.RevealInFinder(OutDir);
        }

        // 見本の座標 → Unity の世界座標。x,z は 1.3 倍、z は反転。向きは yaw→ -Y回転、pitch→ -X回転。
        static void Shots(StringBuilder report)
        {
            var go = new GameObject("_ShotCamera");
            try
            {
                var cam = go.AddComponent<Camera>();
                cam.fieldOfView = 64; cam.nearClipPlane = .05f; cam.farClipPlane = 6000;
                cam.clearFlags = CameraClearFlags.Skybox; cam.backgroundColor = new Color(.01f, .01f, .04f);   // 2026-12-15 指示 20261215120000086: 空はスカイボックス(cluster のカメラと同じく RenderSettings.skybox を描く)
#if UNITY_POST_PROCESSING_STACK_V2
                // 光のにじみ(ブルーム)もスクショに掛ける。スクリプトで付けた PostProcessLayer は資源を渡して初期化しないと止まるため、見つけて渡す。失敗したら掛けずに撮る
                try
                {
                    var ids = AssetDatabase.FindAssets("t:PostProcessResources");
                    if (ids.Length > 0)
                    {
                        var res = AssetDatabase.LoadAssetAtPath<UnityEngine.Rendering.PostProcessing.PostProcessResources>(AssetDatabase.GUIDToAssetPath(ids[0]));
                        var layer = go.AddComponent<UnityEngine.Rendering.PostProcessing.PostProcessLayer>();
                        layer.Init(res);
                        int pp = LayerMask.NameToLayer("PostProcessing");
                        layer.volumeLayer = pp >= 0 ? (1 << pp) : 1;
                        layer.volumeTrigger = go.transform;
                        report.AppendLine("後処理: スクショに掛けた");
                    }
                    else report.AppendLine("後処理: PostProcessResources が見つからず、掛けずに撮った");
                }
                catch (Exception e) { report.AppendLine("後処理: 掛けられなかった " + e.Message); }
#endif
                // 2026-12-13 v10: 見本のスクショと同じ 1600×900、MSAA なし(見本の後処理 EffectComposer の描き先は MSAA なし)。
                // v9 は 1920×1080・MSAA 4 で 1枚約83秒。描く点の数は 1920×1080×4 → 1600×900×1 で約 1/5.8 になる
                cam.allowHDR = true;   // 見本の後処理は HalfFloat(明るさ 1 を超える値を保つ)で描くため
                var rt = new RenderTexture(SW, SH, 24, RenderTextureFormat.ARGB32) { antiAliasing = 1 };
                cam.targetTexture = rt;
                var tex = new Texture2D(SW, SH, TextureFormat.RGB24, false);
                var per = new StringBuilder();   // 1枚ずつかかった時間(最初の1枚はシェーダーの準備も入る)
                // SPACEHOTEL_VIEWS=01,09 のように頭の番号を並べると、その視点だけ撮る(空なら全部)
                var only = (Environment.GetEnvironmentVariable("SPACEHOTEL_VIEWS") ?? "").Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries);
                int taken = 0;
                foreach (var v in Views)
                {
                    if (only.Length > 0 && !Array.Exists(only, o => v.name.StartsWith(o.Trim()))) continue;
                    taken++;
                    go.transform.position = new Vector3(v.x * HK, v.y, -v.z * HK);
                    go.transform.rotation = Quaternion.Euler(-v.pitch * Mathf.Rad2Deg, -v.yaw * Mathf.Rad2Deg, 0);
                    var t1 = DateTime.Now;
                    cam.Render();
                    RenderTexture.active = rt;
                    tex.ReadPixels(new Rect(0, 0, SW, SH), 0, 0); tex.Apply();
                    File.WriteAllBytes(System.IO.Path.Combine(OutDir, v.name + ".png"), tex.EncodeToPNG());
                    per.AppendLine($"  {v.name}: {(DateTime.Now - t1).TotalSeconds:0.0} 秒");
                }
                report.AppendLine($"スクショ: {taken} 枚({SW}×{SH}、SPACEHOTEL_VIEWS={(only.Length > 0 ? string.Join(",", only) : "全部")}) → {OutDir}");
                report.Append(per);
                MotionCheck(report, go, cam, rt, tex);
                RenderTexture.active = null; cam.targetTexture = null;
                UnityEngine.Object.DestroyImmediate(rt); UnityEngine.Object.DestroyImmediate(tex);
            }
            finally { UnityEngine.Object.DestroyImmediate(go); }
        }

        // 2026-12-13 動く物の確認: Animator の動きを 0 秒と 10 秒の所にして、回った角度・動いた距離を数字で出し、天球儀を2枚撮る。
        // (編集中の画面では Animator が動かないので、動きの時刻を決めて姿勢を作る。終わったら最初の形に戻す)
        static void MotionCheck(StringBuilder report, GameObject camGo, Camera cam, RenderTexture rt, Texture2D tex)
        {
            var root = GameObject.Find("SpaceHotel_1F");
            var ans = root.GetComponentsInChildren<Animator>();
            if (ans.Length == 0) { report.AppendLine("動き: 動く物なし"); return; }
            Action<float> pose = t => { foreach (var a in ans) { var cs = a.runtimeAnimatorController != null ? a.runtimeAnimatorController.animationClips : null; if (cs != null && cs.Length > 0) cs[0].SampleAnimation(a.gameObject, t); } };
            // 2026-12-14: 終わったら最初の形(見本の止めた形)に戻すため。2026-12-15: 群れの Animator は下の骨(魚1匹ずつ)を動かすので、下の Transform も全部覚えて戻す
            var all = root.GetComponentsInChildren<Transform>(true);
            var keepP = Array.ConvertAll(all, x => x.localPosition); var keepR = Array.ConvertAll(all, x => x.localRotation); var keepS = Array.ConvertAll(all, x => x.localScale);
            pose(0); var r0 = new Quaternion[ans.Length]; var p0 = new Vector3[ans.Length];
            for (int i = 0; i < ans.Length; i++) { r0[i] = ans[i].transform.rotation; p0[i] = ans[i].transform.position; }
            pose(10);
            report.AppendLine($"動き: {ans.Length} 個(0 秒 → 10 秒)");
            for (int i = 0; i < ans.Length; i++)
            {
                var cs = ans[i].runtimeAnimatorController.animationClips;
                report.AppendLine($"  {ans[i].name}: 周期 {cs[0].length:0.00} 秒、10 秒で {Quaternion.Angle(r0[i], ans[i].transform.rotation):0.0}° 回る・{(ans[i].transform.position - p0[i]).magnitude:0.00} m 動く");
            }
            // 天球儀(名前に armi)の真ん中を、斜め下から撮る
            var armi = Array.Find(ans, a => a.name.Contains("armi"));
            if (armi != null)
            {
                Vector3 c = Vector3.zero; int n = 0;
                foreach (var a in ans) if (a.name.Contains("armi")) { c += a.transform.position; n++; }
                c /= n;
                foreach (var t in new[] { 0f, 10f })
                {
                    pose(t);
                    camGo.transform.position = c + new Vector3(0, -6, -10); camGo.transform.LookAt(c);
                    var t1 = DateTime.Now;
                    cam.Render(); RenderTexture.active = rt; tex.ReadPixels(new Rect(0, 0, SW, SH), 0, 0); tex.Apply();
                    File.WriteAllBytes(System.IO.Path.Combine(OutDir, $"動き_天球儀_{t:0}秒.png"), tex.EncodeToPNG());
                    report.AppendLine($"  動き_天球儀_{t:0}秒.png: {(DateTime.Now - t1).TotalSeconds:0.0} 秒");
                }
            }
            for (int i = 0; i < all.Length; i++) { all[i].localPosition = keepP[i]; all[i].localRotation = keepR[i]; all[i].localScale = keepS[i]; }   // 2026-12-14: 0 秒(記録の始め)ではなく最初の形に戻す
        }

        // 1m おきに上から下へ光線を落とし、床に当たるか・平らかを見る。くぼみの段(0.25m)はふつうに上り下りできる高さ。
        static void WalkCheck(StringBuilder report)
        {
            Physics.SyncTransforms();
            float R = (WR - .8f) * HK;
            int all = 0, hole = 0, steep = 0;
            var holes = new List<string>();
            for (float x = -R; x <= R; x += 1f)
                for (float z = -R; z <= R; z += 1f)
                {
                    if (x * x + z * z > R * R) continue;
                    all++;
                    var from = new Vector3(x, 8f, z);
                    if (!Physics.Raycast(from, Vector3.down, out var hit, 12f)) { hole++; if (holes.Count < 20) holes.Add($"({x:0},{z:0})"); continue; }
                    if (hit.normal.y < .7f) steep++;
                }
            report.AppendLine($"歩ける床: {all} 点を調べ、床が無い {hole} 点・急な面 {steep} 点");
            if (holes.Count > 0) report.AppendLine("  床が無い所(最初の20点): " + string.Join(" ", holes));
        }

        // Props の中の当たり判定どうしがめり込んでいないかを見る(床・壁は除く)。
        // 通り道(入口→廊下)に物が無いかを、横向きの光線を格子に並べて調べる。
        // 2026-12-13: 入口の金の「枠」が 1 枚の板になっていて入口を塞いでいたのに、当たり判定の無い飾りだったため床の確認では見つからなかった。
        // 当たり判定の無い形にも一時的に当たり判定を付けて調べ、終わったら外す。
        static readonly (string name, Vector3 from, Vector3 to)[] Passages =
        {
            ("入口→廊下", new Vector3(0, 0, (WR - 4f) * HK), new Vector3(0, 0, (WR + 6f) * HK)),
        };

        static void PassageCheck(StringBuilder report)
        {
            var root = GameObject.Find("SpaceHotel_1F");
            var temp = new List<MeshCollider>();
            foreach (var mf in root.GetComponentsInChildren<MeshFilter>())
                if (mf.GetComponent<Collider>() == null) { var mc = mf.gameObject.AddComponent<MeshCollider>(); mc.sharedMesh = mf.sharedMesh; temp.Add(mc); }
            Physics.SyncTransforms();
            // 2026-12-13 v10: v9 で「塞いでいる物あり → t4_0_0_0_stdT」と出たのは入口のガラス扉(見本でも当たり判定なし・通り抜ける)だった。
            // 本当に通れない物(当たり判定あり)と、見た目だけ前にある物(この確認の間だけ当たり判定を付けた物)を分けて書く。手前の物の奥も全部見る
            var tempSet = new HashSet<Collider>(temp);
            foreach (var ps in Passages)
            {
                var block = new HashSet<string>(); var deco = new HashSet<string>();
                var dir = ps.to - ps.from; float len = dir.magnitude; dir /= len;
                for (float x = -1.2f; x <= 1.21f; x += .4f)      // 幅 2.4m(入口は 4.2m)
                    for (float y = .3f; y <= 3.31f; y += .5f)    // 高さ 0.3〜3.3m(人の頭より上まで)
                        foreach (var h in Physics.RaycastAll(ps.from + new Vector3(x, y, 0), dir, len))
                            (tempSet.Contains(h.collider) ? deco : block).Add(h.collider.name);
                report.AppendLine(block.Count == 0 ? $"通り道 {ps.name}: 塞いでいる物なし(当たり判定のある物)" : $"通り道 {ps.name}: 塞いでいる物あり(当たり判定あり=通れない) → {string.Join(", ", block)}");
                if (deco.Count > 0) report.AppendLine($"  見た目だけ前にある物(当たり判定なし=通り抜ける) → {string.Join(", ", deco)}");
            }
            foreach (var mc in temp) UnityEngine.Object.DestroyImmediate(mc);
        }

        static void OverlapCheck(StringBuilder report)
        {
            var props = GameObject.Find("SpaceHotel_1F/Hotel/Props");
            // v8 から Builder は家具を材質ごとに1つの形にまとめて作る(Props も家具1つずつの物も無い)。
            // そのため家具どうしの重なりは、ここでは見られない。
            if (props == null) { report.AppendLine("重なり: 見ていない(v8 から家具を材質ごとに1つにまとめたため、家具1つずつの物が無い)"); return; }
            // 同じ家具の中の部品どうし(机と椅子など)は除くため、Props の2段下(家具1つ)ごとにまとめる
            var cols = props.GetComponentsInChildren<Collider>();
            int pairs = 0; var lines = new List<string>();
            for (int i = 0; i < cols.Length; i++)
                for (int j = i + 1; j < cols.Length; j++)
                {
                    var a = cols[i]; var b = cols[j];
                    if (Group(a.transform) == Group(b.transform)) continue;
                    if (!a.bounds.Intersects(b.bounds)) continue;
                    if (a is MeshCollider ma && !ma.convex && b is MeshCollider mb && !mb.convex) { lines.Add($"  (箱で重なり・形は未確認) {NameOf(a.transform)} × {NameOf(b.transform)}"); pairs++; continue; }
                    if (Physics.ComputePenetration(a, a.transform.position, a.transform.rotation, b, b.transform.position, b.transform.rotation, out _, out float d) && d > .02f)
                    { lines.Add($"  {NameOf(a.transform)} × {NameOf(b.transform)} めり込み {d:0.00}m"); pairs++; }
                }
            report.AppendLine($"重なり: {pairs} 組");
            foreach (var l in lines) report.AppendLine(l);
        }

        // 家具1つをまとめる単位。Kiosks・Lifts・DiningTables は中の1つずつ、ほかは Props の直下ごと。
        static readonly HashSet<string> Containers = new HashSet<string> { "Kiosks", "Lifts", "DiningTables" };
        static Transform Group(Transform t)
        {
            var chain = new List<Transform>();
            for (var c = t; c != null && c.name != "Props"; c = c.parent) chain.Add(c);
            if (chain.Count == 0) return t;
            var top = chain[chain.Count - 1];
            return Containers.Contains(top.name) && chain.Count >= 2 ? chain[chain.Count - 2] : top;
        }

        static string NameOf(Transform t) => t.parent != null ? $"{t.parent.name}/{t.name}" : t.name;
    }
}
