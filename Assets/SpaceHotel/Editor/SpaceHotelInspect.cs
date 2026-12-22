// 宇宙ホテル 仕上げの総点検(2026-12-23 指示 20261223071400230 本人「ちゃんと繰り返しになる作業はバッチにしたやんな？」「機械的な再発防止しろ」)。
// 本人が cluster で見つける前に、全階を機械で回って気になる所を数え、一覧1枚(inspect.md、60 行まで)と全部の行(inspect_all.tsv)を出す。直さない。
// GitHub の Unity(.github/workflows/inspect.yml → tools/ci/unity_diag.sh の CI_METHOD = SpaceHotel.SpaceHotelInspect.RunCi)で回す。Claude は一覧を読むだけ。
// 数える物(どれも見当。直す前に一覧の場所を cluster か見本で確かめる):
//   ① 当たり判定なし: 人が触れる高さ・大きさ(床から -0.3〜1.6 m に下の面、高さ 0.4 m 以上、横 0.4 m 以上)の止まった形で、Builder の決まり
//      (不透明の std・ext 0・動かない、SpaceHotelBuilder の G.collide)で当たり判定が付かず、その場所にほかの当たり判定も無い物
//   ② めり込み: 差し渡し 3 m までの当たり判定の無い形(表示・飾り・小物)の、真ん中 60% の箱に壁・床・柱などの当たり判定が通っている物
//   ③ 浮いている: 差し渡し 0.1〜6 m の止まった形で、3 cm 広げた箱がほかのどの形の箱にも当たり判定にも触れていない物
//   ④ 裏返った面・抜けた面: 片面だけ描く材質で、面の向き(頂点の並び)と頂点の法線が逆の三角形が 2 割以上の形 / ほぼ閉じた形(縁の辺が 2% 以下)に穴がある形
//   ⑤ 止まった動き: Animator の動きを 0・1/3・2/3 の時刻にして、下の形が 1 mm も動かない物(海の生き物・天球儀・カゴ)と、見本の動きのデータで動きの無い生き物
//   ⑥ カゴの無い階で開いた扉: 見本の動き(lift0・lift1)を 0.25 秒おきに見て、階の扉が 10° 以上開いている時にカゴがその階から 0.5 m より離れている階
//   ⑦ 外へ出られる所: 出てくる所とエレベーターの行き先から 1 m の升目で歩ける所を広げ(高さ 0.3・1.0・1.6 m の線が当たり判定に当たらなければ進める)、
//      隣の升目の下 80 m に何も無い(宇宙へ落ちる)所
// 調べた所: Unity の Physics.OverlapBox https://docs.unity3d.com/ScriptReference/Physics.OverlapBox.html ・Physics.CheckBox・Physics.Linecast(編集中も当たり判定に問い合わせられる)、
//   AnimationClip.SampleAnimation https://docs.unity3d.com/ScriptReference/AnimationClip.SampleAnimation.html (編集中に姿勢を作る。SpaceHotelChecker の MotionCheck と同じ形)
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace SpaceHotel
{
    public static class SpaceHotelInspect
    {
        const string DATA = "Assets/SpaceHotel/Data";
        static readonly float[] FL = { 0, 12, 19.5f, 27, 34.5f, 42, 49.5f };   // 階の床の高さ(見本 script.js 32 行、SpaceHotelFloors と同じ)
        static string SS => Environment.GetEnvironmentVariable("SPACEHOTEL_SS") is string s && s != "" ? s : Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "宇宙ホテルSS");
        static string OutDir => Path.Combine(SS, "Unity_inspect");

        // ---- 書き出しの形(SpaceHotelBuilder・tools/export/to_unity.py と同じ項目のうち、使う物だけ) ----
        [Serializable] class Geo { public int pos, vn, nor, idx, inum; }
        [Serializable] class Mat { public string kind; public int blend, side; }
        [Serializable] class Draw { public int k, g, m; public float[] M; public int s, c, ext; public int an = -1; }
        [Serializable] class Ch { public float[] t, v; }
        [Serializable] class AnimNode { public int par; public float[] p0; public float len; public string grp; public Ch[] ch; }
        [Serializable] class SceneData { public Geo[] geos; public Mat[] mats; public Draw[] draws; public AnimNode[] anim; }
        static SceneData S; static byte[] BIN;
        static float F(int ofs, int i) => BitConverter.ToSingle(BIN, ofs + 4 * i);
        static int I(int ofs, int i) => (int)BitConverter.ToUInt32(BIN, ofs + 4 * i);

        class Row { public string kind, floor, name, note; public Vector3 p; public float size; }
        static readonly List<Row> Rows = new List<Row>();
        static string Floor(float y) { int f = 0; for (int i = 0; i < FL.Length; i++) if (y >= FL[i] - .5f) f = i; return (f + 1) + "F"; }
        static void Add(string kind, Vector3 p, float size, string name, string note) => Rows.Add(new Row { kind = kind, floor = Floor(p.y), p = p, size = size, name = name, note = note });

        public static void RunCi()
        {
            var t0 = DateTime.Now; var tm = new StringBuilder();
            try { Run(tm); }
            catch (Exception e) { Directory.CreateDirectory(OutDir); File.WriteAllText(Path.Combine(OutDir, "inspect.md"), "総点検: 止まりました " + e, Encoding.UTF8); Debug.LogError("[宇宙ホテル] 総点検が止まりました: " + e); }
            Directory.CreateDirectory(SS);
            File.WriteAllText(Path.Combine(SS, "run_diag_done.txt"), $"{DateTime.Now:yyyy-MM-dd HH:mm:ss} 終わり({(DateTime.Now - t0).TotalSeconds:0.0} 秒)");
        }

        [MenuItem("宇宙ホテル/仕上げの総点検")]
        public static void RunMenu() { RunCi(); }

        static void Run(StringBuilder tm)
        {
            var t = DateTime.Now; Action<string> lap = n => { tm.AppendLine($"  {n}: {(DateTime.Now - t).TotalSeconds:0.0} 秒"); t = DateTime.Now; };
            Rows.Clear(); Directory.CreateDirectory(OutDir);
            // シーン: 保存した物が今の Builder で作った物なら開く。違えば作り直す(SpaceHotelFloors.Run と同じ)
            if (GameObject.Find("SpaceHotel_1F") == null && File.Exists(SpaceHotelBuilder.SCENE_PATH)) EditorSceneManager.OpenScene(SpaceHotelBuilder.SCENE_PATH);
            var root = GameObject.Find("SpaceHotel_1F"); string stamp = SpaceHotelBuilder.BuilderStamp(), was = "シーン無し";
            if (root != null) { was = "印なし"; foreach (var c in root.GetComponentsInChildren<Transform>(true)) if (c.name.StartsWith("BuiltBy_")) was = c.name.Substring(8); }
            if (root == null || was != stamp) { if (root != null) UnityEngine.Object.DestroyImmediate(root); SpaceHotelBuilder.Build(); root = GameObject.Find("SpaceHotel_1F"); }
            if (root == null) throw new Exception("シーンを作れませんでした");
            Physics.SyncTransforms(); lap("シーン");
            Load(); lap("見本のデータを読む");
            var box = DrawBoxes(); lap("形ごとの箱");
            Collidable(box); Embedded(box); Floating(box); lap("① 当たり判定 ② めり込み ③ 浮き");
            Faces(); lap("④ 面");
            Motion(root); lap("⑤ 動き");
            Doors(); lap("⑥ 扉");
            Exits(root); lap("⑦ 外へ出られる所");
            Write(tm);
        }

        static void Load()
        {
            using (var fs = File.OpenRead(DATA + "/scene.json.gz")) using (var gz = new GZipStream(fs, CompressionMode.Decompress)) using (var sr = new StreamReader(gz, Encoding.UTF8))
                S = JsonUtility.FromJson<SceneData>(sr.ReadToEnd());
            BIN = File.ReadAllBytes(DATA + "/geo.bin");
            if (BIN.Length > 2 && BIN[0] == 0x1f && BIN[1] == 0x8b)   // geo.bin は gzip(SpaceHotelBuilder の Gunzip と同じ)。1回目(r1)はそのまま読んで止まった
                using (var gz = new GZipStream(new MemoryStream(BIN), CompressionMode.Decompress)) using (var ms = new MemoryStream()) { gz.CopyTo(ms); BIN = ms.ToArray(); }
        }

        // 見本の行列(列の順) → Unity の世界の点(z を反転。SpaceHotelBuilder の ToM・Fz と同じ)
        static Vector3 W(float[] M, float x, float y, float z)
        {
            return new Vector3(M[0] * x + M[4] * y + M[8] * z + M[12], M[1] * x + M[5] * y + M[9] * z + M[13], -(M[2] * x + M[6] * y + M[10] * z + M[14]));
        }
        class DB { public int i; public Bounds b; public bool col, mov, opaque; public string kind; }
        static readonly Dictionary<int, Bounds> GeoLocal = new Dictionary<int, Bounds>();
        static List<DB> DrawBoxes()
        {
            var L = new List<DB>(); int nAnim = S.anim != null ? S.anim.Length : 0;
            for (int i = 0; i < S.draws.Length; i++)
            {
                var d = S.draws[i]; if (d.k != 0 || d.g < 0 || d.g >= S.geos.Length) continue;
                var g = S.geos[d.g]; if (g.vn <= 0) continue;
                Vector3 lo = Vector3.one * 1e9f, hi = -lo;
                for (int v = 0; v < g.vn; v++) { var p = W(d.M, F(g.pos, v * 3), F(g.pos, v * 3 + 1), F(g.pos, v * 3 + 2)); lo = Vector3.Min(lo, p); hi = Vector3.Max(hi, p); }
                var b = new Bounds((lo + hi) * .5f, hi - lo);
                if (b.size.magnitude > 400) continue;   // 空・地球など桁外れの物は外す
                var m = S.mats[d.m]; bool mov = d.an >= 0 && d.an < nAnim;
                L.Add(new DB { i = i, b = b, mov = mov, kind = m.kind, opaque = m.blend == 0, col = m.kind == "std" && d.ext == 0 && !mov });   // SpaceHotelBuilder の G.collide と同じ決まり
            }
            return L;
        }
        static string Nm(DB x) => $"形#{x.i}({x.kind}{(x.opaque ? "" : "・半透明")})";

        // ① 人が触れる大きさ・高さの形で、当たり判定が付かない物
        static void Collidable(List<DB> L)
        {
            foreach (var x in L)
            {
                if (x.col || x.mov) continue;
                var b = x.b; float fy = FloorY(b.min.y), rel = b.min.y - fy, h = b.size.y, wmax = Mathf.Max(b.size.x, b.size.z);
                if (rel < -.3f || rel > 1.6f || h < .4f || wmax < .4f || b.size.magnitude > 15) continue;
                // その場所にほかの当たり判定(見えない壁・家具の形)があれば触れても止まるので数えない
                var c = b.center; var e = b.extents * .8f; e.y = Mathf.Max(.05f, e.y * .8f);
                if (Physics.CheckBox(c, e, Quaternion.identity, ~0, QueryTriggerInteraction.Ignore)) continue;
                Add("①当たり判定なし", c, b.size.magnitude, Nm(x), $"高さ {h:0.0} m・横 {wmax:0.0} m・床から {rel:0.0} m");
            }
        }

        // ② 当たり判定の無い小さめの形の真ん中に、ほかの当たり判定が通っている物
        static void Embedded(List<DB> L)
        {
            foreach (var x in L)
            {
                if (x.col || x.mov || x.b.size.magnitude > 3 || x.b.size.magnitude < .05f) continue;
                var e = Vector3.Max(x.b.extents * .6f, Vector3.one * .01f);
                var hits = Physics.OverlapBox(x.b.center, e, Quaternion.identity, ~0, QueryTriggerInteraction.Ignore);
                if (hits.Length == 0) continue;
                Add("②めり込み", x.b.center, x.b.size.magnitude, Nm(x), "真ん中を通る当たり判定: " + string.Join("・", hits.Take(2).Select(h => h.name)));
            }
        }

        static int[] Cell(Vector3 v, float c) => new[] { Mathf.FloorToInt(v.x / c), Mathf.FloorToInt(v.y / c), Mathf.FloorToInt(v.z / c) };
        // ③ どの形にも当たり判定にも触れていない物(箱どうしで見る。升目 2 m で近い物だけ比べる)
        static void Floating(List<DB> L)
        {
            const float C = 2f; var grid = new Dictionary<long, List<DB>>();
            Func<int, int, int, long> key = (a, b, c) => ((long)(a + 4096) << 40) + ((long)(b + 4096) << 20) + (long)(c + 4096);
            foreach (var x in L)
            {
                int[] lo = Cell(x.b.min, C), hi = Cell(x.b.max, C);
                if ((hi[0] - lo[0]) * (hi[1] - lo[1]) * (hi[2] - lo[2]) > 400) continue;   // 大きい物(壁・床)は升目に入れず、下の当たり判定で見る
                for (int a = lo[0]; a <= hi[0]; a++) for (int b = lo[1]; b <= hi[1]; b++) for (int c = lo[2]; c <= hi[2]; c++)
                { long k = key(a, b, c); if (!grid.TryGetValue(k, out var l)) grid[k] = l = new List<DB>(); l.Add(x); }
            }
            foreach (var x in L)
            {
                float s = x.b.size.magnitude; if (x.mov || s < .1f || s > 6) continue;
                var bx = x.b; bx.Expand(.06f); bool touch = false;
                int[] lo = Cell(bx.min, C), hi = Cell(bx.max, C);
                for (int a = lo[0]; a <= hi[0] && !touch; a++) for (int b = lo[1]; b <= hi[1] && !touch; b++) for (int c = lo[2]; c <= hi[2] && !touch; c++)
                    if (grid.TryGetValue(key(a, b, c), out var l)) foreach (var o in l) if (o != x && o.b.Intersects(bx)) { touch = true; break; }
                if (touch) continue;
                if (!x.col && Physics.CheckBox(bx.center, bx.extents, Quaternion.identity, ~0, QueryTriggerInteraction.Ignore)) continue;   // 当たり判定の無い物は、壁・床の当たり判定に触れていれば数えない
                float gap = Physics.Raycast(new Vector3(bx.center.x, bx.min.y, bx.center.z), Vector3.down, out var hit, 80f) ? hit.distance : 80f;
                Add("③浮いている", x.b.center, s, Nm(x), $"下の床まで {gap:0.00} m・どの形にも触れていない");
            }
        }

        // ④ 片面の材質で頂点の並びと法線が逆の三角形が多い形 / ほぼ閉じた形の穴
        class FaceInfo { public float flip; public int bnd, edges, uses; public int first; public Vector3 p; public bool oneSide; }
        static void Faces()
        {
            var seen = new Dictionary<int, FaceInfo>();
            for (int i = 0; i < S.draws.Length; i++)
            {
                var d = S.draws[i]; if (d.k != 0 || d.g < 0) continue;
                var m = S.mats[d.m]; if (m.kind != "std" && m.kind != "stdT") continue;
                var g = S.geos[d.g]; if (g.idx < 0 || g.nor < 0 || g.inum < 36) continue;
                if (!seen.TryGetValue(d.g, out var r)) { r = GeoFaces(g); r.first = i; r.p = W(d.M, F(g.pos, 0), F(g.pos, 1), F(g.pos, 2)); seen[d.g] = r; }
                r.uses++; if (m.side == 0) r.oneSide = true;
            }
            foreach (var kv in seen)
            {
                var r = kv.Value;
                if (r.oneSide && r.flip >= .2f) Add("④裏返った面", r.p, 0, $"形#{r.first}(形の元#{kv.Key}、置き場所 {r.uses})", $"法線と逆向きの三角形 {r.flip * 100:0}%(片面だけ描く材質なので見えない)");
                else if (r.bnd > 0 && r.bnd <= r.edges * .02f) Add("④抜けた面", r.p, 0, $"形#{r.first}(形の元#{kv.Key}、置き場所 {r.uses})", $"ほぼ閉じた形に縁の辺 {r.bnd} 本(全 {r.edges} 本)");
            }
        }
        static FaceInfo GeoFaces(Geo g)
        {
            int nt = g.inum / 3, flip = 0; var id = new Dictionary<long, int>(); var vid = new int[g.vn];
            for (int v = 0; v < g.vn; v++)
            {   // 同じ位置の頂点を1つにまとめる(法線・模様で分かれた頂点を閉じた形として数えるため)
                long k = ((long)Mathf.RoundToInt(F(g.pos, v * 3) * 1000) * 73856093) ^ ((long)Mathf.RoundToInt(F(g.pos, v * 3 + 1) * 1000) * 19349663) ^ ((long)Mathf.RoundToInt(F(g.pos, v * 3 + 2) * 1000) * 83492791);
                if (!id.TryGetValue(k, out int q)) { q = id.Count; id[k] = q; } vid[v] = q;
            }
            var edge = new Dictionary<long, int>();
            for (int t = 0; t < nt; t++)
            {
                int a = I(g.idx, t * 3), b = I(g.idx, t * 3 + 1), c = I(g.idx, t * 3 + 2);
                if (a >= g.vn || b >= g.vn || c >= g.vn) continue;
                Vector3 pa = P(g, a), pb = P(g, b), pc = P(g, c), fn = Vector3.Cross(pb - pa, pc - pa), vn = N(g, a) + N(g, b) + N(g, c);
                if (fn.sqrMagnitude > 1e-12f && Vector3.Dot(fn, vn) < 0) flip++;
                int[] w = { vid[a], vid[b], vid[c] };
                for (int e = 0; e < 3; e++) { int u = w[e], x = w[(e + 1) % 3]; if (u == x) continue; long k = u < x ? ((long)u << 32) | (uint)x : ((long)x << 32) | (uint)u; edge[k] = edge.TryGetValue(k, out int n) ? n + 1 : 1; }
            }
            int bnd = edge.Values.Count(n => n == 1);
            return new FaceInfo { flip = nt > 0 ? (float)flip / nt : 0, bnd = bnd, edges = edge.Count };
        }
        static Vector3 P(Geo g, int v) => new Vector3(F(g.pos, v * 3), F(g.pos, v * 3 + 1), F(g.pos, v * 3 + 2));
        static Vector3 N(Geo g, int v) => new Vector3(F(g.nor, v * 3), F(g.nor, v * 3 + 1), F(g.nor, v * 3 + 2));

        // ⑤ Animator の動きを時刻 0・1/3・2/3 にして、下の形が動かない物。見本のデータで動きの無い生き物
        static void Motion(GameObject root)
        {
            var all = root.GetComponentsInChildren<Transform>(true);
            var keepP = Array.ConvertAll(all, x => x.localPosition); var keepR = Array.ConvertAll(all, x => x.localRotation); var keepS = Array.ConvertAll(all, x => x.localScale);
            foreach (var a in root.GetComponentsInChildren<Animator>(true))
            {
                var clips = a.runtimeAnimatorController != null ? a.runtimeAnimatorController.animationClips : null;
                if (clips == null || clips.Length == 0) { Add("⑤止まった動き", a.transform.position, 0, a.name, "動きの割り当てが無い"); continue; }
                var ts = a.GetComponentsInChildren<Transform>(true); float len = Mathf.Max(.1f, clips[0].length), moved = 0;
                clips[0].SampleAnimation(a.gameObject, 0); var p0 = Array.ConvertAll(ts, x => x.position); var r0 = Array.ConvertAll(ts, x => x.rotation);
                foreach (var f in new[] { len / 3, len * 2 / 3 })
                {
                    clips[0].SampleAnimation(a.gameObject, f);
                    for (int k = 0; k < ts.Length; k++) moved = Mathf.Max(moved, (ts[k].position - p0[k]).magnitude, Quaternion.Angle(r0[k], ts[k].rotation) * .01f);
                }
                if (moved < .001f) Add("⑤止まった動き", a.transform.position, 0, a.name, $"時刻 0・{len / 3:0.0}・{len * 2 / 3:0.0} 秒で下の形が動かない(周期 {len:0.0} 秒)");
            }
            for (int i = 0; i < all.Length; i++) { all[i].localPosition = keepP[i]; all[i].localRotation = keepR[i]; all[i].localScale = keepS[i]; }
            if (S.anim == null) return;
            var life = new HashSet<string> { "fish", "jelly", "aqf", "whale", "manta" };
            for (int i = 0; i < S.anim.Length; i++)
            {
                var n = S.anim[i]; if (n.grp == null || !life.Contains(n.grp) || Moves(n)) continue;
                bool up = false; for (int q = n.par; q >= 0 && q < S.anim.Length; q = S.anim[q].par) if (Moves(S.anim[q])) { up = true; break; }
                if (up) continue;
                var p = n.p0 != null && n.p0.Length >= 3 ? new Vector3(n.p0[0], n.p0[1], -n.p0[2]) : Vector3.zero;
                Add("⑤止まった動き", p, 0, $"{n.grp}(動き#{i})", "見本の動きのデータに動きが無い");
            }
        }
        static bool Moves(AnimNode n)
        {
            if (n.ch == null) return false;
            foreach (var c in n.ch) if (c != null && c.v != null && c.v.Length > 1 && c.v.Max() - c.v.Min() > 1e-3f) return true;
            return false;
        }

        // ⑥ 見本の動き(lift0・lift1)で、階の扉が開いている時にカゴがその階にいない
        static float At(Ch c, float t)
        {
            if (c == null || c.t == null || c.t.Length == 0) return 0;
            if (t <= c.t[0]) return c.v[0]; int n = c.t.Length; if (t >= c.t[n - 1]) return c.v[n - 1];
            int j = Array.BinarySearch(c.t, t); if (j >= 0) return c.v[j]; j = ~j;
            float u = (t - c.t[j - 1]) / Mathf.Max(1e-6f, c.t[j] - c.t[j - 1]); return Mathf.Lerp(c.v[j - 1], c.v[j], u);
        }
        class DoorBad { public int n; public float t, gap; public Vector3 p; }
        static void Doors()
        {
            if (S.anim == null) return;
            foreach (var grp in new[] { "lift0", "lift1" })
            {
                var ns = Enumerable.Range(0, S.anim.Length).Where(i => S.anim[i].grp == grp && S.anim[i].ch != null && S.anim[i].ch.Length >= 7).ToList();
                int car = ns.FirstOrDefault(i => S.anim[i].ch[1].v != null && S.anim[i].ch[1].v.Length > 1 && S.anim[i].ch[1].v.Max() - S.anim[i].ch[1].v.Min() > 10);
                if (ns.Count == 0 || S.anim[car].grp != grp) continue;
                var cn = S.anim[car]; float len = Mathf.Max(1, cn.len);
                var bad = new Dictionary<string, DoorBad>();
                foreach (var i in ns)
                {
                    var n = S.anim[i]; if (i == car || n.p0 == null || n.p0.Length < 7 || n.p0[1] < 1 || !Moves(n)) continue;   // 階の扉(床から 1.41 m の所の、回る物)
                    float doorFloor = n.p0[1] - 1.41f; var q0 = new Quaternion(n.p0[3], n.p0[4], n.p0[5], n.p0[6]);
                    for (float t = 0; t <= len; t += .25f)
                    {
                        var q = new Quaternion(At(n.ch[3], t), At(n.ch[4], t), At(n.ch[5], t), At(n.ch[6], t));
                        if (Quaternion.Angle(q0, q) < 10) continue;
                        float gap = Mathf.Abs(At(cn.ch[1], t) - doorFloor); if (gap < .5f) continue;
                        string k = Floor(doorFloor + .1f);
                        var p = new Vector3(cn.p0[0], doorFloor + 1, -cn.p0[2]);
                        if (!bad.TryGetValue(k, out var o)) bad[k] = o = new DoorBad { t = t, p = p }; o.n++; o.gap = Mathf.Max(o.gap, gap);
                    }
                }
                foreach (var kv in bad) Add("⑥カゴ無しで開く扉", kv.Value.p, 0, grp, $"{kv.Key} の扉が開いている時にカゴが最大 {kv.Value.gap:0.0} m 離れている(0.25 秒おきに {kv.Value.n} 回、最初 {kv.Value.t:0.0} 秒)");
            }
        }

        // ⑦ 出てくる所とエレベーターの行き先から歩ける所を広げ、宇宙へ落ちる所
        static float FloorY(float y) { float f = FL[0]; foreach (var v in FL) if (y >= v - .5f) f = v; return f; }
        static void Exits(GameObject root)
        {
            const float C = 1f, R = 70f; int G = Mathf.CeilToInt(R / C);
            var seeds = new List<Vector3> { new Vector3(0, .1f, 29 * 1.3f) };
            foreach (var tr in root.GetComponentsInChildren<Transform>(true)) if (tr.name.StartsWith("LiftWarp_")) seeds.Add(tr.position);
            var walk = new Dictionary<long, float>(); var done = new HashSet<long>(); var q = new Queue<int[]>();
            Func<int, int, int, long> key = (x, z, f) => ((long)f << 40) | ((long)(x + G) << 20) | (long)(z + G);
            Func<int, int, int, float> ground = (x, z, f) =>
            {
                long k = key(x, z, f); if (walk.TryGetValue(k, out float y)) return y;
                float top = (f + 1 < FL.Length ? FL[f + 1] : FL[f] + 7.5f) - .3f, res = float.NaN;
                if (Physics.Raycast(new Vector3(x * C, top, z * C), Vector3.down, out var h, top - FL[f] + 1.5f, ~0, QueryTriggerInteraction.Ignore) && h.normal.y > .7f && h.point.y > FL[f] - 1f) res = h.point.y;
                walk[k] = res; return res;
            };
            foreach (var s in seeds)
            {
                int f = 0; for (int i = 0; i < FL.Length; i++) if (s.y >= FL[i] - .5f) f = i;
                int x = Mathf.RoundToInt(s.x / C), z = Mathf.RoundToInt(s.z / C);
                if (!float.IsNaN(ground(x, z, f)) && done.Add(key(x, z, f))) q.Enqueue(new[] { x, z, f });
            }
            var outs = new Dictionary<string, Vector3>(); int[] dx = { 1, -1, 0, 0 }, dz = { 0, 0, 1, -1 }; int steps = 0;
            while (q.Count > 0 && steps < 400000)
            {
                var cur = q.Dequeue(); int x = cur[0], z = cur[1], f = cur[2]; steps++; float y = ground(x, z, f);
                for (int d = 0; d < 4; d++)
                {
                    int nx = x + dx[d], nz = z + dz[d]; if (Mathf.Abs(nx) > G || Mathf.Abs(nz) > G) continue;
                    var a = new Vector3(x * C, y, z * C); var b = new Vector3(nx * C, y, nz * C); bool block = false;
                    foreach (var hh in new[] { .3f, 1f, 1.6f }) if (Physics.Linecast(a + Vector3.up * hh, b + Vector3.up * hh, ~0, QueryTriggerInteraction.Ignore)) { block = true; break; }
                    if (block) continue;
                    float ny = ground(nx, nz, f);
                    if (!float.IsNaN(ny) && Mathf.Abs(ny - y) < .6f) { if (done.Add(key(nx, nz, f))) q.Enqueue(new[] { nx, nz, f }); continue; }
                    if (Physics.Raycast(b + Vector3.up * .5f, Vector3.down, 80f, ~0, QueryTriggerInteraction.Ignore)) continue;   // 下の階へ落ちるだけ(吹き抜け)は数えない
                    string k = $"{Floor(y)}_{Mathf.RoundToInt(nx * C / 3)}_{Mathf.RoundToInt(nz * C / 3)}";   // 3 m ごとに 1 行
                    if (!outs.ContainsKey(k)) outs[k] = b;
                }
            }
            foreach (var kv in outs) Add("⑦外へ出られる所", kv.Value, 0, "歩ける所の端", "この先 80 m 下まで何も無い(宇宙へ落ちる)");
            Exit = $"歩ける所を広げた升目 {done.Count}(1 m、{steps} 回)・出発 {seeds.Count} か所";
        }
        static string Exit = "";

        static void Write(StringBuilder tm)
        {
            var kinds = new[] { "①当たり判定なし", "②めり込み", "③浮いている", "④裏返った面", "④抜けた面", "⑤止まった動き", "⑥カゴ無しで開く扉", "⑦外へ出られる所" };
            var order = Rows.OrderBy(r => Array.IndexOf(kinds, r.kind)).ThenBy(r => r.floor).ThenByDescending(r => r.size).ToList();
            var all = new StringBuilder("種類\t階\tx\ty\tz\t差し渡し m\t形\t中身\n");
            foreach (var r in order) all.AppendLine($"{r.kind}\t{r.floor}\t{r.p.x:0.0}\t{r.p.y:0.0}\t{r.p.z:0.0}\t{r.size:0.0}\t{r.name}\t{r.note}");
            File.WriteAllText(Path.Combine(OutDir, "inspect_all.tsv"), all.ToString(), Encoding.UTF8);
            var floors = Enumerable.Range(1, 7).Select(i => i + "F").ToArray();
            var L = new List<string> { $"宇宙ホテル 仕上げの総点検 {DateTime.Now:yyyy-MM-dd HH:mm}(全 {Rows.Count} 件、どれも見当。座標は Unity、行は inspect_all.tsv にも)", "",
                "| 種類 | " + string.Join(" | ", floors) + " | 計 |", "|---|" + string.Concat(floors.Select(_ => "---|")) + "---|" };
            foreach (var k in kinds)
            {
                var rs = Rows.Where(r => r.kind == k).ToList();
                L.Add($"| {k} | " + string.Join(" | ", floors.Select(f => rs.Count(r => r.floor == f).ToString())) + $" | {rs.Count} |");
            }
            L.Add(""); L.Add("各種類の上から(全部は inspect_all.tsv、行の番号は tsv の行):");
            foreach (var k in kinds)
            {
                foreach (var r in order.Where(r => r.kind == k).Take(4))
                    L.Add($"- {k} {r.floor} ({r.p.x:0.0}, {r.p.y:0.0}, {r.p.z:0.0}) {r.name}: {r.note} [tsv#L{order.IndexOf(r) + 2}]");
            }
            L.Add(""); L.Add("⑦: " + Exit); L.Add("かかった時間:"); L.AddRange(tm.ToString().Split('\n').Where(s => s.Trim().Length > 0));
            if (L.Count > 60) L = L.Take(59).Concat(new[] { "(ここで切った。残りは inspect_all.tsv)" }).ToList();
            File.WriteAllText(Path.Combine(OutDir, "inspect.md"), string.Join("\n", L) + "\n", Encoding.UTF8);
            Debug.Log("[宇宙ホテル] 総点検: " + Rows.Count + " 件");
        }
    }
}
