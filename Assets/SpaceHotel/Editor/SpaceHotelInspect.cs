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
        [Serializable] class Ch { public float[] t, v, s; }
        [Serializable] class AnimNode { public int par; public float[] p0; public float len; public string grp; public Ch[] ch; }
        [Serializable] class SceneData { public Geo[] geos; public Mat[] mats; public Draw[] draws; public AnimNode[] anim; }
        static SceneData S; static byte[] BIN;
        static float F(int ofs, int i) => BitConverter.ToSingle(BIN, ofs + 4 * i);
        static int I(int ofs, int i) => (int)BitConverter.ToUInt32(BIN, ofs + 4 * i);

        class Row { public string kind, floor, name, note, grp = ""; public Vector3 p; public float size; public int n = 1; public string more = ""; }
        static readonly List<Row> Rows = new List<Row>();
        static string Floor(float y) { int f = 0; for (int i = 0; i < FL.Length; i++) if (y >= FL[i] - .5f) f = i; return (f + 1) + "F"; }
        static void Add(string kind, Vector3 p, float size, string name, string note, string grp = "") => Rows.Add(new Row { grp = grp, kind = kind, floor = Floor(p.y), p = p, size = size, name = name, note = note });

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
            Motion(root, box); lap("⑤ 動き");
            Doors(); DoorsUnity(root); lap("⑥ 扉");
            Exits(root, box); lap("⑦ 外へ出られる所");
            Flicker(box); lap("⑧ 重なる平らな面");
            Tables(box); lap("⑨ 机の上");
            View7F(box); lap("⑩ 7F の窓の外");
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
        static string Nm(DB x) => $"形#{x.i}(形の元#{S.draws[x.i].g}・{x.kind}{(x.opaque ? "" : "・半透明")})";
        static string Gk(DB x) => "g" + S.draws[x.i].g;

        // ① 人が触れる大きさ・高さの形で、当たり判定が付かない物
        static void Collidable(List<DB> L)
        {
            foreach (var x in L)
            {
                if (x.col || x.mov) continue;
                if (x.kind == "basic" && !x.opaque) continue;   // 2026-12-23 r2: 光の筋・輪など、触れる物でない半透明の光る形(r2 で 82 件)
                var b = x.b; float fy = FloorY(b.min.y), rel = b.min.y - fy, h = b.size.y, wmax = Mathf.Max(b.size.x, b.size.z);
                if (rel < -.3f || rel > 1.6f || h < .4f || wmax < .4f || b.size.magnitude > 15) continue;
                // その場所にほかの当たり判定(見えない壁・家具の形)があれば触れても止まるので数えない
                var c = b.center; var e = b.extents * .8f; e.y = Mathf.Max(.05f, e.y * .8f);
                if (Physics.CheckBox(c, e, Quaternion.identity, ~0, QueryTriggerInteraction.Ignore)) continue;
                Add("①当たり判定なし", c, b.size.magnitude, Nm(x), $"高さ {h:0.0} m・横 {wmax:0.0} m・床から {rel:0.0} m", Gk(x));
            }
        }

        // ② 当たり判定の無い小さめの形の真ん中に、ほかの当たり判定が通っている物
        static void Embedded(List<DB> L)
        {
            foreach (var x in L)
            {
                if (x.col || x.mov || x.b.size.magnitude > 3 || x.b.size.magnitude < .05f) continue;
                if (!x.opaque || Mathf.Min(x.b.size.x, Mathf.Min(x.b.size.y, x.b.size.z)) < .03f) continue;   // 2026-12-23 r2: 床に貼った薄い模様・半透明の光(Floor_Mirror と重なる 2043 件など)は外す
                var e = Vector3.Max(x.b.extents * .6f, Vector3.one * .01f);
                var hits = Physics.OverlapBox(x.b.center, e, Quaternion.identity, ~0, QueryTriggerInteraction.Ignore);
                if (hits.Length == 0) continue;
                Add("②めり込み", x.b.center, x.b.size.magnitude, Nm(x), "真ん中を通る当たり判定: " + string.Join("・", hits.Take(2).Select(h => h.name)), Gk(x));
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
                if (!x.opaque || x.b.min.y - FloorY(x.b.min.y) > 2.2f) continue;   // 2026-12-23 r2: 天井の飾り・半透明の光は外す(人が見て浮いていると分かる高さだけ)
                var bx = x.b; bx.Expand(.06f); bool touch = false;
                int[] lo = Cell(bx.min, C), hi = Cell(bx.max, C);
                for (int a = lo[0]; a <= hi[0] && !touch; a++) for (int b = lo[1]; b <= hi[1] && !touch; b++) for (int c = lo[2]; c <= hi[2] && !touch; c++)
                    if (grid.TryGetValue(key(a, b, c), out var l)) foreach (var o in l) if (o != x && o.b.Intersects(bx)) { touch = true; break; }
                if (touch) continue;
                if (!x.col && Physics.CheckBox(bx.center, bx.extents, Quaternion.identity, ~0, QueryTriggerInteraction.Ignore)) continue;   // 当たり判定の無い物は、壁・床の当たり判定に触れていれば数えない
                float gap = Physics.Raycast(new Vector3(bx.center.x, bx.min.y, bx.center.z), Vector3.down, out var hit, 80f) ? hit.distance : 80f;
                Add("③浮いている", x.b.center, s, Nm(x), $"下の床まで {gap:0.00} m・どの形にも触れていない", Gk(x));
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

        // ⑤ Unity で動きを本当に進めて(Animator.Rebind → Animator.Update、cluster で動く時と同じく全部の層を回す)、
        //   見本のデータでは動く物(a{番号}_{群れ} の Transform)が Unity では動かない所を数える。
        //   2026-12-23 r2: 初めは動きの1本目(層 0)を時刻で置くだけで、層 1 から下の魚を見ておらず、本人が見た「死んだ魚」を 0 件と数えた
        static string MotionNote = "";
        static Dictionary<string, Transform> ByName(GameObject root)
        {
            var d = new Dictionary<string, Transform>();
            foreach (var t in root.GetComponentsInChildren<Transform>(true)) if (!d.ContainsKey(t.name)) d[t.name] = t;
            return d;
        }
        static void Motion(GameObject root, List<DB> box)
        {
            if (S.anim == null) return;
            var all = root.GetComponentsInChildren<Transform>(true);
            var keepP = Array.ConvertAll(all, x => x.localPosition); var keepR = Array.ConvertAll(all, x => x.localRotation); var keepS = Array.ConvertAll(all, x => x.localScale);
            var ans = root.GetComponentsInChildren<Animator>(true); var nm = ByName(root);
            var idx = new List<int>(); var tr = new List<Transform>();
            for (int i = 0; i < S.anim.Length; i++)
            {
                var n = S.anim[i]; if (!Moves(n)) continue;
                nm.TryGetValue($"a{i}_{n.grp}", out var t);
                var p = n.p0 != null && n.p0.Length >= 3 ? new Vector3(n.p0[0], n.p0[1], -n.p0[2]) : Vector3.zero;
                if (t == null) { Add("⑤止まった動き", p, 0, $"{n.grp}(動き#{i})", "見本では動くのに Unity に形が無い", n.grp); continue; }
                if (t.GetComponentInParent<Animator>() == null) { Add("⑤止まった動き", t.position, 0, $"{n.grp}(動き#{i})", "見本では動くのに Unity で動かす Animator が上に無い", n.grp); continue; }
                idx.Add(i); tr.Add(t);
            }
            foreach (var a in ans) { a.Rebind(); a.Update(0); }
            var p0 = tr.Select(t => t.position).ToArray(); var r0 = tr.Select(t => t.rotation).ToArray(); var mv = new float[tr.Count];
            for (int k = 0; k < 4; k++)
            {
                foreach (var a in ans) a.Update(1.7f);
                for (int j = 0; j < tr.Count; j++) mv[j] = Mathf.Max(mv[j], (tr[j].position - p0[j]).magnitude + Quaternion.Angle(r0[j], tr[j].rotation) * .01f);
            }
            // 2026-12-23 本人「3F に死んだ魚(他階も)」: 動いていても、床のすぐ上(0.6 m 以内)か壁・床の当たり判定の中にいる生き物を数える(水槽の外へ出た・床に落ちた魚の見当)
            var lifeG = new HashSet<string> { "fish", "jelly", "aqf", "whale", "manta" };
            // 2026-12-27 回10: 水槽(半透明のガラスの箱、各辺 0.2〜60 m)の中にいる物は数えない。回10 の 501 匹は、2F の円い水槽(形#20600、2.9×4.7 m)と
            // 3F〜6F の壁の小さな水槽(形#16776 など 1.1×1.1×0.3 m)の中のクラゲが床に近いと数えていた
            var tanks = box.Where(x => !x.opaque || x.kind == "stdT").Where(x => Mathf.Min(x.b.size.x, Mathf.Min(x.b.size.y, x.b.size.z)) >= .2f && Mathf.Max(x.b.size.x, Mathf.Max(x.b.size.y, x.b.size.z)) <= 60).ToList();
            int inTank = 0;
            for (int j = 0; j < tr.Count; j++)
            {
                var n = S.anim[idx[j]]; if (!lifeG.Contains(n.grp)) continue; var q = tr[j].position;
                bool inside = Physics.CheckSphere(q, .05f, ~0, QueryTriggerInteraction.Ignore);
                bool low = Physics.Raycast(q + Vector3.up * .05f, Vector3.down, out var fh, .65f, ~0, QueryTriggerInteraction.Ignore) && fh.normal.y > .7f;
                if ((inside || low) && tanks.Any(x => TankBox(x.b).Contains(q))) { inTank++; continue; }
                if (inside || low) Add("⑤床・壁にいる生き物", q, 0, $"{n.grp}(動き#{idx[j]}・{tr[j].name})", inside ? "当たり判定(壁・床・家具)の中にいる" : $"床の上 {fh.distance - .05f:0.00} m にいる(水槽の外の見当)", n.grp + "_" + Floor(q.y));
            }
            int moved = mv.Count(v => v >= .001f);
            if (tr.Count > 0 && moved == 0) Add("⑤止まった動き", Vector3.zero, 0, "調べ方", "Unity で動きを進めても1つも動かなかった(この調べ方が効いていない見当)");
            else for (int j = 0; j < tr.Count; j++) if (mv[j] < .001f) { var n = S.anim[idx[j]]; Add("⑤止まった動き", tr[j].position, 0, $"{n.grp}(動き#{idx[j]}・{tr[j].name})", "見本では動くのに、Unity で動きを 6.8 秒進めても動かない", n.grp); }
            MotionNote = $"動く物 {idx.Count + Rows.Count(r => r.kind == "⑤止まった動き")}・Unity で動いた {moved}/{tr.Count}・Animator {ans.Length}・水槽の中で床に近い・壁に触れるので数えなかった生き物 {inTank}";
            for (int i = 0; i < all.Length; i++) { all[i].localPosition = keepP[i]; all[i].localRotation = keepR[i]; all[i].localScale = keepS[i]; }
        }
        // 水槽の中の広さ: ガラスの箱を、いちばん薄い向き(ガラスの奥行き)に前後 0.6 m、ほかの向きに 0.1 m 広げる。
        // 2026-12-27 回11: 3F〜6F の壁の水槽は、ガラス(形#16776、奥行き 0.29 m)と奥の板(形#16773)の間にクラゲがいて、0.2 m 広げただけでは外れた(160 匹)
        static Bounds TankBox(Bounds b)
        {
            var s = b.size; var add = new Vector3(.2f, .2f, .2f);
            if (s.x <= s.y && s.x <= s.z) add.x = 1.2f; else if (s.y <= s.z) add.y = 1.2f; else add.z = 1.2f;
            return new Bounds(b.center, s + add);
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
        class DoorBad { public int n; public float t, gap; public Vector3 p; public string more = ""; }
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

        // ⑥ の Unity 版: Unity で動きを進めて(0.5 秒おきに 1 周)、階の扉(a{番号}_lift*)が 10° 以上開いている時にカゴ(上下に動く a{番号}_lift*)がその階にいない所
        //   2026-12-23 r2: 見本のデータだけで見て 0 件だった(本人は cluster で開いた扉を見た)。Unity の組み立て(カゴを骨でまとめる形など)で食い違う所を見る
        static void DoorsUnity(GameObject root)
        {
            if (S.anim == null) return;
            var nm = ByName(root); var all = root.GetComponentsInChildren<Transform>(true);
            var keepP = Array.ConvertAll(all, x => x.localPosition); var keepR = Array.ConvertAll(all, x => x.localRotation); var keepS = Array.ConvertAll(all, x => x.localScale);
            foreach (var grp in new[] { "lift0", "lift1" })
            {
                var ns = Enumerable.Range(0, S.anim.Length).Where(i => S.anim[i].grp == grp && S.anim[i].ch != null && S.anim[i].ch.Length >= 7).ToList();
                if (ns.Count == 0) continue;
                int car = ns.FirstOrDefault(i => S.anim[i].ch[1].v != null && S.anim[i].ch[1].v.Max() - S.anim[i].ch[1].v.Min() > 10);
                nm.TryGetValue($"a{car}_{grp}", out var ct); if (ct == null) { Add("⑥カゴ無しで開く扉", Vector3.zero, 0, grp, "Unity にカゴが無い"); continue; }
                var doors = ns.Where(i => i != car && S.anim[i].p0 != null && S.anim[i].p0.Length >= 7 && S.anim[i].p0[1] > 1 && Moves(S.anim[i])).ToList();
                var dt = new List<Transform>(); var dtIdx = new List<int>(); for (int di = 0; di < doors.Count; di++) { nm.TryGetValue($"a{doors[di]}_{grp}", out var t); if (t != null) { dt.Add(t); dtIdx.Add(di); } }
                var ans = new HashSet<Animator>(); var ca = ct.GetComponentInParent<Animator>(); if (ca != null) ans.Add(ca);
                foreach (var t in dt) { var da = t.GetComponentInParent<Animator>(); if (da != null) ans.Add(da); }
                foreach (var a in ans) { a.Rebind(); a.Update(0); }
                var q0 = dt.Select(t => t.localRotation).ToArray(); var fy = dt.Select(t => t.position.y - 1.41f).ToArray();
                var bad = new Dictionary<string, DoorBad>(); float len = Mathf.Max(1, S.anim[car].len), carMin = 1e9f, carMax = -1e9f;
                for (float t = 0; t <= len; t += .5f)
                {
                    foreach (var a in ans) a.Update(.5f);
                    float cy = ct.position.y; carMin = Mathf.Min(carMin, cy); carMax = Mathf.Max(carMax, cy);
                    for (int j = 0; j < dt.Count; j++)
                    {
                        if (Quaternion.Angle(q0[j], dt[j].localRotation) < 10) continue;
                        float gap = Mathf.Abs(cy - fy[j]); if (gap < .7f) continue;
                        string k = Floor(fy[j] + .1f);
                        if (!bad.TryGetValue(k, out var o)) bad[k] = o = new DoorBad { t = t, p = dt[j].position, more = CurveCheck(ct, dt[j], car, doors[dtIdx[j]], (t + .5f) % len) };
                        o.n++; o.gap = Mathf.Max(o.gap, gap);
                    }
                }
                foreach (var kv in bad) Add("⑥カゴ無しで開く扉", kv.Value.p, 0, grp + "(Unity)", $"{kv.Key} の扉が開いている時にカゴが最大 {kv.Value.gap:0.0} m 離れている(0.5 秒おきに {kv.Value.n} 回、最初 {kv.Value.t:0.0} 秒){kv.Value.more}");
                DoorNote += $"{grp}: カゴの高さ {carMin:0.0}〜{carMax:0.0} m・扉 {dt.Count}・Animator {ans.Count} / ";
            }
            for (int i = 0; i < all.Length; i++) { all[i].localPosition = keepP[i]; all[i].localRotation = keepR[i]; all[i].localScale = keepS[i]; }
        }
        static string DoorNote = "";
        // 2026-12-23 [2F〜7F] 指示 20261223070500223: 書き出し(scene.json)の動きでは扉とカゴはそろっている(0.25 秒おきに 0 件)。どこで食い違うかを、
        //   最初に食い違ったこまで「Unity が組み立てた動きの曲線の値」と「書き出しの値(エルミート、to_unity.py と同じ)」と「その時の Animator の姿勢」の3つで出す
        static float Herm(Ch c, float t)
        {
            if (c == null || c.t == null || c.t.Length == 0) return float.NaN; var T = c.t; var V = c.v; int n = T.Length;
            if (t <= T[0]) return V[0]; if (t >= T[n - 1]) return V[n - 1];
            int i = Array.BinarySearch(T, t); if (i < 0) i = ~i - 1; float h = T[i + 1] - T[i], u = (t - T[i]) / h, u2 = u * u, u3 = u2 * u;
            float s0 = c.s != null && c.s.Length == n ? c.s[i] : 0, s1 = c.s != null && c.s.Length == n ? c.s[i + 1] : 0;
            return (2 * u3 - 3 * u2 + 1) * V[i] + (u3 - 2 * u2 + u) * h * s0 + (-2 * u3 + 3 * u2) * V[i + 1] + (u3 - u2) * h * s1;
        }
        static string CurveCheck(Transform car, Transform door, int ci, int di, float tc)
        {
            try
            {
                var an = door.GetComponentInParent<Animator>(); if (an == null) return " / 曲線: Animator 無し";
                var sb = new StringBuilder($" / 時刻 {tc:0.0} 秒の比べ:");
                foreach (var e in new[] { new { tr = door, i = di, ch = 4, p = "m_LocalRotation.y", nm = "扉の向き y" }, new { tr = car, i = ci, ch = 1, p = "m_LocalPosition.y", nm = "カゴの高さ" } })
                {
                    string path = AnimationUtility.CalculateTransformPath(e.tr, an.transform); var vals = new List<string>();
                    foreach (var clip in an.runtimeAnimatorController.animationClips)
                    {
                        var cv = AnimationUtility.GetEditorCurve(clip, EditorCurveBinding.FloatCurve(path, typeof(Transform), e.p));
                        if (cv != null) vals.Add($"{clip.name} {cv.Evaluate(tc):0.000}(キー {cv.length})");
                    }
                    var ch = S.anim[e.i].ch[e.ch];
                    sb.Append($" {e.nm}: 曲線 {(vals.Count > 0 ? string.Join("・", vals) : "無し")}・書き出し {Herm(ch, tc):0.000}(キー {ch.t.Length})・姿勢 {(e.ch == 4 ? e.tr.localRotation.y : e.tr.localPosition.y):0.000}");
                }
                return sb.ToString();
            }
            catch (Exception x) { return " / 曲線: " + x.Message; }
        }

        // ⑦ 出てくる所とエレベーターの行き先から歩ける所を広げ、宇宙へ落ちる所
        static float FloorY(float y) { float f = FL[0]; foreach (var v in FL) if (y >= v - .5f) f = v; return f; }
        static void Exits(GameObject root, List<DB> box)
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
            var outs = new Dictionary<string, Vector3>(); var inner = new Dictionary<string, Vector3>(); int[] dx = { 1, -1, 0, 0 }, dz = { 0, 0, 1, -1 }; int steps = 0;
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
                    if (!outs.ContainsKey(k)) { outs[k] = b; inner[k] = a; }
                }
            }
            // 2026-12-23 指示 20261223091300232(コーディネーター: 外周の窓に当たり判定を付けても r4 で 157 のまま): 越えた所(内側の最後の升目 → 外側の最初の升目)と、
            //   その間 2 m に箱がかかる形の名前(当たり判定の有無)を出す。直す物は、ここに出た形の当たり判定か、外側に足す見えない壁
            foreach (var kv in outs)
            {
                Vector3 a = inner[kv.Key], b = kv.Value, m = (a + b) * .5f + Vector3.up; var near = new Bounds(m, new Vector3(2.5f, 2.5f, 2.5f));
                // 越えた線(内側 → 外側)の上に頂点の輪がかかる形を探す(外周の壁・ガラスは建物を囲む1つの大きな形なので、箱の大きさでは外さない。r6 は 60 m で外して「近くの形: 無し」と出した)
                float ra = (float)Math.Sqrt(a.x * a.x + a.z * a.z), rb = (float)Math.Sqrt(b.x * b.x + b.z * b.z), ylo = a.y, yhi = a.y + 2f;
                var ns = box.Where(x => x.b.Intersects(near) || (x.b.min.y <= yhi && x.b.max.y >= ylo && x.b.size.magnitude < 300 && BoxRing(x.b, Mathf.Min(ra, rb) - .2f, Mathf.Max(ra, rb) + .2f) && RingCross(x.i, Mathf.Min(ra, rb) - .2f, Mathf.Max(ra, rb) + .2f, ylo, yhi)))
                    .OrderBy(x => x.col ? 1 : 0).ThenBy(x => Mathf.Min(x.b.size.x, x.b.size.z)).Take(3).Select(x => $"{Nm(x)}{(x.col ? "当たり判定あり" : "当たり判定なし")}").ToList();
                var cs = Physics.OverlapSphere(m, 2f, ~0, QueryTriggerInteraction.Ignore).Select(c => c.name).Distinct().Take(3).ToList();
                Add("⑦外へ出られる所", b, 0, "歩ける所の端", $"内側 ({a.x:0},{a.z:0}) → 外側 ({b.x:0},{b.z:0}) の先 80 m 下まで何も無い・近くの形: {(ns.Count > 0 ? string.Join("・", ns) : "無し")}・近くの当たり判定: {(cs.Count > 0 ? string.Join("・", cs) : "無し")}");
            }
            Exit = $"歩ける所を広げた升目 {done.Count}(1 m、{steps} 回)・出発 {seeds.Count} か所";
        }
        static string Exit = "";
        // 箱の中心からの距離の幅(xz)が r0〜r1 にかかるか(頂点を見る前のふるい)
        static bool BoxRing(Bounds b, float r0, float r1)
        {
            float cx = Mathf.Max(b.min.x, Mathf.Min(0, b.max.x)), cz = Mathf.Max(b.min.z, Mathf.Min(0, b.max.z));
            float rmin = (float)Math.Sqrt(cx * cx + cz * cz), mx = Mathf.Max(Math.Abs(b.min.x), Math.Abs(b.max.x)), mz = Mathf.Max(Math.Abs(b.min.z), Math.Abs(b.max.z));
            return rmin <= r1 && (float)Math.Sqrt(mx * mx + mz * mz) >= r0;
        }
        // 形の頂点に、中心からの距離が r0〜r1・高さ y0〜y1 の物があるか(外周の壁・ガラスが越えた線にかかるか)
        static bool RingCross(int i, float r0, float r1, float y0, float y1)
        {
            var d = S.draws[i]; var g = S.geos[d.g]; int step = Mathf.Max(1, g.vn / 4000);
            for (int v = 0; v < g.vn; v += step)
            {
                var p = W(d.M, F(g.pos, v * 3), F(g.pos, v * 3 + 1), F(g.pos, v * 3 + 2)); float r = (float)Math.Sqrt(p.x * p.x + p.z * p.z);
                if (r >= r0 && r <= r1 && p.y >= y0 - 3 && p.y <= y1 + 3) return true;
            }
            return false;
        }


        // ⑧ 高さの差 1 mm 未満で重なる平らな面(Unity で縞・ギザギザにちらつく見当。2026-12-23 指示 20261223070800226 1F の床の傷)
        // 見本の形を全部の組で照らす。平ら=高さ 2 cm 未満・面積 0.005 m2 以上。重なり=小さい方の面積の 3 割以上
        static string FlatNote = "";
        static void Flicker(List<DB> L)
        {
            var fl = L.Where(x => x.b.size.y < .02f && x.b.size.x * x.b.size.z > .005f).OrderBy(x => x.b.center.y).ToList(); int pairs = 0;
            for (int a = 0; a < fl.Count; a++)
                for (int c = a + 1; c < fl.Count && fl[c].b.center.y - fl[a].b.center.y < .001f; c++)
                {
                    Bounds p = fl[a].b, q = fl[c].b;
                    float ox = Mathf.Min(p.max.x, q.max.x) - Mathf.Max(p.min.x, q.min.x), oz = Mathf.Min(p.max.z, q.max.z) - Mathf.Max(p.min.z, q.min.z);
                    if (ox <= 0 || oz <= 0) continue;
                    float small = Mathf.Min(p.size.x * p.size.z, q.size.x * q.size.z); if (ox * oz < .3f * small) continue;
                    pairs++;
                    var big = p.size.x * p.size.z >= q.size.x * q.size.z ? fl[a] : fl[c]; var sm = big == fl[a] ? fl[c] : fl[a];
                    var at = new Vector3((Mathf.Max(p.min.x, q.min.x) + Mathf.Min(p.max.x, q.max.x)) * .5f, p.center.y, (Mathf.Max(p.min.z, q.min.z) + Mathf.Min(p.max.z, q.max.z)) * .5f);
                    Add("⑧重なる平らな面", at, Mathf.Sqrt(ox * ox + oz * oz), Nm(sm),
                        $"下の面 {Nm(big)} と高さの差 {Mathf.Abs(p.center.y - q.center.y) * 1000:0.0} mm・重なり {ox:0.0}×{oz:0.0} m・小さい方 {sm.b.size.x:0.0}×{sm.b.size.z:0.0} m", Gk(sm) + "_" + Gk(big));
                }
            FlatNote = $"平らな形 {fl.Count}・1 mm 未満で重なる組 {pairs}";
        }

        // ⑨ 机の上(2026-12-23 指示 20261223071100229 ケーキ・グラス・ライラック): 机の天板ごとに上の物を数え、浮き・沈みを出す
        // 天板=高さ 12 cm 未満・床から 0.6〜1.25 m・横縦とも 0.6 m 以上(椅子の座面 0.49 m・丸椅子 0.5 m 角を外す)・面積 6 m2 以下の不透明の形。上の物=高さ 35 cm 以下・底が天板の上 -3〜+5 cm で真ん中が天板の中の形(椅子の背 55 cm を外す)
        static string TableNote = "";
        static void Tables(List<DB> L)
        {
            int nt = 0, ni = 0, empty = 0, off = 0; var kinds = new Dictionary<string, int>();
            foreach (var t in L)
            {
                var b = t.b; float top = b.max.y, rel = top - FloorY(b.min.y);
                if (!t.opaque || t.mov || b.size.y >= .12f || rel < .6f || rel > 1.25f || b.size.x < .6f || b.size.z < .6f || b.size.x * b.size.z > 6) continue;
                nt++; var on = new List<string>(); int bad = 0;
                foreach (var x in L)
                {
                    if (x == t) continue; var c = x.b.center;
                    if (c.x < b.min.x || c.x > b.max.x || c.z < b.min.z || c.z > b.max.z || x.b.size.magnitude > .8f || x.b.size.y > .35f) continue;
                    float gap = x.b.min.y - top; if (gap < -.03f || gap > .05f) continue;
                    if (x.b.max.y <= top + .005f) continue;   // 天板の一部(縁など)
                    ni++; string what = x.kind == "std" || x.kind == "stdT" ? "物" : "光る物"; kinds[what] = kinds.TryGetValue(what, out int k0) ? k0 + 1 : 1;
                    string flag = gap > .01f ? $"浮き {gap * 100:0.0} cm" : gap < -.005f ? $"沈み {-gap * 100:0.0} cm" : "";
                    if (flag != "") bad++;
                    on.Add($"形#{x.i}({x.kind}{(x.opaque ? "" : "・半透明")}・高さ {x.b.size.y * 100:0} cm{(flag != "" ? "・" + flag : "")})");
                }
                if (on.Count == 0) empty++; if (bad > 0) off++;
                Add("⑨机の上", new Vector3(b.center.x, top, b.center.z), b.size.magnitude, $"天板 {Nm(t)} {b.size.x:0.0}×{b.size.z:0.0} m・床から {rel:0.00} m",
                    on.Count == 0 ? "上に何も無い" : $"上の物 {on.Count}(浮き・沈み {bad}): " + string.Join("・", on.Take(4)), Gk(t));
            }
            TableNote = $"天板 {nt}・上の物 {ni}({string.Join("・", kinds.Select(kv => kv.Key + " " + kv.Value))})・何も無い机 {empty}・浮き/沈みのある机 {off}";
        }

        // ⑩ 7F の窓の外(2026-12-23 指示 20261223070600224「両サイドの建物が視界を遮りすぎ」): 7F の窓ぎわ 8 か所から外へ線を飛ばし、
        // 建物の外の不透明の形(箱)に 300 m 以内で当たる割合と、多く当たる形を出す。箱で当てるので実際より多めに出る見当
        static string ViewNote = "";
        static void View7F(List<DB> L)
        {
            float eyeY = FL[6] + 1.7f, rIn = 45f; var outs = new List<DB>();
            foreach (var x in L)
            {
                if (!x.opaque) continue; var b = x.b;
                float nx = Mathf.Clamp(0f, b.min.x, b.max.x), nz = Mathf.Clamp(0f, b.min.z, b.max.z);
                if (nx * nx + nz * nz > rIn * rIn) outs.Add(x);
            }
            double sum = 0; int pts = 0;
            for (int a = 0; a < 8; a++)
            {
                float az = a * Mathf.PI / 4; var fwd = new Vector3(Mathf.Sin(az), 0, Mathf.Cos(az)); var eye = fwd * 40f + Vector3.up * eyeY;
                int rays = 0, hit = 0; var by = new Dictionary<int, int>();
                for (int h = -60; h <= 60; h += 4)
                    for (int v = -16; v <= 36; v += 4)
                    {
                        float ha = az + h * Mathf.Deg2Rad, va = v * Mathf.Deg2Rad;
                        var dir = new Vector3(Mathf.Sin(ha) * Mathf.Cos(va), Mathf.Sin(va), Mathf.Cos(ha) * Mathf.Cos(va)); rays++;
                        float best = 300; DB who = null;
                        foreach (var x in outs) { if (x.b.IntersectRay(new Ray(eye, dir), out float d) && d < best) { best = d; who = x; } }
                        if (who != null) { hit++; by[who.i] = by.TryGetValue(who.i, out int n0) ? n0 + 1 : 1; }
                    }
                float pc = 100f * hit / rays; sum += pc; pts++;
                string top = string.Join("・", by.OrderByDescending(kv => kv.Value).Take(3).Select(kv => { var x = outs.First(o => o.i == kv.Key); return $"{Nm(x)} {100f * kv.Value / rays:0}%(距離 {Vector3.Distance(eye, x.b.ClosestPoint(eye)):0} m)"; }));
                Add("⑩7Fの窓の外", eye, 0, $"窓ぎわ 向き {a * 45} 度", $"外の形でふさがる {pc:0}%(線 {rays} 本)" + (top != "" ? "・多い順: " + top : ""));
            }
            ViewNote = $"建物の外の不透明の形 {outs.Count}・7F 8 方向の平均でふさがる {sum / Mathf.Max(1, pts):0}%(箱で当てるので多めの見当)";
        }

        static void Write(StringBuilder tm)
        {
            var kinds = new[] { "①当たり判定なし", "②めり込み", "③浮いている", "④裏返った面", "④抜けた面", "⑤止まった動き", "⑤床・壁にいる生き物", "⑥カゴ無しで開く扉", "⑦外へ出られる所", "⑧重なる平らな面", "⑨机の上", "⑩7Fの窓の外" };
            // 同じ種類・同じ階・同じ形の元(星・照明など同じ形のくり返し)は1行にまとめ、数と場所3つを書く(r2 は 4091 行のうち 2043 行が 7F の同じ形)
            var merged = new List<Row>();
            foreach (var g in Rows.GroupBy(r => r.grp == "" ? Guid.NewGuid().ToString() : r.kind + "|" + r.floor + "|" + r.grp))
            {
                var l = g.ToList(); var r0 = l[0]; r0.n = l.Count;
                if (l.Count > 1) r0.more = "・同じ形 " + l.Count + " 個(ほか " + string.Join(" ", l.Skip(1).Take(3).Select(x => $"({x.p.x:0.0},{x.p.y:0.0},{x.p.z:0.0})")) + ")";
                merged.Add(r0);
            }
            var order = merged.OrderBy(r => Array.IndexOf(kinds, r.kind)).ThenBy(r => r.floor).ThenByDescending(r => r.n).ThenByDescending(r => r.size).ToList();
            var all = new StringBuilder("種類\t階\tx\ty\tz\t差し渡し m\t形\t中身\n");
            foreach (var r in order) all.AppendLine($"{r.kind}\t{r.floor}\t{r.p.x:0.0}\t{r.p.y:0.0}\t{r.p.z:0.0}\t{r.size:0.0}\t{r.name}\t{r.note}{r.more}");
            File.WriteAllText(Path.Combine(OutDir, "inspect_all.tsv"), all.ToString(), Encoding.UTF8);
            var floors = Enumerable.Range(1, 7).Select(i => i + "F").ToArray();
            var L = new List<string> { $"宇宙ホテル 仕上げの総点検 {DateTime.Now:yyyy-MM-dd HH:mm}(全 {merged.Count} 行・形 {Rows.Count} 個、どれも見当。座標は Unity、行は inspect_all.tsv にも)", "",
                "| 種類 | " + string.Join(" | ", floors) + " | 計 |", "|---|" + string.Concat(floors.Select(_ => "---|")) + "---|" };
            foreach (var k in kinds)
            {
                var rs = merged.Where(r => r.kind == k).ToList();
                L.Add($"| {k} | " + string.Join(" | ", floors.Select(f => rs.Count(r => r.floor == f).ToString())) + $" | {rs.Count}(形 {rs.Sum(r => r.n)}) |");
            }
            L.Add(""); L.Add("各種類の上から(全部は inspect_all.tsv、行の番号は tsv の行):");
            foreach (var k in kinds)
            {
                foreach (var r in order.Where(r => r.kind == k).Take(3))
                    L.Add($"- {k} {r.floor} ({r.p.x:0.0}, {r.p.y:0.0}, {r.p.z:0.0}) {r.name}: {r.note}{r.more} [tsv#L{order.IndexOf(r) + 2}]");
            }
            L.Add(""); L.Add("⑤: " + MotionNote); L.Add("⑥: " + DoorNote); L.Add("⑦: " + Exit); L.Add("⑧: " + FlatNote); L.Add("⑨: " + TableNote); L.Add("⑩: " + ViewNote); L.Add("かかった時間: " + string.Join("・", tm.ToString().Split('\n').Where(s => s.Trim().Length > 0).Select(s => s.Trim())));
            if (L.Count > 60) L = L.Take(59).Concat(new[] { "(ここで切った。残りは inspect_all.tsv)" }).ToList();
            File.WriteAllText(Path.Combine(OutDir, "inspect.md"), string.Join("\n", L) + "\n", Encoding.UTF8);
            Debug.Log("[宇宙ホテル] 総点検: " + Rows.Count + " 件");
        }
    }
}
