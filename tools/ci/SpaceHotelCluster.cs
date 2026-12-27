// 宇宙ホテル: cluster に上げる前の確かめ(2026-12-15 [色]、指示 20261215071500063「クラスターへのアップロードまでやって欲しい」)。
// GitHub の Unity(GameCI の Docker、Linux)で、Creator Kit(CCK 3.4.0)の入った CI 用のプロジェクトに写して使う(.github/workflows/cluster-check.yml)。
//   Check: 新しいシーンに出現場所(SpawnPoint)と落ちた時の高さ(DespawnHeight)を置き → SpaceHotelBuilder.Build() →
//          CCK の検査(VenueValidator.ValidateVenue)→ CCK の組み立て(AssetExporter.ExportCurrentSceneResource)を1つの向けだけ。
//          上げはしない(トークンを使わない)。組み立てた物の大きさと検査の結果を cluster_report.txt に書く。
// CCK の型はリフレクションで呼ぶ(tools/compile-check は CCK なしで tools/ci/*.cs をコンパイルするため)。
// 出どころ: CCK 3.4.0 の Editor/Window/VenueUpload/UploadVenueViewModel.cs(ProcessAsync・TryExportAssets の順)、
//   Editor/Validator/VenueValidator.cs(DespawnHeight はちょうど1つ・MainCamera の札のカメラは置けない)、
//   https://docs.cluster.mu/creatorkit/en/installation/install-creatorkit (入れ方)
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace SpaceHotel
{
    public static class SpaceHotelCluster
    {
        public const float NEAR = .05f, FAR = 6000f;   // 見本のカメラ(script.js 27 行)。selftest の cluster_upload_guard が 3000(空の半径)より遠いかを見る
        static Type T(string full) =>
            AppDomain.CurrentDomain.GetAssemblies().Select(a => a.GetType(full, false)).FirstOrDefault(x => x != null);

        // 物の数・描く回数・三角形の数(組み立てる前のシーンで数える。cluster の画面で実際に描く数は、見える物だけなので、これより少ない)
        public static string Stats()
        {
            var sb = new StringBuilder();
            var gos = UnityEngine.Object.FindObjectsByType<Transform>(FindObjectsSortMode.None).Length;
            var mrs = UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None).Where(r => r.enabled).ToArray();
            var smrs = UnityEngine.Object.FindObjectsByType<SkinnedMeshRenderer>(FindObjectsSortMode.None).Where(r => r.enabled).ToArray();
            long tri = 0, vtx = 0; int draws = 0; var big = new System.Collections.Generic.List<(string, long)>();
            foreach (var r in mrs)
            {
                var mf = r.GetComponent<MeshFilter>(); if (mf == null || mf.sharedMesh == null) continue;
                var m = mf.sharedMesh; long t = 0; for (int i = 0; i < m.subMeshCount; i++) t += m.GetIndexCount(i) / 3;
                tri += t; vtx += m.vertexCount; draws += Math.Max(1, r.sharedMaterials.Length); big.Add((r.name, t));
            }
            int bones = 0;
            foreach (var r in smrs)
            {
                var m = r.sharedMesh; if (m == null) continue; long t = 0; for (int i = 0; i < m.subMeshCount; i++) t += m.GetIndexCount(i) / 3;
                tri += t; vtx += m.vertexCount; draws += 1; bones += r.bones.Length; big.Add((r.name + "(骨)", t));
            }
            var lights = UnityEngine.Object.FindObjectsByType<Light>(FindObjectsSortMode.None).Where(l => l.enabled).ToArray();
            var anims = UnityEngine.Object.FindObjectsByType<Animator>(FindObjectsSortMode.None).Length;
            var cols = UnityEngine.Object.FindObjectsByType<Collider>(FindObjectsSortMode.None).Length;
            sb.AppendLine($"物の数(実測、組み立て前のシーン): GameObject {gos} 個・形(MeshRenderer {mrs.Length}・骨の形 {smrs.Length}、骨 {bones})・描く回数の上限 {draws} 回(全部が見えた時、光の描き足しは別)・三角形 {tri:N0}・頂点 {vtx:N0}・光 {lights.Length}(点 {lights.Count(l => l.type == LightType.Point)}・スポット {lights.Count(l => l.type == LightType.Spot)})・Animator {anims}・当たり判定 {cols}");
            sb.Append("  三角形の多い形(上位 8): " + string.Join(" / ", big.OrderByDescending(x => x.Item2).Take(8).Select(x => $"{x.Item1} {x.Item2:N0}")));
            // 2026-12-15 [色] 指示 20261215121400074「太陽なのか？が変」: cluster の既定の描く範囲 1000 m でどの形が切れていたか(出現場所から、形の箱の近い所・遠い所)
            var sp = UnityEngine.Object.FindObjectsByType<Transform>(FindObjectsSortMode.None).FirstOrDefault(x => x.name == "SpawnPoint"); var c0 = sp != null ? sp.position : Vector3.zero;
            var cut = new System.Collections.Generic.List<string>();
            foreach (var r in mrs.Cast<Renderer>().Concat(smrs))
            {
                var b = r.bounds; float near = Mathf.Sqrt(b.SqrDistance(c0)), far = 0;
                for (int i = 0; i < 8; i++) { var q = new Vector3((i & 1) == 0 ? b.min.x : b.max.x, (i & 2) == 0 ? b.min.y : b.max.y, (i & 4) == 0 ? b.min.z : b.max.z); far = Mathf.Max(far, Vector3.Distance(q, c0)); }
                if (far > 1000) cut.Add($"{r.name}({r.sharedMaterial?.shader?.name}) {near:0}〜{far:0} m{(near > 1000 ? " 全部切れる" : " 一部切れる")}");
            }
            // 2026-12-15 [色] 指示 20261215121400073: 流れ星が動きとして入ったか(Animator・濃さの動き・長さ)
            var met = UnityEngine.Object.FindObjectsByType<Animator>(FindObjectsSortMode.None).Where(a => a.name.Contains("_meteor")).ToArray();
            int alpha = met.Count(a => a.runtimeAnimatorController != null && a.runtimeAnimatorController.animationClips.Any(c => AnimationUtility.GetCurveBindings(c).Any(b => b.propertyName == "material._Color.a")));
            float mlen = met.Select(a => a.runtimeAnimatorController?.animationClips.FirstOrDefault()?.length ?? 0).DefaultIfEmpty(0).Max();
            sb.Append($"\n  流れ星: Animator {met.Length}・濃さの動き {alpha}・長さ {mlen:0} 秒");
            sb.Append($"\n  1000 m(cluster の既定)より先にかかる形 {cut.Count} 個(出現場所から、箱の近い所〜遠い所): " + string.Join(" / ", cut.Take(16)));
            // 2026-12-15 [道具] 指示 20261215120000086: 空はスカイボックスにする(形にしない)。描く範囲 FAR を超える形が残っていないか
            int beyond = mrs.Cast<Renderer>().Concat(smrs).Count(r => { var b = r.bounds; float f = 0; for (int i = 0; i < 8; i++) f = Mathf.Max(f, Vector3.Distance(new Vector3((i & 1) == 0 ? b.min.x : b.max.x, (i & 2) == 0 ? b.min.y : b.max.y, (i & 4) == 0 ? b.min.z : b.max.z), c0)); return f > FAR; });
            sb.Append($"\n空: スカイボックス {(RenderSettings.skybox != null && RenderSettings.skybox.shader != null ? RenderSettings.skybox.shader.name : "なし")}・まわりの光 {RenderSettings.ambientMode}・描く範囲 {FAR:0} m を超える形 {beyond} 個");
            return sb.ToString();
        }

        // 2026-12-20 指示 20261220132600127: cluster の中で歩く前に見る所を、組み立てたシーンの当たり判定と CCK の設定で数える(Play しない)。
        //   公式のエディタ内プレビュー(https://docs.cluster.mu/creatorkit/en/world/testing/editor-preview)は Play で人が歩く形で、
        //   座る・ワープの動きの記述は無い。ここは「降りる所・着く所の足元に床があり、人の大きさの箱がふさがっていないか」と「ボタンの行き先がそろうか」を見る。
        //   人の大きさ: 高さ 1.6 m・半径 .25 m(見当。降りる所の足元から 0.35〜1.45 m を調べる)。床は足元の上 1 m から下 2 m までに当たれば有り
        static bool Stand(Vector3 p, Transform own, out string why)
        {
            why = "";
            var hits = Physics.RaycastAll(p + Vector3.up, Vector3.down, 2f, ~0, QueryTriggerInteraction.Ignore);
            bool floor = false; foreach (var h in hits) if (own == null || !h.collider.transform.IsChildOf(own)) { floor = true; break; }
            if (!floor) { why = "床なし"; return false; }
            foreach (var c in Physics.OverlapCapsule(p + Vector3.up * .6f, p + Vector3.up * 1.2f, .25f, ~0, QueryTriggerInteraction.Ignore))
                if (own == null || !c.transform.IsChildOf(own)) { why = "ふさがり " + c.name; return false; }
            return true;
        }
        static bool Click(Vector3 eye, Vector3 to, Transform own, out string hit)
        {
            hit = "何にも当たらない";
            var d = to - eye; var hs = Physics.RaycastAll(eye, d.normalized, d.magnitude + .3f, ~0, QueryTriggerInteraction.Ignore);
            if (hs.Length == 0) return false;
            var h = hs.OrderBy(x => x.distance).First(); hit = h.collider.name;
            return h.collider.transform == own || h.collider.transform.IsChildOf(own);
        }
        static string Lay(Component c) => c == null ? "-" : $"{LayerMask.LayerToName(c.gameObject.layer)}({c.gameObject.layer})";   // mcs はローカル関数が使えない
        static string ColS(Component c) { var cc = c == null ? null : c.GetComponent<Collider>(); return cc == null ? "なし" : $"{cc.GetType().Name} {cc.bounds.size.x:0.00}×{cc.bounds.size.y:0.00}×{cc.bounds.size.z:0.00} trigger={cc.isTrigger}"; }
        static string Key(Component c, string path) { var p = new SerializedObject(c).FindProperty(path); return p != null ? p.stringValue : ""; }
        public static string PlayCheck()
        {
            Physics.SyncTransforms();
            var ng = new List<string>(); var sb = new StringBuilder();
            // 1. 座る・降りる: Ridable Item の seat と exitTransform。降りる所の足元
            var ridT = T("ClusterVR.CreatorKit.Item.Implements.RidableItem");
            int nSeat = 0, sOk = 0, sNoExit = 0, sBad = 0, sItem = 0, sCol = 0, sClash = 0;
            // 2026-12-20 指示 20261220134000128「椅子でクリックしたら座る…clusterのギミックで」: 座るギミックは Ridable Item
            //   (https://docs.cluster.mu/creatorkit/en/item-components/ridable-item: Seat が無いと動かない・同じか子に Collider が1つ以上要る・
            //   Grabbable Item・Product Display Item・Interact Item Trigger とは一緒に付けられない)。Item があるか・当たり判定があるか・一緒に付けられない物が無いかも数える
            if (ridT != null) foreach (var r in UnityEngine.Object.FindObjectsByType(ridT, FindObjectsSortMode.None).Cast<Component>())
            {
                nSeat++; var so = new SerializedObject(r);
                if (r.GetComponent(T("ClusterVR.CreatorKit.Item.Implements.Item")) != null) sItem++; else ng.Add($"{r.name}(Item なし)");
                if (r.GetComponentsInChildren<Collider>().Any(c => !c.isTrigger)) sCol++; else ng.Add($"{r.name}(当たり判定なし)");
                foreach (var bad in new[] { "ClusterVR.CreatorKit.Item.Implements.GrabbableItem", "ClusterVR.CreatorKit.Item.Implements.ProductDisplayItem", "ClusterVR.CreatorKit.Trigger.Implements.InteractItemTrigger" })
                    if (T(bad) != null && r.GetComponent(T(bad)) != null) { sClash++; ng.Add($"{r.name}({bad.Split('.').Last()} と一緒)"); }
                var seat = so.FindProperty("seat").objectReferenceValue as Transform; var ex = so.FindProperty("exitTransform").objectReferenceValue as Transform;
                if (seat == null || ex == null) { sNoExit++; ng.Add($"{r.name}(降りる所なし)"); continue; }
                if (Stand(ex.position, r.transform, out var why)) sOk++; else { sBad++; ng.Add($"{r.name}({why})"); }
            }
            sb.Append($"動きの確かめ(Play しない): 席 {nSeat}(座るギミック Ridable Item・Item {sItem}・当たり判定 {sCol}・一緒に付けられない物 {sClash}・降りられる {sOk}・降りる所なし {sNoExit}・足元がだめ {sBad})");
            // 2. ボタン → ワープ: InteractItemTrigger の key と WarpPlayerGimmick の key がそろうか、着く所の足元
            var trigT = T("ClusterVR.CreatorKit.Trigger.Implements.InteractItemTrigger"); var warpT = T("ClusterVR.CreatorKit.Gimmick.Implements.WarpPlayerGimmick");
            var wk = new Dictionary<string, Component>(); int wOk = 0, nBtn = 0, bOk = 0;
            if (warpT != null) foreach (var w in UnityEngine.Object.FindObjectsByType(warpT, FindObjectsSortMode.None).Cast<Component>())
            {
                wk[Key(w, "key.key")] = w;
                var to = new SerializedObject(w).FindProperty("targetTransform").objectReferenceValue as Transform;
                string why = "行き先なし"; if (to != null && Stand(to.position, null, out why)) wOk++; else ng.Add($"{w.name}({why})");
            }
            if (trigT != null) foreach (var t in UnityEngine.Object.FindObjectsByType(trigT, FindObjectsSortMode.None).Cast<Component>())
            {
                if (!t.name.StartsWith("LiftBtn") && !t.name.StartsWith("LiftDoor_")) continue; nBtn++;
                var arr = new SerializedObject(t).FindProperty("triggers"); bool hit = false;
                for (int i = 0; arr != null && i < arr.arraySize; i++) if (wk.ContainsKey(arr.GetArrayElementAtIndex(i).FindPropertyRelative("key").stringValue)) hit = true;
                if (hit) bOk++; else ng.Add($"{t.name}(行き先のワープが無い)");
            }
            sb.Append($" / ボタン {nBtn}(行き先あり {bOk}) / ワープ {wk.Count}(着く所よし {wOk})");
            // 3. 動く物: Animator に動き(長さのある clip)があるか
            int nAn = 0, aOk = 0;
            foreach (var an in UnityEngine.Object.FindObjectsByType<Animator>(FindObjectsSortMode.None))
            {
                nAn++; var rc = an.runtimeAnimatorController;
                if (rc != null && rc.animationClips.Any(c => c != null && c.length > 0)) aOk++; else ng.Add($"{an.name}(動きなし)");
            }
            sb.Append($" / 動く物 Animator {nAn}(動きあり {aOk})");
            // 4. 出現場所の足元
            var spT = T("ClusterVR.CreatorKit.World.Implements.SpawnPoints.SpawnPoint"); int nSp = 0, spOk = 0;
            if (spT != null) foreach (var sp in UnityEngine.Object.FindObjectsByType(spT, FindObjectsSortMode.None).Cast<Component>())
            { nSp++; if (Stand(sp.transform.position, sp.transform, out var why)) spOk++; else ng.Add($"{sp.name}({why})"); }
            // 5. クリックの線(2026-12-20 指示 20261220150500133「座れないのか？」「エレベーターも使えないじゃないか」): 人がクリックする時と同じく、
            //   前に立った目の所から線を引き、最初に当たるのがその椅子・ボタンの当たり判定か(手前の壁や家具・板に当たっていないか)。前の確かめは仕掛けの設定だけを数え、クリックが届くかを見ていなかった
            int cBtn = 0, cBtnOk = 0, cSeat = 0, cSeatOk = 0;
            if (trigT != null) foreach (var t in UnityEngine.Object.FindObjectsByType(trigT, FindObjectsSortMode.None).Cast<Component>())
            {
                if (!t.name.StartsWith("LiftBtn") && !t.name.StartsWith("LiftDoor_")) continue; cBtn++;
                var col = t.GetComponent<Collider>(); if (col == null) { ng.Add($"{t.name}(クリック: 当たり判定なし)"); continue; }
                Vector3 to = col.bounds.center, eye = to + t.transform.forward * 1.0f;
                if (Click(eye, to, t.transform, out var hit)) cBtnOk++; else ng.Add($"{t.name}(クリックが {hit} に当たる)");
            }
            if (ridT != null) foreach (var r in UnityEngine.Object.FindObjectsByType(ridT, FindObjectsSortMode.None).Cast<Component>())
            {
                cSeat++; var col = r.GetComponent<Collider>(); if (col == null) continue;
                // 人は前・後ろ・左右のどこからでも押せる。どれか1つの向きから届けばよい(前が机の食堂の椅子など)
                Vector3 to = col.bounds.center; string hit = ""; bool okc = false;
                foreach (var dv in new[] { r.transform.forward, -r.transform.forward, r.transform.right, -r.transform.right })
                    if (Click(to + dv * 1.2f + Vector3.up * .9f, to, r.transform, out hit)) { okc = true; break; }
                if (okc) cSeatOk++; else ng.Add($"{r.name}(クリックがどの向きからも {hit} に当たる)");
            }
            sb.Append($" / クリックの線: ボタン {cBtn}(届く {cBtnOk})・席 {cSeat}(届く {cSeatOk})");
            // 2026-12-20 指示 20261220160000138「椅子に座る判定がない」: 使えたボタンと使えない椅子の設定を並べる(層・当たり判定の種類と大きさ・Item の有無)。直しの前の比べ
            var r0 = ridT != null ? UnityEngine.Object.FindObjectsByType(ridT, FindObjectsSortMode.None).Cast<Component>().FirstOrDefault() : null;
            var b0 = trigT != null ? UnityEngine.Object.FindObjectsByType(trigT, FindObjectsSortMode.None).Cast<Component>().FirstOrDefault(x => x.name.StartsWith("LiftBtn")) : null;
            var itT = T("ClusterVR.CreatorKit.Item.Implements.Item");
            sb.Append($"\n  ボタンと席の比べ: 層 ボタン {Lay(b0)}・席 {Lay(r0)} / 当たり判定 ボタン {ColS(b0)}・席 {ColS(r0)} / Item ボタン {(b0 != null && itT != null && b0.GetComponent(itT) != null)}・席 {(r0 != null && itT != null && r0.GetComponent(itT) != null)} / 席の層の数 " +
                (ridT != null ? string.Join(",", UnityEngine.Object.FindObjectsByType(ridT, FindObjectsSortMode.None).Cast<Component>().GroupBy(x => LayerMask.LayerToName(x.gameObject.layer)).Select(g => $"{g.Key} {g.Count()}")) : "-"));
            sb.Append($" / 出現場所 {nSp}(立てる {spOk}) / だめ {ng.Count}");
            // 送る先と受け手の種類(CCK の列挙の名前をそのまま。押した人がワープするには ボタン=Owner・ワープ=Player の組)
            var t0 = trigT != null ? UnityEngine.Object.FindObjectsByType(trigT, FindObjectsSortMode.None).Cast<Component>().FirstOrDefault(x => x.name.StartsWith("LiftBtn")) : null;
            var w0 = warpT != null ? UnityEngine.Object.FindObjectsByType(warpT, FindObjectsSortMode.None).Cast<Component>().FirstOrDefault() : null;
            if (t0 != null && w0 != null)
            {
                var tp = new SerializedObject(t0).FindProperty("triggers").GetArrayElementAtIndex(0).FindPropertyRelative("target"); var wp = new SerializedObject(w0).FindProperty("key.target");
                sb.Append($"\n  ボタンの送る先: {tp.enumNames[tp.enumValueIndex]}({tp.intValue}、画面の名前 {tp.enumDisplayNames[tp.enumValueIndex]}、選べる名前 {string.Join(",", tp.enumNames)})・ワープの受け手: {wp.enumNames[wp.enumValueIndex]}({wp.intValue}、選べる名前 {string.Join(",", wp.enumNames)})");
            }
            if (ng.Count > 0) sb.Append("\n  だめな所(先頭 12): " + string.Join(" / ", ng.Take(12)));
            // 2026-12-27 指示 20261227161100260: 新しいワールドの試しで「SpawnPoint(床なし)」が出た。組み立ての当たり判定の数と、出現場所の真下に何が当たるかを出す(原因を回の報告だけで読む)
            sb.Append("\n  " + SpaceHotelBuilder.CollisionReport + $" / シーンの当たり判定 {UnityEngine.Object.FindObjectsByType<Collider>(FindObjectsSortMode.None).Length} 個");
            foreach (var mb in UnityEngine.Object.FindObjectsByType<MonoBehaviour>(FindObjectsSortMode.None))
            {
                if (mb == null || mb.GetType().Name != "SpawnPoint") continue;
                var sp = mb.transform.position; var hs = Physics.RaycastAll(sp + Vector3.up * 50f, Vector3.down, 100f, ~0, QueryTriggerInteraction.Ignore);
                sb.Append($"\n  出現場所 {sp.x:0.00},{sp.y:0.00},{sp.z:0.00} の真上 50 m から下へ当たる物: " + (hs.Length == 0 ? "なし" : string.Join(" / ", hs.OrderBy(h => h.distance).Take(4).Select(h => $"{h.collider.name} y={h.point.y:0.00}"))));
            }
            return sb.ToString();
        }

        // 撮る所の一覧: tools/cluster/shots.txt の「名前 カメラx y z 見る所x y z」(Unity の世界の座標。scene.json の値なら z を反転)。
        //   撮り方は Diag と同じ(800×450・画角 64・全体の後処理あり・16bit の的を sRGB に直す: CLAUDE.md・selftest 7m)
        static void Shots(StringBuilder rep, string dir)
        {
            var f = new[] { Path.GetFullPath("../../tools/cluster/shots.txt"), "/work/tools/cluster/shots.txt" }.FirstOrDefault(File.Exists);   // Unity の今のフォルダは /work/.ci/cluster-向け
            if (f == null) return;
            var go = new GameObject("_ShotCam"); var cam = go.AddComponent<Camera>(); cam.allowHDR = true; cam.nearClipPlane = .05f; cam.farClipPlane = 6000; cam.fieldOfView = 64;
#if UNITY_POST_PROCESSING_STACK_V2
            var ids = AssetDatabase.FindAssets("t:PostProcessResources");
            if (ids.Length > 0)
            {
                var res = AssetDatabase.LoadAssetAtPath<UnityEngine.Rendering.PostProcessing.PostProcessResources>(AssetDatabase.GUIDToAssetPath(ids[0]));
                var pl = go.AddComponent<UnityEngine.Rendering.PostProcessing.PostProcessLayer>(); pl.Init(res);
                int pp = LayerMask.NameToLayer("PostProcessing"); pl.volumeLayer = pp >= 0 ? (1 << pp) : 1; pl.volumeTrigger = go.transform;
            }
#endif
            const int W = 800, H = 450;
            var rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGBHalf) { antiAliasing = 1 }; cam.targetTexture = rt;
            var ft = new Texture2D(W, H, TextureFormat.RGBAFloat, false, true); var tex = new Texture2D(W, H, TextureFormat.RGB24, false);
            int n = 0;
            foreach (var line in File.ReadAllLines(f))
            {
                var w = line.Split('#')[0].Split(new[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries);
                if (w.Length != 7) continue;
                var v = w.Skip(1).Select(x => float.Parse(x, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
                go.transform.position = new Vector3(v[0], v[1], v[2]); go.transform.LookAt(new Vector3(v[3], v[4], v[5]));
                cam.Render(); cam.Render();   // 後処理の明るさ合わせが1回目で落ち着かないことがあるので2回描く
                RenderTexture.active = rt; ft.ReadPixels(new Rect(0, 0, W, H), 0, 0); ft.Apply();
                var px = ft.GetPixels();
                for (int k = 0; k < px.Length; k++) px[k] = new Color(Mathf.LinearToGammaSpace(Mathf.Clamp01(px[k].r)), Mathf.LinearToGammaSpace(Mathf.Clamp01(px[k].g)), Mathf.LinearToGammaSpace(Mathf.Clamp01(px[k].b)), 1);
                tex.SetPixels(px); tex.Apply();
                File.WriteAllBytes(Path.Combine(dir, $"shot_{w[0]}.jpg"), tex.EncodeToJPG(90)); n++;
            }
            RenderTexture.active = null; cam.targetTexture = null; UnityEngine.Object.DestroyImmediate(go); rt.Release();
            rep.AppendLine($"撮った画: {n} 枚(tools/cluster/shots.txt)");
        }
        public static void Check()
        {
            var t0 = DateTime.Now; var rep = new StringBuilder(); string status = "ng";
            var ss = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "宇宙ホテルSS");
            var dir = Path.Combine(ss, "Unity_cluster"); Directory.CreateDirectory(dir);
            var outDir = Environment.GetEnvironmentVariable("CI_OUT");
            var plat = (Environment.GetEnvironmentVariable("CLUSTER_PLATFORM") ?? "windows").Trim().ToLowerInvariant();
            var venueId = Environment.GetEnvironmentVariable("CLUSTER_VENUE_ID");
            if (string.IsNullOrEmpty(venueId)) venueId = "spacehotelcheck";   // 確かめの回は仮の名前(上げないので登録しない)
            rep.AppendLine($"cluster に上げる前の確かめ(上げない): 向け {plat} / 名前 {venueId} / Unity {Application.unityVersion}");
            try
            {
                if (PlayerSettings.colorSpace != ColorSpace.Linear) throw new Exception("色空間が Linear ではない(Prepare が要る)");
                var spT = T("ClusterVR.CreatorKit.World.Implements.SpawnPoints.SpawnPoint");
                var dhT = T("ClusterVR.CreatorKit.World.Implements.DespawnHeights.DespawnHeight");
                var vvT = T("ClusterVR.CreatorKit.Editor.Validator.VenueValidator");
                var exT = T("ClusterVR.CreatorKit.Editor.Builder.AssetExporter");
                var lcT = T("ClusterVR.CreatorKit.Editor.ProjectSettings.LayerCorrector");
                if (spT == null || dhT == null || vvT == null || exT == null) throw new Exception("Creator Kit の型が見つからない(パッケージが入っていない)");

                // 1. 新しい空のシーン(MainCamera の札のカメラが入らないように Empty)
                EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
                new GameObject("SpawnPoint").AddComponent(spT);   // 種類は既定の Entrance。場所は Builder の PlaceSpawn が見本の出現 (0,0,-29) に動かす
                var dh = new GameObject("DespawnHeight"); dh.AddComponent(dhT);
                // 2026-12-15 [色] 指示 20261215121400073「星や流れ星はどこ行った」: cluster のカメラは既定で 1000 m までしか描かない
                //   (https://docs.cluster.mu/creatorkit/en/world-components/world-runtime-setting の Far Plane 既定 1000)。
                //   見本の空(星と太陽を描く球)は半径 3000(script.js 56 行)、遠くの星は 1309 m(1568 行)で、描かれていなかった。
                //   見本のカメラと同じ近く .05・遠く 6000(script.js 27 行 PerspectiveCamera(64, …, .05, 6000))にする。近くは CCK の範囲 .01〜.1 の中
                var wrT = T("ClusterVR.CreatorKit.World.Implements.WorldRuntimeSetting.WorldRuntimeSetting");
                if (wrT == null) throw new Exception("WorldRuntimeSetting の型が見つからない");
                var wr = new GameObject("WorldRuntimeSetting").AddComponent(wrT);
                var so = new SerializedObject(wr);
                so.FindProperty("useCustomClippingPlanes").boolValue = true;
                so.FindProperty("nearPlane").floatValue = NEAR; so.FindProperty("farPlane").floatValue = FAR;
                so.ApplyModifiedPropertiesWithoutUndo();
                rep.AppendLine($"カメラの描く範囲: {so.FindProperty("nearPlane").floatValue} m から {so.FindProperty("farPlane").floatValue} m(見本と同じ。cluster の既定は 1000 m まで)");
                EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene(), SpaceHotelBuilder.SCENE_PATH);
                var tb = DateTime.Now;
                SpaceHotelBuilder.Build();
                rep.AppendLine($"作る: {(DateTime.Now - tb).TotalSeconds:0} 秒");
                rep.Append(SpaceHotelBuilder.LastTimes);   // 段ごとの時間(指示 20261221151900179)
                // 2026-12-21 指示 20261221192400186「エレベーターの表示はできた？みせてよ」・20261221192500187「椅子の向きは全部治った？」:
                //   tools/cluster/shots.txt に書いた所を、組み立てた本番の場面で Windows の回だけ撮る(別の組み立てを回さない)。shot_名前.jpg は cluster-check.yml が docs/debug/ci まで写す
                if (plat == "windows") Shots(rep, dir);
                if (GameObject.Find("SpaceHotel_1F") == null && UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None).Length == 0)
                    throw new Exception("Builder が何も作らなかった");

                // 2026-12-15 [色] BGM が入ったかを書く(指示 20261215081600066。バンドルを手元で開けないため、ここで数える)
                foreach (var au in UnityEngine.Object.FindObjectsByType<AudioSource>(FindObjectsSortMode.None))
                {
                    var ai = au.clip != null ? AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(au.clip)) as AudioImporter : null;
                    rep.AppendLine($"音: {au.gameObject.name} / {(au.clip != null ? au.clip.name + " " + au.clip.length.ToString("0.0") + " 秒" : "音なし")} / くり返し {au.loop} / 起動で鳴る {au.playOnAwake} / 2D {(au.spatialBlend == 0f)} / 音量 {au.volume:0.00} / 読み方 {(ai != null ? ai.defaultSampleSettings.loadType.ToString() : "?")}");
                }
                if (UnityEngine.Object.FindObjectsByType<AudioSource>(FindObjectsSortMode.None).Length == 0) rep.AppendLine("音: なし");
                rep.AppendLine(SpaceHotelBuilder.SeatReport);
                rep.AppendLine(SpaceHotelBuilder.LiftReport);
                rep.AppendLine(PlayCheck());   // 2026-12-20 指示 20261220132600127「clusterでの確認も自動化できないか？」: 上げる前に、座る・降りる・ボタン・ワープ・動く物を数で確かめる
                rep.AppendLine(Stats());   // 2026-12-15 [色] 質問「ワールドのオブジェクト数はどれくらい」・指示 20261215121400077「重い」: 実測の数   // 2026-12-15 [2F〜7F] 座れる椅子の数(指示 20261215090800068)

                // 2. 落ちた時の高さ: 建物(1000 m を超える空・地球は除く)の一番下から 20 m 下
                var rs = UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None).Where(r => r.bounds.size.magnitude <= 1000).ToArray();
                float minY = rs.Length > 0 ? rs.Min(r => r.bounds.min.y) : 0;
                dh.transform.position = new Vector3(0, minY - 20, 0);
                rep.AppendLine($"落ちた時の高さ: {minY - 20:0.0} m(建物の一番下 {minY:0.0} m の 20 m 下。見当)");
                lcT?.GetMethod("CorrectLayer", BindingFlags.Public | BindingFlags.Static)?.Invoke(null, null);
                EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());
                EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene());

                // 3. CCK の検査(アップロードの画面と同じ ValidateVenue。ベータ機能は使わない)
                var vargs = new object[] { false, null, null };
                bool ok = (bool)vvT.GetMethod("ValidateVenue", BindingFlags.Public | BindingFlags.Static).Invoke(null, vargs);
                var bad = vargs[2] as GameObject[];
                rep.AppendLine($"CCK の検査: {(ok ? "通った" : "通らない")} {vargs[1]}");
                if (!ok && bad != null && bad.Length > 0) rep.AppendLine("  引っかかった物: " + string.Join(", ", bad.Take(20).Select(g => g != null ? g.name : "?")));
                if (!ok) throw new Exception("CCK の検査が通らない");

                // 4. CCK の組み立て(この向けだけ。1つの Docker の Unity には1つの向けしか入っていない)
                var te = DateTime.Now;
                var info = exT.GetMethod("ExportCurrentSceneResource", BindingFlags.Public | BindingFlags.Static)
                    .Invoke(null, new object[] { venueId, plat == "windows", plat == "mac", plat == "ios", plat == "android" });
                rep.AppendLine($"組み立て: {(DateTime.Now - te).TotalSeconds:0} 秒");
                var plats = (System.Collections.IEnumerable)info.GetType().GetField("PlatformInfos").GetValue(info);
                long total = 0; int n = 0;
                foreach (var p in plats)
                {
                    var main = p.GetType().GetField("MainSceneInfo").GetValue(p);
                    var path = (string)main.GetType().GetField("BuiltAssetBundlePath").GetValue(main);
                    var target = p.GetType().GetField("BuildTarget").GetValue(p);
                    var len = File.Exists(path) ? new FileInfo(path).Length : -1;
                    rep.AppendLine($"  {target}: {len / 1048576.0:0.0} MB({Path.GetFileName(path)})");
                    if (len > 0)
                    {
                        total += len; n++;
                        if (!string.IsNullOrEmpty(outDir)) { var bd = Path.Combine(outDir, "bundles", target.ToString()); Directory.CreateDirectory(bd); File.Copy(path, Path.Combine(bd, Path.GetFileName(path)), true); }
                    }
                }
                if (n == 0) throw new Exception("組み立てた物が無い");
                status = "ok";
                rep.AppendLine($"合計 {total / 1048576.0:0.0} MB・{n} 個");
            }
            catch (Exception e)
            {
                var ie = e is TargetInvocationException && e.InnerException != null ? e.InnerException : e;
                rep.AppendLine("止まった: " + ie.GetType().Name + ": " + ie.Message);
                Debug.LogError("[宇宙ホテル cluster] " + ie);
            }
            rep.AppendLine($"全体: {(DateTime.Now - t0).TotalSeconds:0} 秒 / 結果: {status}");
            File.WriteAllText(Path.Combine(dir, "cluster_report.txt"), rep.ToString(), Encoding.UTF8);
            File.WriteAllText(Path.Combine(ss, "run_diag_done.txt"), $"{DateTime.Now:yyyy-MM-dd HH:mm:ss} 終わり({status})");
            Debug.Log("[宇宙ホテル cluster]\n" + rep);
        }
    }
}
