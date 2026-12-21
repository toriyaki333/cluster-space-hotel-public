// 宇宙ホテル: cluster に上げる(2026-12-15 [色]、指示 20261215071500063「クラスターへのアップロードまでやって欲しい」・
//   20261215071800064「アップロードの際は非公開にしといてね」)。.github/workflows/cluster-upload.yml だけが使う。
// 守ること(README・selftest 7g が見張る):
//   - 回すのはユーザーの「上げて」の後だけ(tools/cluster/upload.env の UPLOAD=1 と、その指示の番号の行)
//   - 上げる先は新しく登録したワールド(既存のワールドを上書きしない。上げ直しは同じ回の ID を upload.env で渡す)。
//     ワールドの名前・説明・公開の設定は変えない。サムネイルが無い時だけ PatchVenueSettingService で付け、名前と説明は
//     ワールドの今の物をそのまま渡す(selftest cluster_upload_guard が見張る。上げたワールドは公開されず、作った人だけが入れる:
//      https://docs.cluster.mu/creatorkit/world/publish/ 「アップロードしたワールドは公開前状態で、自分だけが入場できるワールドになっています。」
//      公開は cluster のワールド管理画面の「公開する」を人が押した時だけ)
//   - 本番の上げ(isPreview false)、ベータ機能は使わない(isBeta false)
//   - トークンは GitHub の Secrets の CLUSTER_ACCESS_TOKEN から環境変数で受け取り、どこにも書かない
// 入口(どれも -quit なしで起こし、終わったら EditorApplication.Exit する。CCK の通信は async のため):
//   Register: 自分のグループ(一覧の最初)に新しいワールドを登録し、ワールドの ID とグループの ID を cluster_ids.txt に書く
//   Upload:   建物を作り直し(ワールドの説明を作るため)、4 つの向けの組み立てた物(CLUSTER_BUNDLES_DIR/向け/ID)を、
//             Register で作ったワールドに上げる
// CCK の型はリフレクションで呼ぶ(tools/compile-check は CCK なしでコンパイルするため)。
// 出どころ: CCK 3.4.0 の Editor/Window/VenueUpload/SideMenuVenueList.cs(新しいワールド)・UploadVenueViewModel.cs(上げる順)
using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using System.Threading;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace SpaceHotel
{
    public static class SpaceHotelClusterUpload
    {
        const BindingFlags PS = BindingFlags.Public | BindingFlags.Static;
        static Type T(string full) =>
            AppDomain.CurrentDomain.GetAssemblies().Select(a => a.GetType(full, false)).FirstOrDefault(x => x != null);
        static object Prop(object o, string n) => o.GetType().GetProperty(n).GetValue(o);
        static string Dir { get { var d = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "宇宙ホテルSS", "Unity_cluster"); Directory.CreateDirectory(d); return d; } }
        static readonly StringBuilder rep = new StringBuilder();
        static DateTime t0;
        static string Token()
        {
            var t = Environment.GetEnvironmentVariable("CLUSTER_ACCESS_TOKEN");
            if (string.IsNullOrEmpty(t)) throw new Exception("cluster のトークンがありません(GitHub の Secrets の CLUSTER_ACCESS_TOKEN)");
            return t;
        }
        static string Api(string n) => "ClusterVR.CreatorKit.Editor.Api." + n;

        // async の Task を、Unity の更新のたびに見て待つ(batchmode では await の続きが更新で回る)
        static void Wait(object task, Action<object> then)
        {
            var tk = (System.Threading.Tasks.Task)task;
            EditorApplication.CallbackFunction f = null;
            f = () =>
            {
                if ((DateTime.Now - t0).TotalMinutes > 50) { EditorApplication.update -= f; End("ng", new Exception("50 分で終わらない")); return; }
                if (!tk.IsCompleted) return;
                EditorApplication.update -= f;
                if (tk.IsFaulted || tk.IsCanceled) { End("ng", (Exception)tk.Exception ?? new Exception("取り消された")); return; }
                object r = null; try { r = tk.GetType().GetProperty("Result")?.GetValue(tk); } catch { } // 結果の無い Task もある
                try { then(r); }
                catch (Exception e) { End("ng", e); }
            };
            EditorApplication.update += f;
        }

        static void End(string status, Exception e = null)
        {
            if (e != null)
            {
                var ie = e is TargetInvocationException && e.InnerException != null ? e.InnerException : e;
                var msg = ie.GetType().Name + ": " + ie.Message;
                var tok = Environment.GetEnvironmentVariable("CLUSTER_ACCESS_TOKEN");
                if (!string.IsNullOrEmpty(tok) && tok.Length >= 3) msg = msg.Replace(tok, "***");
                rep.AppendLine("止まった: " + msg);
            }
            rep.AppendLine($"全体: {(DateTime.Now - t0).TotalSeconds:0} 秒 / 結果: {status}");
            File.WriteAllText(Path.Combine(Dir, "cluster_report.txt"), rep.ToString(), Encoding.UTF8);
            File.WriteAllText(Path.Combine(Dir, "..", "run_diag_done.txt"), $"{DateTime.Now:yyyy-MM-dd HH:mm:ss} 終わり({status})");
            Debug.Log("[宇宙ホテル cluster]\n" + rep);
            EditorApplication.Exit(status == "ok" ? 0 : 1);
        }

        // ---------- 新しいワールドを登録する ----------
        public static void Register()
        {
            t0 = DateTime.Now; rep.AppendLine("cluster: 新しいワールドを登録する");
            try
            {
                var tok = Token();
                var api = T(Api("RPC.APIServiceClient"));
                Wait(api.GetMethod("GetGroups", PS).Invoke(null, new object[] { tok, CancellationToken.None }), groups =>
                {
                    var list = ((IEnumerable)Prop(groups, "List")).Cast<object>().ToList();
                    if (list.Count == 0) throw new Exception("グループがありません");
                    var g = list[0];   // CCK の画面と同じく、並べた最初(自分のグループ)
                    var gid = (string)Prop(Prop(g, "Id"), "Value");
                    rep.AppendLine($"グループ: {Prop(g, "Name")}(全部で {list.Count} 個のうち最初)");
                    var name = Environment.GetEnvironmentVariable("CLUSTER_WORLD_NAME"); if (string.IsNullOrEmpty(name)) name = "宇宙ホテル(試し)";
                    var payload = Activator.CreateInstance(T(Api("Venue.PostNewVenuePayload")), name, "宇宙ホテルの試し。非公開のまま", gid, false);
                    Wait(api.GetMethod("PostRegisterNewVenue", PS).Invoke(null, new object[] { payload, tok, CancellationToken.None }), venue =>
                    {
                        var vid = (string)Prop(Prop(venue, "VenueId"), "Value");
                        rep.AppendLine($"登録した: 「{Prop(venue, "Name")}」");
                        var o = Environment.GetEnvironmentVariable("CI_OUT");
                        File.WriteAllText(Path.Combine(string.IsNullOrEmpty(o) ? Dir : o, "cluster_ids.txt"), $"VENUE={vid}\nGROUP={gid}\n");
                        End("ok");
                    });
                });
            }
            catch (Exception e) { End("ng", e); }
        }

        // ---------- 4 つの向けの組み立てた物を、登録したワールドに上げる ----------
        public static void Upload()
        {
            t0 = DateTime.Now; rep.AppendLine("cluster: 登録したワールドに上げる(非公開のまま)");
            try
            {
                var tok = Token();
                var vid = Environment.GetEnvironmentVariable("CLUSTER_VENUE_ID");
                var gid = Environment.GetEnvironmentVariable("CLUSTER_GROUP_ID");
                var bdir = Environment.GetEnvironmentVariable("CLUSTER_BUNDLES_DIR");
                if (string.IsNullOrEmpty(vid) || string.IsNullOrEmpty(gid) || string.IsNullOrEmpty(bdir)) throw new Exception("ワールドの ID・グループ・組み立てた物の場所のどれかが無い");

                // 組み立てた物(4 つの向けがそろっていなければ上げない。CCK の本番の上げは 4 つ要る)
                var exB = "ClusterVR.CreatorKit.Editor.Builder.";
                var sceneT = T(exB + "ExportedSceneInfo"); var platT = T(exB + "ExportedPlatformAssetInfo"); var infoT = T(exB + "ExportedAssetInfo");
                var subT = typeof(System.Collections.Generic.List<>).MakeGenericType(sceneT);
                var vaT = typeof(System.Collections.Generic.List<>).MakeGenericType(T(exB + "ExportedVenueAssetInfo"));
                var plats = (IList)Activator.CreateInstance(typeof(System.Collections.Generic.List<>).MakeGenericType(platT));
                foreach (var bt in new[] { BuildTarget.StandaloneWindows, BuildTarget.StandaloneOSX, BuildTarget.iOS, BuildTarget.Android })
                {
                    var p = Path.Combine(bdir, bt.ToString(), vid);
                    if (!File.Exists(p)) throw new Exception($"{bt} の組み立てた物が無い");
                    rep.AppendLine($"  {bt}: {new FileInfo(p).Length / 1048576.0:0.0} MB");
                    var main = Activator.CreateInstance(sceneT, p, new string[0]);
                    plats.Add(Activator.CreateInstance(platT, bt, main, Activator.CreateInstance(subT), Activator.CreateInstance(vaT)));
                }
                var info = Activator.CreateInstance(infoT, plats);

                // ワールドの説明(WorldDescriptor)は今のシーンから作る(CCK の画面と同じ)。建物を作り直す
                EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
                new GameObject("SpawnPoint").AddComponent(T("ClusterVR.CreatorKit.World.Implements.SpawnPoints.SpawnPoint"));
                var dh = new GameObject("DespawnHeight"); dh.AddComponent(T("ClusterVR.CreatorKit.World.Implements.DespawnHeights.DespawnHeight"));
                EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene(), SpaceHotelBuilder.SCENE_PATH);
                SpaceHotelBuilder.Build();
                var desc = T(exB + "WorldDescriptorCreator").GetMethod("Create", PS).Invoke(null, new object[] { EditorSceneManager.GetActiveScene() });
                var rp = (string)T("ClusterVR.CreatorKit.Editor.Window.VenueUpload.RenderPipelinePresetIdProvider").GetMethod("GetRenderPipelinePresetId", PS).Invoke(null, null);
                var ids = (string[])T("ClusterVR.CreatorKit.Editor.VenueInfo.VenueInfoConstructor").GetMethod("FindDisplayItemIds", PS).Invoke(null, null);

                // 登録したワールドを、グループのワールドの一覧から取る(上書きを避けるため、ID が一致する物だけ)
                var api = T(Api("RPC.APIServiceClient"));
                var g = Activator.CreateInstance(T(Api("Venue.GroupID")), gid);
                Wait(api.GetMethod("GetGroupVenues", PS).Invoke(null, new object[] { g, tok, CancellationToken.None }), venues =>
                {
                    var venue = ((IEnumerable)Prop(venues, "List")).Cast<object>().FirstOrDefault(v => (string)Prop(Prop(v, "VenueId"), "Value") == vid);
                    if (venue == null) throw new Exception("登録したワールドが一覧に無い");
                    rep.AppendLine($"上げる先: 「{Prop(venue, "Name")}」(登録した物、ID が一致)");
                    Action up = () =>
                    {
                        // isBeta false・isPreview false(本番の上げ。公開はしない)
                        var svc = Activator.CreateInstance(T(Api("RPC.UploadVenueService")), tok, venue, desc, false, false, ids ?? new string[0], rp, info);
                        Wait(svc.GetType().GetMethod("RunAsync").Invoke(svc, new object[] { CancellationToken.None }), done =>
                        {
                            rep.AppendLine("上げた(cluster の返事を受け取った)。ワールドは公開していない");
                            // 2026-12-21 指示 20261221141300177「テスト用にアップロードしといて」: upload.env の TEST=1 の時だけ、
                            //   通常の上げの後に同じ組み立てを「テスト用にアップロードする」でも上げる(CCK 2.14.0 から。
                            //   出どころ: creator.cluster.mu/2024/05/24/testspace/「一度でも通常のアップロードを行なっている必要」)。
                            //   CCK の引数の名前を読み、5 つ目が Preview の物でなければ上げない(当てずっぽうで true を渡さない)
                            if (Environment.GetEnvironmentVariable("SPACEHOTEL_TEST_UPLOAD") != "1") { End("ok"); return; }
                            var ct = T(Api("RPC.UploadVenueService")).GetConstructors().FirstOrDefault(c => c.GetParameters().Length == 8);
                            var pn = ct == null ? new string[0] : ct.GetParameters().Select(q => q.Name).ToArray();
                            rep.AppendLine("テスト用: CCK の引数 " + string.Join(",", pn));
                            if (pn.Length != 8 || pn[4].IndexOf("Preview", StringComparison.OrdinalIgnoreCase) < 0 || pn[3].IndexOf("Beta", StringComparison.OrdinalIgnoreCase) < 0)
                            { rep.AppendLine("テスト用: 上げない(引数の名前が CCK 3.4.0 の形と違う)"); End("ng テスト用の引数が違う"); return; }
                            var tsv = Activator.CreateInstance(T(Api("RPC.UploadVenueService")), tok, venue, desc, false, true, ids ?? new string[0], rp, info);
                            Wait(tsv.GetType().GetMethod("RunAsync").Invoke(tsv, new object[] { CancellationToken.None }), _ =>
                            {
                                rep.AppendLine("テスト用: 上げた(" + pn[4] + "=true、cluster の返事を受け取った)");
                                End("ok");
                            });
                        });
                    };
                    // サムネイル: cluster は無いワールドへの上げを断る(2026-12-15 r3「venue thumbnail is required」。
                    //   CCK 3.4.0 UploadVenueView.cs IsVenueUploadSettingValid と同じ前提)。無い時だけ、CCK の画面の
                    //   EditVenueViewModel.cs と同じ PatchVenueSettingService で付ける。名前・説明はワールドの今の物をそのまま渡す
                    //   (送る中身は名前・説明・サムネイルの3つだけで、公開の設定は無い: Api/Venue/PatchVenuePayload.cs)
                    var has = ((IEnumerable)Prop(venue, "ThumbnailUrls") ?? new object[0]).Cast<object>().Any(u => u != null && !string.IsNullOrEmpty((string)Prop(u, "Url")));
                    if (has) { rep.AppendLine("サムネイル: もうある"); up(); return; }
                    var th = Environment.GetEnvironmentVariable("CLUSTER_THUMBNAIL");
                    if (string.IsNullOrEmpty(th) || !File.Exists(th)) throw new Exception("サムネイルの絵(CLUSTER_THUMBNAIL)が無い");
                    var urls = Activator.CreateInstance(typeof(System.Collections.Generic.List<>).MakeGenericType(T(Api("Venue.ThumbnailUrl"))));
                    var ps = Activator.CreateInstance(T(Api("RPC.PatchVenueSettingService")), tok, venue, Prop(venue, "Name"), Prop(venue, "Description"), urls, th);
                    Wait(ps.GetType().GetMethod("RunAsync").Invoke(ps, new object[] { CancellationToken.None }), _ =>
                    {
                        rep.AppendLine($"サムネイルを付けた: {Path.GetFileName(th)} {new FileInfo(th).Length / 1024} KB(名前・説明は変えていない)");
                        up();
                    });
                });
            }
            catch (Exception e) { End("ng", e); }
        }
    }
}
