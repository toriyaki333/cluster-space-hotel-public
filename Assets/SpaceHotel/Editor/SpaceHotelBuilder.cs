// 宇宙ホテル: 見本(three.js、docs/handoff の preview)をそのまま Unity に組み立てる。メニュー「宇宙ホテル → シーンを作る」
// 2026-12-13 v8: 手で形を写すのをやめ、見本をブラウザで動かして書き出した物(Assets/SpaceHotel/Data)を読む方式に変えた。
//   形・置き場所・色・模様・光るシェーダーは見本と同じ数値(書き出しの手順は tools/export/README.md)。
//   座標: 見本の座標の z を反転した物が Unity の座標(見本の「横に 1.3 倍」は書き出しの時点で入っている)。
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace SpaceHotel
{
    public static class SpaceHotelBuilder
    {
        const string ROOT = "SpaceHotel_1F";
        const string DATA = "Assets/SpaceHotel/Data";
        // 2026-12-27 指示 20261227161100260(0 から完成まで): 新しいワールド(雛形の見本から作った枝)は Data/world_id.txt を持つ(書き出しの段が world.env から書く)。
        //   宇宙ホテルだけの作り(床の映り込みを焼く箱・2F〜7F の後処理・エレベーターのボタン)はその時は作らない
        static bool HOTEL => !File.Exists(DATA + "/world_id.txt");
        const string BUILT = "Assets/SpaceHotel/Built";     // 毎回作り直す(材質・形・後処理)
        const string CACHE = "Assets/SpaceHotel/Cache";     // 焼いた映り込み(SPACEHOTEL_FAST=1 の時に使い回す)
        const float HK = 1.3f;
        const float WR = 34f;
        static string SWITCHED => Path.Combine(Path.GetTempPath(), "spacehotel_colorspace_switched.txt");
        static bool Fast => Environment.GetEnvironmentVariable("SPACEHOTEL_FAST") == "1";

        // ---- 書き出しの形(tools/export/to_unity.py と同じ項目) ----
        [Serializable] class Geo { public int pos, vn, nor, uv, col, colS, ex, idx, inum; }
        [Serializable] class Uni { public string n; public float[] v; public int tex; }
        [Serializable] class Mat { public string kind; public int prog; public float[] col, emi; public float metal, smooth, envI, frs, liq; public int map, emap, amap; public int nmap = -1, rmap = -1, mmap = -1; public float[] ns; public float alphaTest; public int blend, side, zw, zt, vcol; public float size; public int att; public float rot; public Uni[] u; public int nofog; }   // nofog = 1: 見本の fog:false(無い時は 0 = 霧あり)
        [Serializable] class Draw { public int k, g, m; public float[] M; public int s, c, ro; public float[] ic; public int ext; public float[] ctr, tint; public int an = -1; }
        [Serializable] class Tex { public string file, wrapS, wrapT; public float[] rep, ofs, scr; public int srgb; }   // scr: 模様のずれの速さ(2026-12-15 [2F〜7F] 看板)
        [Serializable] class Lit { public string type; public float[] col; public float i; public float[] p; public float dist, decay; public float[] t; public float angle, pen; public float[] gnd; }
        [Serializable] class SceneData { public Geo[] geos; public Mat[] mats; public Draw[] draws; public Tex[] texs; public Lit[] lights; public float[] fogCol; public float fogD; public AnimNode[] anim; }
        // 2026-12-13 動く物(to_unity.py の anim)。土台2つ(bp・bq・bs → cq)の下に、動く物(ch の10本: 位置 xyz・四元数 xyzw・大きさ xyz)
        [Serializable] class Ch { public float[] t, v, s; }   // s = 傾き(秒あたり)。ある時はなめらかにつなぐ(2026-12-15 海の生き物)
        [Serializable] class AnimNode { public int par; public float[] bp, bq, bs, cq; public float len; public string grp; public int nid; public Ch[] ch; public float[] p0; public int sk; public Ch al; }   // al = 濃さ(材質の色の a、流れ星)   // sk = 骨でまとめる群れ(海の生き物)

        // 1つの Unity の形にまとめる単位
        class Grp
        {
            public string name; public Material mat; public MeshTopology topo = MeshTopology.Triangles; public bool gen, collide, mirror, colIn, genMerge, pv, arr, small; public Transform parent;
            public List<Vector3> v = new List<Vector3>(), n = new List<Vector3>();
            public List<Vector2> uv = new List<Vector2>(), uv1 = new List<Vector2>(), sl = new List<Vector2>();
            public List<Vector4> lp = new List<Vector4>(), ln = new List<Vector4>(), ex = new List<Vector4>(), mr0 = new List<Vector4>(), mr1 = new List<Vector4>(), mr2 = new List<Vector4>(), pv2 = new List<Vector4>(), pv3 = new List<Vector4>();
            public List<Color> col = new List<Color>(); public List<int> idx = new List<int>();
            // 2026-12-15 骨で動かす形(海の生き物): 頂点ごとの骨の番号と骨の一覧
            public bool skin; public List<int> bone = new List<int>(); public List<Transform> bones = new List<Transform>(); public Dictionary<Transform, int> bi = new Dictionary<Transform, int>();
        }

        static SceneData S; static byte[] BIN;
        static Texture2D[] TEX;

        public static string LastTimes = "";   // 最後の Build() の段ごとの時間
        static readonly System.Text.StringBuilder BakeTimes = new System.Text.StringBuilder();   // 床の映り込みの焼き 1 回ごとの秒(指示 20261221151900179)
        [MenuItem("宇宙ホテル/シーンを作る")]
        // 2026-12-21 指示 20261221151900179・20261221192400185: Android の HDR Cubemap Encoding を High にする。Normal のままだと Android で映り込みの焼き込みが約 5 倍遅い
        //   (Unity の不具合の記録 UUM-1360、docs/optimizations.md の 00179 の行)。予約表 r44 で焼き 92 → 21.6 秒・作る 107 → 37 秒、大きさは 51.0 MB のまま。
        //   関数が見つからなければ止める(黙って何もしない ?.Invoke は selftest が禁じている)
        public static void SetAndroidHdrHigh()
        {
            var all = System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Static;
            var m = System.Linq.Enumerable.FirstOrDefault(typeof(PlayerSettings).GetMethods(all), x => x.Name == "SetHDRCubemapEncodingQualityForPlatform" && x.GetParameters().Length == 2);
            var g = System.Linq.Enumerable.FirstOrDefault(typeof(PlayerSettings).GetMethods(all), x => x.Name == "GetHDRCubemapEncodingQualityForPlatform" && x.GetParameters().Length == 1);
            if (m == null || g == null) throw new Exception("HDR Cubemap Encoding を変える関数が無い");
            var bt = Enum.Parse(m.GetParameters()[0].ParameterType, "Android");
            m.Invoke(null, new[] { bt, Enum.Parse(m.GetParameters()[1].ParameterType, "High") });
            var now = g.Invoke(null, new[] { bt }).ToString();
            if (now != "High") throw new Exception($"Android の HDR Cubemap Encoding が High にならない({now})");
        }
        public static void Build()
        {
            var t0 = DateTime.Now; var tm = new System.Text.StringBuilder(); var t = DateTime.Now;   // どこで時間を使ったかを残す(v8 で確認が遅かったため)
            Action<string> lap = name => { tm.AppendLine($"  {name}: {(DateTime.Now - t).TotalSeconds:0.0} 秒"); t = DateTime.Now; };
            SetAndroidHdrHigh();   // 映り込みを焼く前に(指示 00179・00185)
            var old = GameObject.Find(ROOT); if (old != null) UnityEngine.Object.DestroyImmediate(old);
            if (AssetDatabase.IsValidFolder(BUILT)) AssetDatabase.DeleteAsset(BUILT);
            AssetDatabase.CreateFolder("Assets/SpaceHotel", "Built");
            if (!AssetDatabase.IsValidFolder(CACHE)) AssetDatabase.CreateFolder("Assets/SpaceHotel", "Cache");

            tm.AppendLine($"  始めた時刻: {t0:HH:mm:ss}");
            if (File.Exists(SWITCHED))
            {   // 2026-12-13: v10 は全体の時間が見積もりを超えた。色空間を変えた時の読み直しは測っていなかったので、ここで測る
                try { tm.AppendLine($"  色空間を Linear に変えてから、この「シーンを作る」まで: {(t0 - new DateTime(long.Parse(File.ReadAllText(SWITCHED)))).TotalSeconds:0} 秒(Unity の読み直しと、押すまでの待ちを含む)"); } catch { }
                File.Delete(SWITCHED);
            }
            S = JsonUtility.FromJson<SceneData>(System.Text.Encoding.UTF8.GetString(Gunzip(DATA + "/scene.json.gz")));
            BIN = Gunzip(DATA + "/geo.bin"); lap("データを読む");
            // 2026-12-13 v10: v9 は Gamma のまま動いて、全体が暗く青に寄った(色の表は「線形の色」を返し、最後に sRGB に直すのは Linear の時だけのため)。
            // Gamma なら Linear に変えて止める(変えると Unity がシェーダー等を読み直すので、その途中で作らない)
            if (PlayerSettings.colorSpace != ColorSpace.Linear)
            {
                File.WriteAllText(SWITCHED, DateTime.Now.Ticks.ToString());   // 読み直しにかかった時間を次の「シーンを作る」で出すため
                PlayerSettings.colorSpace = ColorSpace.Linear;
                Debug.LogError("[宇宙ホテル] 色空間を Linear に変えました(Project Settings → Player → Color Space)。Unity の読み直しが終わってから、もう一度「シーンを作る」を実行してください");
                return;
            }
            GraphicsSettings.lightsUseLinearIntensity = true;   // 光の強さを見本と同じ「線形」で掛ける
            if (QualitySettings.pixelLightCount < 32) QualitySettings.pixelLightCount = 32;   // 見本の点光源 25 個を全部ピクセル単位で

            LoadTextures(); lap("模様の画像");
            var root = new GameObject(ROOT).transform;
            // v28: 作った時の Builder の印をシーンに残す(Muse が v19 の前のシーンを使い回していた。短い試しが印を見て、古ければ止める)
            new GameObject("BuiltBy_" + BuilderStamp()).transform.SetParent(root, false);
            BuildAnim(root); lap("動く物の土台と動き");
            BuildMeshes(root); lap("形と材質");
            BuildCollision(root); lap("当たり判定");   // 2026-12-23 指示 20261223070900227・00228: 描く形のまとめと別に、人が触れる物の当たり判定を作る
            // O(r73 の続き、指示 20261222120100199): 壁に隠れた形を描かない(Unity のオクルージョンカリング、見た目は変わらない)。止まった形に印を付けて焼く。
            //   まず試し: 採否の描く回数(見える範囲の数え)は変えず、比べの段が「隠れた物を省いた数」を別の行に出す。資料: https://docs.unity3d.com/ja/2020.3/Manual/OcclusionCulling.html
            if (DM('O')) { StaticOcclusionCulling.smallestOccluder = 1f; StaticOcclusionCulling.smallestHole = .25f; StaticOcclusionCulling.backfaceThreshold = 100f; StaticOcclusionCulling.Compute(); lap("隠れた物の焼き込み"); }
            BuildAlpha();
            BuildEnvironment(); lap("映り込みの空");
            if (!NOSKYBOX) SkyToSkybox(root);   // 2026-12-15 指示 20261215120000086: 遠すぎる空の形をスカイボックスに
            BuildLights(root);
            if (!NOFOLD) FoldLights(root);   // 2026-12-15 指示 20261215141000091: 動かない点光源をシェーダーで1回に(描き足しの回を無くす)
            BakeTimes.Clear(); if (HOTEL) BuildMirrorProbe(root); lap("床の映り込みを焼く"); tm.AppendLine($"    焼き 1 回ごとの秒:{BakeTimes}"); tm.AppendLine($"    {FloorDecalReport}");
            BuildPostProcess(root);
            if (HOTEL) SpaceHotelFloors.BuildUpperPost(root);   // 2F〜7F の場所ごとの後処理(見本 script.js 1687 行: 2F〜は仕上げ 1。2F〜7F のスレッド、SpaceHotelFloors.cs)
            // 2026-12-14 指示 20261214070400060: 見本の霧は 1F のカメラだけ(script.js 26 行 密度 0、1687 行 カメラの高さ 11 未満で .016)。
            // 霧は全体でオンにし、シェーダー(SpaceHotelStd.cginc の SHFog・Basic など)がカメラの高さ 11 以上では霧を足さない。
            // (00055 で 29 か所の平均 1 つで全体を霧なしにしたのはミス: 1F は霧あり 5.15・霧なし 6.32、2F〜7F は霧なしが近く、階で向きが逆だった。docs/look-decisions.md)
            RenderSettings.fog = true; RenderSettings.fogMode = FogMode.ExponentialSquared;
            RenderSettings.fogDensity = S.fogD; RenderSettings.fogColor = Lin(S.fogCol, 1);
            lap("後処理と霧");
            BuildAudio(root);   // 2026-12-15 [色] 見本の「音を出す」の音(指示 20261215081600066)
            BuildSeats(root);   // 2026-12-15 [2F〜7F] 椅子に座れるように(指示 20261215090800068)
            if (HOTEL) BuildLiftButtons(root);   // 2026-12-15 [2F〜7F] エレベーターのボタンで階へワープ(指示 20261215121400076)
            PlaceSpawn(); lap("音・席・エレベーター・出現場所");
            AssetDatabase.SaveAssets(); lap("保存");
            tm.AppendLine($"  合計: {(DateTime.Now - t0).TotalSeconds:0.0} 秒(終わった時刻 {DateTime.Now:HH:mm:ss})");
            LastTimes = tm.ToString();   // 2026-12-21 指示 20261221151900179: cluster の確かめの報告に段ごとの時間を出す(Android の「作る」110 秒の中を見るため)
            try
            {
                var dir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "宇宙ホテルSS", "Unity_1F");
                Directory.CreateDirectory(dir); File.WriteAllText(Path.Combine(dir, "build_time.txt"), tm.ToString(), System.Text.Encoding.UTF8);
            }
            catch (Exception e) { Debug.LogWarning("[宇宙ホテル] build_time.txt を書けません: " + e.Message); }
            Debug.Log("[宇宙ホテル] かかった時間:\n" + tm);
            EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());
            // v14: シーンを保存する(次から「短い試し」だけで撮れる。作る段 約33秒を毎回省くため)
            // v15: 名前の無いシーン(batchmode で開いた時など)は決まった所に保存する。次の回は SpaceHotelDiag がそこを開いて、作る段を省く
            var act = EditorSceneManager.GetActiveScene();
            if (!(string.IsNullOrEmpty(act.path) ? EditorSceneManager.SaveScene(act, SCENE_PATH) : EditorSceneManager.SaveScene(act))) Debug.LogWarning("[宇宙ホテル] シーンを保存できませんでした");
            Debug.Log($"[宇宙ホテル] できました: 形 {S.draws.Length} 個 → まとめて {root.childCount - 4} 個、{(DateTime.Now - t0).TotalSeconds:0} 秒");
        }

        static byte[] Gunzip(string path)
        {
            using (var fs = File.OpenRead(path))
            using (var gz = new GZipStream(fs, CompressionMode.Decompress))
            using (var ms = new MemoryStream()) { gz.CopyTo(ms); return ms.ToArray(); }
        }

        // 見本の色(線形の値) → Unity の Color(SetColor は sRGB の値を受け取って線形に直すため、先に sRGB へ)
        static Color Lin(float[] c, float a) => new Color(c[0], c[1], c[2], a).gamma;
        static float F(int byteOfs, int i) => BitConverter.ToSingle(BIN, byteOfs + 4 * i);
        static int I(int byteOfs, int i) => (int)BitConverter.ToUInt32(BIN, byteOfs + 4 * i);

        // 見本の行列(列の順に16個) → Unity の Matrix4x4(見本の座標のまま)
        static Matrix4x4 ToM(float[] e)
        {
            var m = new Matrix4x4();
            for (int r = 0; r < 4; r++) for (int c = 0; c < 4; c++) m[r, c] = e[c * 4 + r];
            return m;
        }
        static Vector3 Fz(Vector3 p) => new Vector3(p.x, p.y, -p.z);

        // ================= 模様(見本のキャンバスの絵をそのまま PNG にした物) =================
        static void LoadTextures()
        {
            TEX = new Texture2D[S.texs.Length];
            for (int i = 0; i < S.texs.Length; i++)
            {
                var t = S.texs[i]; string path = $"{DATA}/Tex/{t.file}";
                var imp = AssetImporter.GetAtPath(path) as TextureImporter;
                if (imp == null) { Debug.LogWarning("[宇宙ホテル] 模様が見つかりません: " + path); continue; }
                var wu = Wrap(t.wrapS); var wv = Wrap(t.wrapT); bool srgb = t.srgb == 1;
                if (imp.sRGBTexture != srgb || imp.wrapModeU != wu || imp.wrapModeV != wv || imp.npotScale != TextureImporterNPOTScale.None || imp.anisoLevel != 8 || imp.maxTextureSize != TEXMAX)
                {
                    imp.textureType = TextureImporterType.Default; imp.sRGBTexture = srgb; imp.wrapModeU = wu; imp.wrapModeV = wv;
                    imp.npotScale = TextureImporterNPOTScale.None; imp.mipmapEnabled = true; imp.anisoLevel = 8; imp.filterMode = FilterMode.Trilinear;
                    imp.maxTextureSize = TEXMAX; imp.textureCompression = TextureImporterCompression.CompressedHQ; imp.alphaIsTransparency = false;
                    imp.SaveAndReimport();
                }
                TEX[i] = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            }
        }
        static TextureWrapMode Wrap(string w) => w == "repeat" ? TextureWrapMode.Repeat : (w == "mirror" ? TextureWrapMode.Mirror : TextureWrapMode.Clamp);

        static void SetTex(Material mt, string prop, int ti)
        {
            if (ti < 0 || TEX[ti] == null) return;
            var t = S.texs[ti];
            mt.SetTexture(prop, TEX[ti]); mt.SetTextureScale(prop, new Vector2(t.rep[0], t.rep[1])); mt.SetTextureOffset(prop, new Vector2(t.ofs[0], t.ofs[1]));
            // 2026-12-15 [2F〜7F] 指示 20261215121400071: 見本で offset が毎こま進む画像(看板の文字・矢印など)は、速さをシェーダーに渡して時間でずらす
            if (t.scr != null && t.scr.Length >= 2 && (t.scr[0] != 0 || t.scr[1] != 0) && mt.HasProperty(prop + "Scroll")) mt.SetVector(prop + "Scroll", new Vector4(t.scr[0], t.scr[1], 0, 0));
        }

        // ================= 材質 =================
        static readonly Dictionary<string, Material> MatCache = new Dictionary<string, Material>();
        static int matCount;

        static Material MakeMat(int mi, Draw d)
        {
            var m = S.mats[mi];
            string key = mi + "|" + d.k;
            if (m.kind != "gen" && MatCache.TryGetValue(key, out var cached)) return cached;
            string sh = m.kind == "std" && (m.nmap >= 0 || m.rmap >= 0 || m.mmap >= 0) ? "SpaceHotel/StdN" : m.kind == "std" ? "SpaceHotel/Std" : m.kind == "stdT" ? "SpaceHotel/StdT" : m.kind == "stdA" ? "SpaceHotel/StdA" : m.kind == "ext" ? "SpaceHotel/ExtLit"
                : m.kind == "points" ? "SpaceHotel/Points" : m.kind == "sprite" ? "SpaceHotel/Sprite" : m.kind == "gen" ? "SpaceHotel/G" + m.prog : "SpaceHotel/Basic";
            var shader = Shader.Find(sh);
            if (shader == null) { Debug.LogError("[宇宙ホテル] シェーダーが見つかりません: " + sh); shader = Shader.Find("Unlit/Color"); }
            var mt = new Material(shader) { name = $"m{mi}_{m.kind}" };
            mt.SetColor("_Color", Lin(m.col, m.col[3]));
            SetTex(mt, "_MainTex", m.map); SetTex(mt, "_EmisTex", m.emap); SetTex(mt, "_AlphaTex", m.amap);
            // 2026-12-20 指示 20261220185500154: 凹凸の絵・粗さの絵(緑)・金属の絵(青)。見本(three.js)と同じく、粗さ = roughness × 絵の緑、金属 = metalness × 絵の青、凹凸は normalScale を掛ける
            if (mt.HasProperty("_BumpMap")) { SetTex(mt, "_BumpMap", m.nmap); SetTex(mt, "_RoughTex", m.rmap); SetTex(mt, "_MetalTex", m.mmap);
                var ns = m.ns != null && m.ns.Length >= 2 ? m.ns : new float[] { 1, 1 }; mt.SetVector("_BumpScale", new Vector4(ns[0], ns[1], m.nmap >= 0 ? 1 : 0, 0)); }
            mt.SetFloat("_Cutoff", m.alphaTest);
            if (IsStdN(m)) { if (CullOffN(m)) mt.SetFloat("_Cull", 0); mt.enableInstancing = !NOINST; }   // ①・②(上の MERGECOL の前の説明)
            mt.SetFloat("_Falloff", FALLOFF ? 1 : 0);
            mt.SetFloat("_Src", m.blend == 0 ? (float)BlendMode.One : (float)BlendMode.SrcAlpha);
            mt.SetFloat("_Dst", m.blend == 0 ? (float)BlendMode.Zero : m.blend == 2 ? (float)BlendMode.One : (float)BlendMode.OneMinusSrcAlpha);
            mt.SetFloat("_ZW", m.zw);
            mt.SetFloat("_Fog", m.nofog == 1 ? 0 : 1);   // 見本の fog:false(流れ星)は霧を掛けない
            // 見本の面の向き: 0=表だけ 1=裏だけ 2=両面。点と板はいつも両面
            float cull = (d.k == 2 || d.k == 3) ? 0 : m.side == 0 ? 2 : m.side == 1 ? 1 : 0;
            mt.SetFloat("_Cull", cull);
            if (m.kind == "std" || m.kind == "stdT" || m.kind == "stdA" || m.kind == "ext")
            {
                mt.SetColor("_EmissionColor", Lin(m.emi, 1)); mt.SetFloat("_Metallic", m.metal); mt.SetFloat("_Glossiness", m.smooth); mt.SetFloat("_EnvI", m.envI);
                mt.SetFloat("_Frs", m.frs); mt.SetFloat("_LiqE", m.liq);   // v59: 見本の差し替え(瓶・グラスのふち、液体の発光。preview/script.js 710・712 行)
                mt.globalIlluminationFlags = MaterialGlobalIlluminationFlags.EmissiveIsBlack;
            }
            if (m.kind == "points") { mt.SetFloat("_Size", m.size); mt.SetFloat("_Att", m.att); }
            if (m.kind == "sprite") { mt.SetFloat("_Rot", m.rot); mt.SetFloat("_Att", m.att); }
            if (m.kind == "gen")
            {
                foreach (var u in m.u) mt.SetVector(u.n + "_", new Vector4(u.v[0], u.v.Length > 1 ? u.v[1] : 0, u.v.Length > 2 ? u.v[2] : 0, u.v.Length > 3 ? u.v[3] : 0));
                foreach (var u in m.u) if (u.v.Length == 1) mt.SetFloat(u.n + "_", u.v[0]);
                var e = d.M;   // 見本の modelMatrix(行ごと)
                for (int r = 0; r < 4; r++) mt.SetVector("_MR" + r, new Vector4(e[r], e[4 + r], e[8 + r], e[12 + r]));
                mt.SetFloat("_MOV", Mov(d) ? 1 : 0);   // 動く物の中の形は、動く物の Transform を掛ける(_MR はその中の置き場所)
            }
            int q = m.blend == 0 ? (m.alphaTest > 0 ? 2450 : 2000) : 3000;
            mt.renderQueue = q + Mathf.Clamp(d.ro, -50, 50);
            AssetDatabase.CreateAsset(mt, $"{BUILT}/{mt.name}_{matCount++}.mat");
            if (m.kind != "gen") MatCache[key] = mt;
            return mt;
        }

        // ================= 動く物(2026-12-13) =================
        // 見本の frame() を進めて記録した動き(周期1回分、キーを減らした物)を AnimationClip にし、動く物ごとに Animator で繰り返す。
        // 土台2つ = 動く物の親までの止まった行列を「回転×大きさ」「回転」に分けた物(ゆがみがあっても Transform で表せるため)
        static Transform[] AN = new Transform[0];
        static readonly string[] CH = { "m_LocalPosition.x", "m_LocalPosition.y", "m_LocalPosition.z", "m_LocalRotation.x", "m_LocalRotation.y", "m_LocalRotation.z", "m_LocalRotation.w", "m_LocalScale.x", "m_LocalScale.y", "m_LocalScale.z" };
        static void BuildAnim(Transform root)
        {
            var list = S.anim ?? new AnimNode[0]; AN = new Transform[list.Length];
            if (list.Length == 0) return;
            AssetDatabase.CreateFolder(BUILT, "Anim");
            var top = new GameObject("Moving").transform; top.SetParent(root, false);
            // 2026-12-15 [色] 指示 20261215113800070「魚が動いてない」: 海の生き物(sk=1)は群れごとの入れ物の下に置き、入れ物の Animator 1つで動かす。
            //   周期(長さ)ごとに1つの動き(AnimationClip)を作り、Animator の層に1つずつ置く(1匹ずつ Animator を付けると千を超えて重いため)
            var hold = new Dictionary<string, Transform>(); var clips = new Dictionary<string, List<AnimationClip>>(); var clipOf = new Dictionary<string, AnimationClip>();
            SK = new bool[list.Length];
            for (int i = 0; i < list.Length; i++)
            {
                var a = list[i];
                bool sk = (a.sk == 1 || XSKIN.Contains(a.grp)) && (a.par < 0 || (SK[a.par] && list[a.par].grp == a.grp));   // 親が別の群れなら今までどおり1つずつ
                SK[i] = sk;
                Transform up = a.par >= 0 ? AN[a.par] : top;
                if (sk && a.par < 0)
                {
                    if (!hold.TryGetValue(a.grp, out up)) { up = new GameObject($"Moving_{a.grp}").transform; up.SetParent(top, false); hold[a.grp] = up; clips[a.grp] = new List<AnimationClip>(); }
                }
                var b1 = new GameObject($"a{i}_{a.grp}_base").transform; b1.SetParent(up, false);
                b1.localPosition = V3(a.bp); b1.localRotation = Q(a.bq); b1.localScale = V3(a.bs);
                var b2 = new GameObject($"a{i}_{a.grp}_base2").transform; b2.SetParent(b1, false); b2.localRotation = Q(a.cq);
                var n = new GameObject($"a{i}_{a.grp}").transform; n.SetParent(b2, false);
                n.localPosition = new Vector3(a.ch[0].v[0], a.ch[1].v[0], a.ch[2].v[0]);
                n.localRotation = new Quaternion(a.ch[3].v[0], a.ch[4].v[0], a.ch[5].v[0], a.ch[6].v[0]);
                n.localScale = new Vector3(a.ch[7].v[0], a.ch[8].v[0], a.ch[9].v[0]);
                // 2026-12-14 r41: 最初の形は書き出した瞬間の形(見本の止めた形)。記録の始めは 30 秒動かした後なので使わない。Animator は動き出すと記録どおりに回る
                if (a.p0 != null && a.p0.Length == 10)
                {
                    n.localPosition = new Vector3(a.p0[0], a.p0[1], a.p0[2]);
                    n.localRotation = new Quaternion(a.p0[3], a.p0[4], a.p0[5], a.p0[6]);
                    n.localScale = new Vector3(a.p0[7], a.p0[8], a.p0[9]);
                }
                AN[i] = n;
                AnimationClip clip; string path = "";
                if (sk)
                {   // 群れの入れ物から見た道筋で、同じ長さの動きにまとめる
                    var h = hold[a.grp]; path = AnimationUtility.CalculateTransformPath(n, h);
                    string ck = $"{a.grp}_{a.len:0.000}";
                    if (!clipOf.TryGetValue(ck, out clip)) { clip = new AnimationClip { name = $"Moving_{a.grp}_{clips[a.grp].Count}" }; clipOf[ck] = clip; clips[a.grp].Add(clip); var cs = AnimationUtility.GetAnimationClipSettings(clip); cs.loopTime = true; cs.stopTime = a.len; AnimationUtility.SetAnimationClipSettings(clip, cs); }
                }
                else clip = new AnimationClip { name = n.name };
                for (int c = 0; c < 10; c++)
                {
                    var ch = a.ch[c]; var keys = new Keyframe[ch.t.Length];
                    bool smooth = ch.s != null && ch.s.Length == ch.t.Length;
                    for (int k = 0; k < keys.Length; k++)
                    {
                        if (smooth) { keys[k] = new Keyframe(ch.t[k], ch.v[k], ch.s[k], ch.s[k]); continue; }   // なめらか(to_unity.py が傾きつきで減らした物)
                        // 直線でつなぐ(記録を減らした時と同じつなぎ方)
                        float sl = k + 1 < keys.Length ? (ch.v[k + 1] - ch.v[k]) / Mathf.Max(1e-6f, ch.t[k + 1] - ch.t[k]) : 0;
                        float sr = k > 0 ? (ch.v[k] - ch.v[k - 1]) / Mathf.Max(1e-6f, ch.t[k] - ch.t[k - 1]) : sl;
                        keys[k] = new Keyframe(ch.t[k], ch.v[k], sr, k + 1 < keys.Length ? sl : sr);
                    }
                    clip.SetCurve(path, typeof(Transform), CH[c], new AnimationCurve(keys));
                }
                if (sk) continue;
                clip.EnsureQuaternionContinuity();
                var st = AnimationUtility.GetAnimationClipSettings(clip); st.loopTime = true; st.stopTime = a.len; AnimationUtility.SetAnimationClipSettings(clip, st);
                AssetDatabase.CreateAsset(clip, $"{BUILT}/Anim/{n.name}.anim");
                if (a.al != null && a.al.t != null && a.al.t.Length > 1) ALC[i] = clip;   // 濃さの動き(流れ星)は形ができてから足す(BuildAlpha)
                var ctrl = AnimatorController.CreateAnimatorControllerAtPathWithClip($"{BUILT}/Anim/{n.name}.controller", clip);
                var an = n.gameObject.AddComponent<Animator>(); an.runtimeAnimatorController = ctrl; an.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            }
            // 群れごとに Animator 1つ。長さごとの動きを層に1つずつ(層の重み 1。層ごとに動かす物が違うので重ならない)
            foreach (var kv in hold)
            {
                var ctrl = AnimatorController.CreateAnimatorControllerAtPath($"{BUILT}/Anim/Moving_{kv.Key}.controller");
                var cl = clips[kv.Key];
                for (int j = 0; j < cl.Count; j++)
                {
                    // 2026-12-23 [2F〜7F] 指示 20261223070500223「カゴが来てないのに扉が開いてる」(総点検 r5 の tsv 590〜593 行): 書き出しの動きでは扉とカゴはそろっているのに、
                    //   Unity の組み立てでだけ 1F・3F(lift0)・2F・7F(lift1)の扉がカゴの無い時に開く。四元数の向きそろえは to_unity.py の hchannels が済ませていて、
                    //   ここの EnsureQuaternionContinuity は傾きつきのキー(エルミート)を変える見当。エレベーターでは呼ばない(総点検の扉の行に曲線と書き出しの値を出して確かめる)
                    if (!kv.Key.StartsWith("lift")) cl[j].EnsureQuaternionContinuity();
                    AssetDatabase.CreateAsset(cl[j], $"{BUILT}/Anim/{cl[j].name}.anim");
                    AnimatorStateMachine sm;
                    if (j == 0) sm = ctrl.layers[0].stateMachine;
                    else
                    {
                        var L = new AnimatorControllerLayer { name = cl[j].name, defaultWeight = 1, stateMachine = new AnimatorStateMachine { name = cl[j].name, hideFlags = HideFlags.HideInHierarchy } };
                        AssetDatabase.AddObjectToAsset(L.stateMachine, ctrl); ctrl.AddLayer(L); sm = L.stateMachine;
                    }
                    sm.AddState("loop").motion = cl[j];
                }
                var an = kv.Value.gameObject.AddComponent<Animator>(); an.runtimeAnimatorController = ctrl; an.cullingMode = AnimatorCullingMode.AlwaysAnimate;
                Debug.Log($"[宇宙ホテル] 動く群れ {kv.Key}: 動きの長さ {cl.Count} 種類(Animator の層)");
            }
            Debug.Log($"[宇宙ホテル] 動く物: {list.Length} 個");
        }
        static bool[] SK = new bool[0];
        // 2026-12-15 [色] 指示 20261215121400073「流れ星はどこ行った」: 流れ星(見本 script.js 1266〜1279 行)の濃さ(opacity)を、形の材質の色の a として同じ動きに足す。
        //   色の r・g・b は材質の色のまま(a だけを動かすと他の成分が 0 になるのを避ける)
        static readonly Dictionary<int, AnimationClip> ALC = new Dictionary<int, AnimationClip>();
        static void BuildAlpha()
        {
            int n = 0;
            foreach (var kv in ALC)
            {
                var a = S.anim[kv.Key]; var r = AN[kv.Key].GetComponentInChildren<MeshRenderer>();
                if (r == null) throw new Exception($"[宇宙ホテル] 流れ星 a{kv.Key} の形が見つからない");
                string path = AnimationUtility.CalculateTransformPath(r.transform, AN[kv.Key]);
                var c = r.sharedMaterial.GetColor("_Color");
                var ka = new Keyframe[a.al.t.Length];
                for (int k = 0; k < ka.Length; k++)
                {
                    float sl = k + 1 < ka.Length ? (a.al.v[k + 1] - a.al.v[k]) / Mathf.Max(1e-6f, a.al.t[k + 1] - a.al.t[k]) : 0;
                    float sr = k > 0 ? (a.al.v[k] - a.al.v[k - 1]) / Mathf.Max(1e-6f, a.al.t[k] - a.al.t[k - 1]) : sl;
                    ka[k] = new Keyframe(a.al.t[k], a.al.v[k], sr, k + 1 < ka.Length ? sl : sr);
                }
                var clip = kv.Value;
                clip.SetCurve(path, typeof(MeshRenderer), "material._Color.r", AnimationCurve.Constant(0, a.len, c.r));
                clip.SetCurve(path, typeof(MeshRenderer), "material._Color.g", AnimationCurve.Constant(0, a.len, c.g));
                clip.SetCurve(path, typeof(MeshRenderer), "material._Color.b", AnimationCurve.Constant(0, a.len, c.b));
                clip.SetCurve(path, typeof(MeshRenderer), "material._Color.a", new AnimationCurve(ka));
                EditorUtility.SetDirty(clip); n++;
            }
            if (n > 0) { AssetDatabase.SaveAssets(); Debug.Log($"[宇宙ホテル] 流れ星: {n} 本・濃さの動きを足した"); }
            ALC.Clear();
        }
        static bool Mov(Draw d) => d.an >= 0 && d.an < AN.Length;
        static bool Skin(Draw d, Mat m) => Mov(d) && SK[d.an] && m.kind != "gen" && (d.k == 0 || d.k == 1);   // 骨で動かす形にまとめるか(点・板・自作シェーダーは今までどおり)   // 動く物の中の形か(前の書き出しには an が無い)
        static Vector3 V3(float[] a) => new Vector3(a[0], a[1], a[2]);
        static Quaternion Q(float[] a) => new Quaternion(a[0], a[1], a[2], a[3]);

        // ================= 形 =================
        // 2026-12-13 v12: 点光源の弱まり方を見本の式にする(SPACEHOTEL_FALLOFF=1)。v11 で、今の換算は光の近くが弱く遠くが強かった(計算)
        static bool SUN => Environment.GetEnvironmentVariable("SPACEHOTEL_SUN") == "1";   // v19: 既定は太陽なし(見本は建物の中に太陽を当てない。下の説明)
        static bool FALLOFF => Environment.GetEnvironmentVariable("SPACEHOTEL_FALLOFF") == "1";
        static bool NOSKYBOX => Environment.GetEnvironmentVariable("SPACEHOTEL_NOSKYBOX") == "1";   // 1 なら前の形(半径 3000 の空の形を置く)
        static bool NOFOLD => Environment.GetEnvironmentVariable("SPACEHOTEL_NOFOLD") == "1";   // 1 なら前の形(Unity の点光源 25 個、光ごとに描き足す)
        // 2026-12-13 v12 候補: 光を受ける物を分ける升目の大きさ(m)。0 なら今までどおり材質ごとに1つ
        // 2026-12-20 指示 20261220200900156: 絵(凹凸)付きのモデル(7F の ArmChair 01・2F の Sofa 02)は 64 脚が1つの形にまとまり、箱が階全体になって
        //   1F ロビーからも 7F の椅子を全部描いていた。モデルだけ 8m の升目ごとに分け、見えない升目を描かないようにする(見た目は同じ)。"0" で分けない
        static float MODELCELL => float.TryParse(Environment.GetEnvironmentVariable("SPACEHOTEL_MODELCELL") ?? "8", out var c) ? c : 8;
        static float CELL => float.TryParse(Environment.GetEnvironmentVariable("SPACEHOTEL_CELL") ?? "", out var c) ? c : 0;
        // 2026-12-20 指示 20261220120400116(軽量化の目標: 描く回数 最大 100、docs/weight-goals.md): 色だけ違う材質を1つにまとめ、色は頂点の色に入れる。
        //   予約表 r10 の内訳で、01 ロビーの描く回数 1042 のうち約 960 が「材質ごとに1つにまとめた形」だった(色だけ違う材質 1013 → 色を外すと 139)。
        //   シェーダーは _Color×頂点の色(Basic.shader 34 行・SpaceHotelStd.cginc 51 行)なので、_Color を白にして色を頂点に移しても掛け算は同じ。
        //   頂点の色は Unity が色空間の変換をしない(SetColor の _Color は Lin()→変換で見本の値に戻る)ので、見本の値(m.col)をそのまま掛ける。既定で使う。0 で外す
        // 2026-12-20 指示 20261220150800135「44Mバイトか、、」「まあそうだな」: 絵の一番長い辺の上限。4096×2048 の絵が 6 枚(t1・t2・t8・t9・t15・t16)あり、
        //   上げる大きさ(Windows 42 MB)の多くを占める見当。2048 にして、見本との比べ(4項目)と上げる大きさを予約表で測る。SpaceHotelTexImport も同じ値を読む
        public static int TEXMAX => int.TryParse(Environment.GetEnvironmentVariable("SPACEHOTEL_TEXMAX") ?? "", out var v) ? v : 2048;
        // 2026-12-21 指示 20261221092700167(「Unity で重さを測り、増えるなら分けて描く等の軽くする方法も一緒に」): 予約表 r32 で 2F の椅子 116 脚(Modern Arm Chair 01)が
        //   三角形 最大 2.49M→3.76M・上げる大きさ Windows 51.9→72.8 MB になり捨てられた。原因は2つ(どちらも見た目は変えずに外せる):
        //   ① 両面の材質(見本の side=2)を、裏返した写しを足して描いていた(三角形が2倍)。凹凸の絵付きのモデル(StdN)だけ Cull Off で1枚を両面に描く(NOCULLOFF=1 で前の形)
        //   ② 同じ形を何脚も、1脚ずつ頂点を焼いて1つの形にまとめていた(116 脚分の頂点を持つ)。同じ形が2つ以上のモデルは形を1つだけ持ち、置き場所ごとに描く(GPU インスタンシング、NOINST=1 で前の形)
        static bool NOCULLOFF => Environment.GetEnvironmentVariable("SPACEHOTEL_NOCULLOFF") == "1";
        static bool NOINST => Environment.GetEnvironmentVariable("SPACEHOTEL_NOINST") == "1";
        static bool IsStdN(Mat m) => m != null && m.kind == "std" && (m.nmap >= 0 || m.rmap >= 0 || m.mmap >= 0);
        static bool CullOffN(Mat m) => !NOCULLOFF && IsStdN(m) && m.side == 2;
        static bool MERGECOL => Environment.GetEnvironmentVariable("SPACEHOTEL_MERGECOL") != "0";
        // 2026-12-22 指示 20261222081800195(軽量化 00116 の目標 描く回数 100 以下へ): 予約表 r36 の 01 ロビー入口 669 回の内訳を、Builder のまとめ方を写した見当(/tmp の sim)で分けると
        //   半透明の升目 287・自作シェーダー(gen)149・動く物 102・色まとめ 84・板(sprite)など 76。見た目を変えずに減らせる4つをまとめる(DRAWMERGE=0 で前の形):
        //   ① 半透明: 色だけ違う材質を1つにし色(不透明度も)は頂点へ(Basic.shader・SpaceHotelStd.cginc は _Color×頂点の色、a も掛かる)。升目は TCELL(既定 6 m、前と同じ)
        //   ② 足し合わせの光(blend 2): 描く順で色が変わらない(足し算)ので、色だけ違う材質を1つに
        //   ③ 板(sprite): 色だけ違う材質を1つに(Sprite.shader に頂点の色を掛ける。まとめない板は頂点の色が白で前と同じ)
        //   ④ 止まった自作シェーダーの形: 同じシェーダー・同じ値の材質を1つにし、見本の modelMatrix は材質の _MR でなく頂点の TEXCOORD5〜7 に持たせる(gen_shaders.py の _MRV)
        //   描く順: 材質の描く順(renderQueue = 3000 + ro)が違う物はまとめない。半透明は TCELL の升目ごとに分け、奥からの順を升目の単位で残す
        static bool DRAWMERGE => Environment.GetEnvironmentVariable("SPACEHOTEL_DRAWMERGE") != "0";
        // 切り分け用: まとめる物を文字で選ぶ(T=① 半透明・A=② 足し合わせ・S=③ 板・G=④ 自作シェーダー・K=⑤ 骨で動く形の色・L=⑤ エレベーターと天球儀を骨で)。06 の色の差の元を予約表で探すため
        static string DMSET => Environment.GetEnvironmentVariable("SPACEHOTEL_DM") ?? DMDEF;
        const string DMDEF = "TASGKLPYXWOIMZQVU";   // 全部入り(P=⑥ 材質の値を頂点へ、00199 で足した)。③ 板のまとめは 06 の色の差 4.8→6.2・07 は 8.9→5.5(r61)を本人が画で見て入れると決めた(指示 20261222120100199「減るならいいんじゃない？」)
        static bool DM(char c) => DRAWMERGE && DMSET.IndexOf(c) >= 0;
        // Y(r66 の続き): ⑥ で材質の値を頂点へ移すと、建物全部に広がる大きな群れ(壁・床など)に小さな物が足され、01 で見える三角形が 3.06→3.23M に増えて捨てられた。
        //   三角形の合計が PCYBIG 以上の群れだけ、高さ PCY m ごとに分ける(手元の見積もり: 描く回数 最大 325→294・三角形 3.03M のまま)
        static float PCY => float.TryParse(Environment.GetEnvironmentVariable("SPACEHOTEL_PCY") ?? "", out var c) && c > 0 ? c : 13f;
        static long PCYBIG => long.TryParse(Environment.GetEnvironmentVariable("SPACEHOTEL_PCYBIG") ?? "", out var c) && c > 0 ? c : 200000;
        static readonly Dictionary<string, long> FamTri = new Dictionary<string, long>();
        // r67: 全部の draw を回す所で S.mats[d.m] を直に読み、床の鏡(k=4、材質の番号が無い)で IndexOutOfRange になって組み立てが止まった。全部を回す所は MatOf を使う(selftest が見張る)
        static Mat MatOf(Draw d) => d.m >= 0 && d.m < S.mats.Length ? S.mats[d.m] : null;
        static string ColSg(Mat m) => PVOK(m) ? "P|" + SigPV(m) : Sig(m, true);
        static long DrawTri(Draw d, Mat m)
        {
            if (d.k != 0) return 0; var g = S.geos[d.g]; int n = g.idx >= 0 ? g.inum : g.vn;
            int c = d.c < 0 ? n - d.s : Math.Min(d.c, n - d.s); return c / 3 * (m.side == 2 && (m.kind == "std" || m.kind == "stdT" || m.kind == "stdA" || m.kind == "ext") && !IsStdN(m) ? 2 : 1);
        }
        // r69 の続き: 半透明の色まとめ(①)だけ升目を 48 m に(01 で半透明が約120回と一番多い。手元の見積もり 最大 282→254・三角形 3.03→3.05M)。板と自作シェーダーは TCELL のまま
        static float TCELLT => float.TryParse(Environment.GetEnvironmentVariable("SPACEHOTEL_TCELLT") ?? "", out var c) && c > 0 ? c : (DRAWMERGE ? 48 : TCELL);
        static float TCELL => float.TryParse(Environment.GetEnvironmentVariable("SPACEHOTEL_TCELL") ?? "", out var c) && c > 0 ? c : (DRAWMERGE ? 24 : 6);   // r54(6 m)でも 06 の色の差は 6.2 のままで、升目は元でなかった(描く回数は 302→415 に増えた)。24 m に戻す
        static string Cell(Draw d, float cs) { Vector3 c = Fz(new Vector3(d.M[12], d.M[13], d.M[14])); return $"{Mathf.FloorToInt(c.x / cs)}_{Mathf.FloorToInt(c.y / cs)}_{Mathf.FloorToInt(c.z / cs)}"; }
        static int SigNo(string sg) { if (!ColSig.TryGetValue(sg, out int si)) { si = ColSig.Count; ColSig[sg] = si; } return si; }
        static bool ColKind(Mat m) => m.kind == "basic" || m.kind == "std" || m.kind == "stdT" || m.kind == "stdA" || m.kind == "ext";
        // ⑤ 2026-12-22 00195 の2回目: エレベーターのカゴ2つ(lift0・lift1)と天球儀(armi)も、海の生き物と同じく群れごとの骨で動かす形にする(動く物ごと・材質ごとに描いていた 01 の 102 回の多く)。
        //   動きは同じ記録(位置・向き・大きさ)を骨に掛けるだけ。濃さも動く流れ星(meteor)と看板(sign)はそのまま。骨で動かす形は色だけ違う材質も1つに(色は頂点へ)
        static readonly HashSet<string> XSKIN = new HashSet<string>((Environment.GetEnvironmentVariable("SPACEHOTEL_XSKIN") ?? (DM('L') ? "lift0,lift1,armi" : "")).Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries));
        // ⑥ 2026-12-22 指示 20261222120100199: 金属感・光沢・映り込みの強さ・発光の色だけ違う材質も1つに(値は頂点の TEXCOORD3・2、シェーダーの _PV)。
        //   手元の見当で 01 の描く回数 約 325→273。凹凸の絵付き(StdN)・自作の光(ext)は対象外。P を外すと前の形
        static bool PVOK(Mat m) => DM('P') && (m.kind == "std" || m.kind == "stdT" || m.kind == "stdA" || m.kind == "basic") && !IsStdN(m);
        static string SigPV(Mat m) => string.Join("|", m.kind, m.prog, MapKey(m), m.emap, m.amap, m.nmap, m.rmap, m.mmap, m.ns == null ? "" : string.Join(",", m.ns), m.alphaTest, m.blend, m.side, m.zw, m.zt, m.vcol, m.nofog, m.frs, m.liq);
        // V(2026-12-22 指示 20261222120100199「材質の種類を見た目を変えずに減らす」): 自作シェーダーが vert だけで使う数1つ(gen_shaders.py の _UPV_名前)は、
        //   値を頂点の ex.y に持たせ、値だけ違う材質を1つにする(G18 の泡は高さ H だけ違う材質が 23 個)
        static readonly Dictionary<int, string> UPVC = new Dictionary<int, string>();
        static string UpvName(Mat m)
        {
            if (!DM('V') || m.kind != "gen" || m.u == null) return null;
            if (UPVC.TryGetValue(m.prog, out var s)) return s;
            s = null; var sh = Shader.Find("SpaceHotel/G" + m.prog);
            if (sh != null) { var tm = new Material(sh); foreach (var u in m.u) if (u.tex < 0 && u.v != null && u.v.Length == 1 && tm.HasProperty("_UPV_" + u.n)) { s = u.n; break; } UnityEngine.Object.DestroyImmediate(tm); }
            UPVC[m.prog] = s; return s;
        }
        static float UpvVal(Mat m) { var n = UpvName(m); if (n == null) return 0; foreach (var u in m.u) if (u.n == n) return u.v[0]; return 0; }
        static string GenSig(Mat m) { var up = UpvName(m); return "gen|" + Sig(m) + "|" + string.Join(";", Array.ConvertAll(m.u ?? new Uni[0], u => u.n + "=" + u.tex + ":" + (u.n == up ? "v" : string.Join(",", u.v)))); }
        static readonly Dictionary<string, int> ColSig = new Dictionary<string, int>();
        static readonly Dictionary<string, Material> ColMat = new Dictionary<string, Material>();
        static bool ColMergeable(Mat m, Draw d) => MERGECOL && (d.k == 0 || d.k == 1) && m.blend == 0
            && (m.kind == "basic" || m.kind == "std" || m.kind == "stdT" || m.kind == "stdA" || m.kind == "ext");
        // X(r70 の続き): 光を受けない材質(basic)で、絵だけ違う物を1つに。同じ大きさ・色空間・繰り返し・ずらし・流れの絵を Texture2DArray(同じ大きさの絵を重ねた1枚)に束ね、
        //   何枚目かを頂点(TEXCOORD4)に入れる(シェーダー SpaceHotel/BasicArr)。束ねるのは 512 以下の絵だけ(束は圧縮しないので大きい絵は重くなる)。
        //   手元の数え(29 か所の見え方を真似る道具): 描く回数 最大 254→224・三角形はそのまま。Unity の資料: https://docs.unity.com/ko-kr/engine/6000.7/manual/materials-and-shaders/textures/class-texture2darray/use-in-shader
        static readonly Dictionary<int, string> ArrCls = new Dictionary<int, string>();
        static readonly Dictionary<string, List<int>> ArrTex = new Dictionary<string, List<int>>();
        static readonly Dictionary<string, Texture2DArray> ArrAsset = new Dictionary<string, Texture2DArray>();
        const int ARRMAX = 512;
        static bool ArrCand(Mat m) => m.kind == "basic" && m.map >= 0 && m.emap < 0 && m.amap < 0;
        static bool ArrOK(Mat m) => DM('X') && ArrCand(m) && ArrCls.ContainsKey(m.map);
        static string MapKey(Mat m) => ArrOK(m) ? "A" + ArrCls[m.map] : m.map.ToString();
        static void ArrPlan()
        {
            ArrCls.Clear(); ArrTex.Clear(); ArrAsset.Clear(); if (!DM('X')) return;
            foreach (var m in S.mats)
            {
                if (!ArrCand(m) || TEX[m.map] == null) continue; var tx = TEX[m.map]; var t = S.texs[m.map];
                if (Math.Max(tx.width, tx.height) > ARRMAX) continue;
                string ck = $"{tx.width}x{tx.height}_{t.srgb}_{t.wrapS}_{t.wrapT}_{t.rep[0]},{t.rep[1]}_{t.ofs[0]},{t.ofs[1]}_" + (t.scr != null ? string.Join(",", t.scr) : "");
                if (!ArrTex.TryGetValue(ck, out var l)) { l = new List<int>(); ArrTex[ck] = l; }
                if (!l.Contains(m.map)) l.Add(m.map);
            }
            foreach (var kv in ArrTex) if (kv.Value.Count >= 2) foreach (int ti in kv.Value) ArrCls[ti] = kv.Key;
        }
        static Texture2DArray GetArr(string ck)
        {
            if (ArrAsset.TryGetValue(ck, out var a)) return a;
            var l = ArrTex[ck]; var t0 = S.texs[l[0]]; var x0 = TEX[l[0]];
            a = new Texture2DArray(x0.width, x0.height, l.Count, TextureFormat.RGBA32, true, t0.srgb != 1) { name = "Arr" + ArrAsset.Count };
            for (int i = 0; i < l.Count; i++)
            {
                var tmp = new Texture2D(2, 2, TextureFormat.RGBA32, false, t0.srgb != 1);
                ImageConversion.LoadImage(tmp, File.ReadAllBytes($"{DATA}/Tex/{S.texs[l[i]].file}"));
                if (tmp.width != x0.width || tmp.height != x0.height) throw new Exception($"束の絵の大きさが違う: {S.texs[l[i]].file}");
                a.SetPixels32(tmp.GetPixels32(), i, 0); UnityEngine.Object.DestroyImmediate(tmp);
            }
            a.wrapModeU = Wrap(t0.wrapS); a.wrapModeV = Wrap(t0.wrapT); a.filterMode = FilterMode.Trilinear; a.anisoLevel = 8;
            a.Apply(true, false);
            AssetDatabase.CreateAsset(a, $"{BUILT}/{a.name}.asset"); ArrAsset[ck] = a; return a;
        }
        static string Sig(Mat m, bool x = false) => string.Join("|", m.kind, m.prog, x ? (object)MapKey(m) : m.map, m.emap, m.amap, m.nmap, m.rmap, m.mmap, m.ns == null ? "" : string.Join(",", m.ns), m.alphaTest, m.blend, m.side, m.zw, m.zt, m.vcol, m.nofog,
            m.metal, m.smooth, m.envI, m.frs, m.liq, m.emi == null ? "" : string.Join(",", m.emi));
        // M(r78 の続き、指示 20261222120100199): 升目・高さで分けただけの形どうしは、材質を1つにして使い回す(描く回数は同じだが、描き方の切り替え SetPass が減る)。
        //   点光源のまとめ(FoldLights)は全部の材質に同じ値を入れるので、使い回しても変わらない
        static bool MSH => DM('M');
        static string MatKey(string key) => key.StartsWith("gm") ? (DM('U') ? System.Text.RegularExpressions.Regex.Replace(key, @"^gm\d+_", "gm_") : key) : System.Text.RegularExpressions.Regex.Replace(key, @"_(-?\d+_-?\d+_-?\d+|y-?\d+)$", "");   // 動く物の鍵(gm…)は升目を持たない
        // U(2026-12-22 指示 20261222120100199「材質の種類を見た目を変えずに減らす」): 動く物の中の自作シェーダーの形(gm…)は、動く物が違っても同じ材質を使い回す。
        //   置き場所は頂点(_MRV)、動きは描く物の Transform(_MOV、unity_ObjectToWorld)から読むので、材質の値は動く物ごとに違わない(01 でクジラ 12 材質→2 の見当)
        static Material GenMergeMat(int mi, Draw d, string mk)
        {
            if (ColMat.TryGetValue("G|" + mk, out var c)) return c;
            var mt = MakeMat(mi, d); ColMat["G|" + mk] = mt; return mt;
        }
        static Material ColMergeMat(int mi, Draw d, string key)
        {   // まとめた形の材質 = その材質の写しで _Color だけ白(色は頂点に入る)
            if (ColMat.TryGetValue(key, out var c)) return c;
            var mt = new Material(MakeMat(mi, d)) { name = key }; mt.SetColor("_Color", Color.white);
            AssetDatabase.CreateAsset(mt, $"{BUILT}/{mt.name}_{matCount++}.mat"); ColMat[key] = mt; return mt;
        }

        static void BuildMeshes(Transform root)
        {
            MatCache.Clear(); ColSig.Clear(); ColMat.Clear(); matCount = 0;
            var groups = new Dictionary<string, Grp>(); var order = new List<Grp>();
            var instN = new Dictionary<string, int>(); var inst = new List<Draw>();   // ② 同じ形のモデルを数える
            foreach (var d in S.draws) if (InstOk(d)) { string ik = InstKey(d); instN[ik] = instN.TryGetValue(ik, out int q0) ? q0 + 1 : 1; }
            ArrPlan(); FarMesh.Clear();   // X(上の説明)・I
            FamTri.Clear(); if (DM('Y')) foreach (var d in S.draws) { var m0 = MatOf(d); if (m0 != null && ColMergeable(m0, d)) { string f0 = ColSg(m0); FamTri[f0] = (FamTri.TryGetValue(f0, out long t0) ? t0 : 0) + DrawTri(d, m0); } }
            AssetDatabase.StartAssetEditing();
            try
            {
                for (int di = 0; di < S.draws.Length; di++)
                {
                    var d = S.draws[di];
                    if (d.k == 4) { var gm = new Grp { name = "Floor_Mirror", mirror = true, collide = true }; AddMesh(gm, d, null, false); order.Add(gm); continue; }
                    var m = S.mats[d.m];
                    bool gen = m.kind == "gen";
                    if (InstOk(d) && instN[InstKey(d)] >= 2 && InstTRS(d, out _, out _, out _)) { inst.Add(d); continue; }   // ② 置き場所ごとに描く(下の PlaceInstances)
                    string key;
                    if (gen && DM('G') && !Mov(d) && (d.k == 0 || d.k == 1 || d.k == 2)) key = $"g{SigNo(GenSig(m))}_{d.k}_{d.ro}" + (m.blend != 0 ? "_" + Cell(d, TCELL) : "");   // ④(r59: 足し合わせも升目ごと。半透明のガラスとの描く順を升目の単位で残す)
                    else if (gen && DM('W') && Mov(d) && (d.k == 0 || d.k == 1 || d.k == 2)) key = $"gm{d.an}_{SigNo(GenSig(m))}_{d.k}_{d.ro}";   // W(r72 の続き): 動く物(クジラなど)の中の自作シェーダーの形も、同じ動く物・同じ材質なら1つに(置き場所は頂点の _MRV、動きは _MOV。01 で動く自作シェーダーが 20 回)
                    else if (gen) key = "g" + di;
                    else if (Skin(d, m) && DM('K') && MERGECOL && ColKind(m)) key = DM('Z') ? $"cK{SigNo("K|" + Sig(m))}_{d.k}_{d.ro}" : $"cK{SigNo("K|" + Sig(m))}_{S.anim[d.an].grp}_{d.k}_{d.ro}";   // Z(r79 の続き): 群れ(魚・クラゲなど)が違っても同じ材質なら1つの骨の形に(骨は動く物の Transform なので群れをまたいでよい)   // ⑤ 骨で動かす形の色まとめ(c で始まる鍵は色を頂点へ)
                    else if (Skin(d, m)) key = $"s_{S.anim[d.an].grp}_m{d.m}_{d.k}";   // 骨で動かす形は群れと材質ごとに1つ
                    else if (DM('Q') && MERGECOL && d.k == 2 && m.kind == "points" && !Mov(d)) key = $"cP{SigNo("Q|" + string.Join("|", m.map, m.att, m.blend, m.zw, m.nofog, m.vcol, m.side))}_{d.ro}";   // Q(r80 の続き): 大きさ・色だけ違う点の材質を1つに(色は頂点の色、大きさは頂点の TEXCOORD0.x、Points の _PSZ)
                    else if (Mov(d)) key = $"a{d.an}_m{d.m}_{d.k}";   // 動く物の中の形は、その動く物ごとにまとめる
                    else if (DM('T') && MERGECOL && d.k == 0 && m.blend == 1 && ColKind(m))
                        key = $"cT{SigNo("T|" + Sig(m, true))}_{d.ro}_{Cell(d, TCELLT)}";   // ①(c で始まる鍵は色を頂点へ)。⑥ は半透明に使わない(r65 でバーのクラゲが白く飛んだ: 06 6.2→23.6)
                    else if (DM('A') && MERGECOL && (d.k == 0 || d.k == 1) && m.blend == 2 && ColKind(m))
                        key = $"cA{SigNo("A|" + Sig(m, true))}_{d.k}_{d.ro}";   // ②
                    else if (DM('S') && MERGECOL && d.k == 3 && m.kind == "sprite")
                        key = $"cS{SigNo("S|" + Sig(m) + "|" + m.rot + "|" + m.att)}_{d.ro}_{Cell(d, TCELL)}";   // ③(r59: 足し合わせの板も升目ごと。建物全部の光の板が1つになり、ガラスとの描く順が変わった見当)
                    else if (d.k == 0 && m.blend == 1)
                    {   // 半透明は奥から順に描くため、升目(TCELL、前は 6m)ごとに分ける
                        key = $"t{d.m}_{Cell(d, TCELL)}";
                    }
                    else if (CELL > 0 && d.k == 0 && (m.kind != "basic" || m.blend == 0))
                    {   // SPACEHOTEL_CELL=8: 光を受ける物を 8m の升目ごとに分ける。1つにまとめると箱が部屋全体になり、
                        // 25 個の光が全部の物に掛かって、光ごとの描き直し(ForwardAdd)が全部の物に起きるため。光の計算は同じなので見た目は変わらない。
                        // v14: 光を受けない不透明の物(basic)も升目に分ける(頂点の28%が部屋全体の1つの箱で、どこを向いても全部描いていたため。撮る時間を減らす)
                        Vector3 c = Fz(new Vector3(d.M[12], d.M[13], d.M[14]));
                        key = $"m{d.m}_{d.k}_{Mathf.FloorToInt(c.x / CELL)}_{Mathf.FloorToInt(c.y / CELL)}_{Mathf.FloorToInt(c.z / CELL)}";
                    }
                    else if (MODELCELL > 0 && d.k == 0 && m.blend == 0 && m.nmap >= 0)
                    {   // 絵(凹凸)付きのモデルは升目ごと(MODELCELL、上の説明)
                        Vector3 c = Fz(new Vector3(d.M[12], d.M[13], d.M[14]));
                        key = $"n{d.m}_{Mathf.FloorToInt(c.x / MODELCELL)}_{Mathf.FloorToInt(c.y / MODELCELL)}_{Mathf.FloorToInt(c.z / MODELCELL)}";
                    }
                    else if ((DM('D') || DM('R')) && d.k == 0 && m.blend == 0 && ColMergeable(m, d) && DrawDiag(d) < SMALL)
                    {   // D・R(試し、指示 20261222120100199): 小物(差し渡し SMALL m 未満)を 8 m の升目ごとにまとめ、遠くで消す(D)か粗い形にする(R)
                        Vector3 c = Fz(new Vector3(d.M[12], d.M[13], d.M[14]));
                        key = $"cq{SigNo(ColSg(m))}_{Mathf.FloorToInt(c.x / 8)}_{Mathf.FloorToInt(c.y / 8)}_{Mathf.FloorToInt(c.z / 8)}";
                    }
                    else if (ColMergeable(m, d))
                    {   // 色だけ違う材質をまとめる(MERGECOL、上の説明)
                        string sg = ColSg(m); if (!ColSig.TryGetValue(sg, out int si)) { si = ColSig.Count; ColSig[sg] = si; }   // ⑥
                        key = $"c{si}_{d.k}";
                        if (DM('Y') && FamTri.TryGetValue(sg, out long ft) && ft >= PCYBIG) key += "_y" + Mathf.FloorToInt(d.M[13] / PCY);   // Y(上の説明)
                    }
                    else key = $"m{d.m}_{d.k}";
                    if (!groups.TryGetValue(key, out var G))
                    {
                        bool ci = key.StartsWith("c");
                        bool gm = gen && key.Contains("_");   // ④ の鍵だけ "_" を含む(まとめない形は "g" + 番号)
                        G = new Grp { name = key + "_" + m.kind, mat = ci ? ColMergeMat(d.m, d, MSH ? MatKey(key) : key) : (gm && MSH ? GenMergeMat(d.m, d, MatKey(key)) : MakeMat(d.m, d)), gen = gen, colIn = ci, genMerge = gm, pv = ci && PVOK(m) && m.blend == 0 && (m.kind == "std" || m.kind == "stdT" || m.kind == "stdA") && !key.StartsWith("cT") && !key.StartsWith("cA") && !key.StartsWith("cS") && !key.StartsWith("cK") };
                        if (ci && ArrOK(m) && !key.StartsWith("cK") && !key.StartsWith("cS"))
                        {   // r71: シェーダーを差し替えると描く順(renderQueue)が既定に戻り、足し合わせの光が空より先に描かれて消えた(05〜07・12 の色の差が悪化)。描く順を残す
                            // X: 絵の束から何枚目かを頂点で選ぶ。_MainTex(繰り返し・ずらし・流れ)の値はそのまま使う
                            G.arr = true; int rq = G.mat.renderQueue; G.mat.shader = Shader.Find("SpaceHotel/BasicArr"); G.mat.renderQueue = rq; G.mat.SetTexture("_MainArr", GetArr(ArrCls[m.map]));
                        }
                        if (key.StartsWith("cP")) G.mat.SetFloat("_PSZ", 1);   // Q
                        if (G.pv) G.mat.SetFloat("_PV", 1);   // ⑥ 金属感・光沢・映り込み・発光は頂点から
                        if (gm) G.mat.SetFloat("_MRV", 1); if (gm && UpvName(m) != null) G.mat.SetFloat("_UPV_" + UpvName(m), 1);   /* V */   // ④ 見本の modelMatrix は頂点から(同じ材質を写した形どうしでは _MR が違うため)
                        G.topo = d.k == 1 ? MeshTopology.Lines : MeshTopology.Triangles; G.small = key.StartsWith("cq");
                        G.collide = false;   // 2026-12-23 指示 00227・00228: 当たり判定は BuildCollision が描く形のまとめと別に作る(まとめの最初の物の種類で決めていたので、まとめが広がると机・カウンター・扉から消えた)
                        if (Skin(d, m)) G.skin = true; else if (Mov(d)) G.parent = AN[d.an];
                        groups[key] = G; order.Add(G);
                    }
                    bool std = m.kind == "std" || m.kind == "stdT" || m.kind == "stdA" || m.kind == "ext";
                    int v0 = G.v.Count;
                    if (d.k == 0 || d.k == 1) AddMesh(G, d, m, std);
                    else if (d.k == 2) AddPoints(G, d, m);
                    else if (d.k == 3) AddSprite(G, d);
                    if (G.skin)
                    {   // 足した頂点は動く物から見た位置。どの骨(動く物)に付くかを覚える
                        var bt = AN[d.an];
                        if (!G.bi.TryGetValue(bt, out int b)) { b = G.bones.Count; G.bones.Add(bt); G.bi[bt] = b; }
                        for (int q = v0; q < G.v.Count; q++) G.bone.Add(b);
                    }
                }
            }
            finally { AssetDatabase.StopAssetEditing(); }

            string meshPath = $"{BUILT}/Meshes.asset"; bool first = true;
            var mirrorMat = new Material(Shader.Find("SpaceHotel/Mirror")) { name = "Mirror" };
            foreach (var G in order)
            {
                if (G.v.Count == 0) continue;
                GameObject sgo = null; Matrix4x4[] bp = null;
                if (G.skin)
                {   // 骨で動かす形: 頂点を「動く物から見た位置」から形の置き場所(root)から見た位置に直し、骨ごとの元の姿(bindpose)を持たせる
                    sgo = new GameObject(G.name); sgo.transform.SetParent(root, false);
                    bp = new Matrix4x4[G.bones.Count]; var B = new Matrix4x4[G.bones.Count]; var BN = new Matrix4x4[G.bones.Count];
                    for (int b = 0; b < B.Length; b++) { B[b] = sgo.transform.worldToLocalMatrix * G.bones[b].localToWorldMatrix; bp[b] = B[b].inverse; BN[b] = bp[b].transpose; }
                    for (int q = 0; q < G.v.Count; q++) { int b = G.bone[q]; G.v[q] = B[b].MultiplyPoint3x4(G.v[q]); G.n[q] = BN[b].MultiplyVector(G.n[q]).normalized; }
                }
                var mesh = new Mesh { name = G.name, indexFormat = G.v.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
                mesh.SetVertices(G.v); mesh.SetNormals(G.n); mesh.SetUVs(0, G.uv); mesh.SetColors(G.col);
                if (G.uv1.Count == G.v.Count) mesh.SetUVs(1, G.uv1);
                if (G.lp.Count == G.v.Count) { mesh.SetUVs(2, G.lp); mesh.SetUVs(3, G.ln); }
                if (G.ex.Count == G.v.Count) mesh.SetUVs(4, G.ex);
                if (G.arr) { if (G.sl.Count != G.v.Count) throw new Exception("絵の束の何枚目かの数が頂点の数と違う: " + G.name); mesh.SetUVs(4, G.sl); }   // X
                if (G.mr0.Count == G.v.Count && G.genMerge) { mesh.SetUVs(5, G.mr0); mesh.SetUVs(6, G.mr1); mesh.SetUVs(7, G.mr2); }
                if (G.pv && !G.gen && G.pv3.Count == G.v.Count) { mesh.SetUVs(2, G.pv2); mesh.SetUVs(3, G.pv3); }   // ⑥
                mesh.SetIndices(G.idx.ToArray(), G.topo, 0);
                mesh.RecalculateBounds();
                if (G.mat != null && G.mat.HasProperty("_BumpMap")) mesh.RecalculateTangents();   // 凹凸の絵は形の接線が要る(指示 20261220185500154、ほかの形には足さない)
                Renderer mr; GameObject go;
                if (G.skin)
                {
                    var bw = new BoneWeight[G.v.Count];
                    for (int q = 0; q < bw.Length; q++) bw[q] = new BoneWeight { boneIndex0 = G.bone[q], weight0 = 1 };
                    mesh.boneWeights = bw; mesh.bindposes = bp;
                    if (first) { AssetDatabase.CreateAsset(mesh, meshPath); first = false; } else AssetDatabase.AddObjectToAsset(mesh, meshPath);
                    go = sgo; var smr = go.AddComponent<SkinnedMeshRenderer>();
                    smr.sharedMesh = mesh; smr.bones = G.bones.ToArray(); smr.rootBone = go.transform; smr.quality = SkinQuality.Bone1; smr.updateWhenOffscreen = false;
                    var bb = mesh.bounds; bb.Expand(400f); smr.localBounds = bb;   // 泳いで出て行っても消えないように広く(見本の建物は差し渡し 100 m ほど)
                    mr = smr;
                }
                else
                {
                    if (first) { AssetDatabase.CreateAsset(mesh, meshPath); first = false; } else AssetDatabase.AddObjectToAsset(mesh, meshPath);
                    go = new GameObject(G.name); go.transform.SetParent(G.parent != null ? G.parent : root, false);
                    go.AddComponent<MeshFilter>().sharedMesh = mesh;
                    mr = go.AddComponent<MeshRenderer>();
                }
                if (G.mirror)
                {
                    if (G.mat == null) { mirrorMat.SetColor("_Tint", MirrorTint()); AssetDatabase.CreateAsset(mirrorMat, $"{BUILT}/Mirror.mat"); G.mat = mirrorMat; }
                }
                mr.sharedMaterial = G.mat;
                mr.shadowCastingMode = ShadowCastingMode.Off; mr.receiveShadows = false;
                mr.lightProbeUsage = LightProbeUsage.Off;
                mr.reflectionProbeUsage = G.mirror ? ReflectionProbeUsage.BlendProbes : ReflectionProbeUsage.Off;   // 鏡の床だけロビーの映り込み、ほかは見本と同じ光る板の映り込み
                // 2026-12-14 [2F〜7F](動く物を main に入れる時): 動く物も床の映り込みに焼く。前(9y6b9p)は焼かなかったが、見本の床の鏡(Reflector)は毎コマ描くので天球儀も映る。
                // 比べの画は時刻 10 秒で止めた姿(= 動きの 0 秒の姿)なので、焼いた姿と同じ。動いても天球儀は縦の軸で回る輪で、映る形はほぼ変わらない
                GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.ReflectionProbeStatic
                    | (DM('O') && !G.skin && G.parent == null ? StaticEditorFlags.OccludeeStatic | (G.mat != null && G.mat.renderQueue < 2500 ? StaticEditorFlags.OccluderStatic : 0) : 0));   // O(下の説明)
                if (G.collide) go.AddComponent<MeshCollider>().sharedMesh = mesh;
                if (G.small) AddFarLod(go, mr, mesh, QH, DM('R'), meshPath, ref first);   // D・R
            }
            PlaceInstances(root, inst, meshPath, ref first);
        }

        // ================= 当たり判定(2026-12-23 指示 20261223070900227「入口の扉、当たり判定がなく奈落におちる」・00228「カウンターそのものに当たり判定がない」「机にもない」) =================
        // 前は描く形のまとめ(材質ごとの1つの形)に MeshCollider を付け、付けるかをまとめの最初の物の種類(不透明の std・外の物でない)で決めていた。
        //   軽量化でまとめが広がる(⑥ など)と、外の物が最初に来たまとめごと当たり判定が消え(机・カウンター)、半透明のガラスの扉・自作シェーダーの物は最初から無かった。
        // 根本の直し: 当たり判定を描く形と切り離し、見本の物1つずつ「人が触れるか」で決めて、当たり判定だけの形(描かない、升目ごと)にまとめる。
        //   人が触れる物 = 動かない面の形(線・点・板でない)で、足し合わせの光でなく(半透明のガラス・自作シェーダーも入る)、光を受けない半透明(光の幕など)でなく、
        //   どこかの階の床から -2〜+2.2 m の高さにかかり、建物の外周(半径 34×1.3 m)+3 m の内にかかり、差し渡しが .2 m 以上 300 m 以下(コップ・地球は外す)
        static readonly float[] WALKF = { 0, 12, 19.5f, 27, 34.5f, 42, 49.5f };   // 見本 script.js の FL(階の床の高さ。高さは 1.3 倍しない)
        public const float WALKR = 34 * 1.3f + 3;   // 見本 WR=34 × HK(横だけ 1.3 倍)+ 3 m
        public static string CollisionReport = "";
        static bool TouchKind(Mat m) => m != null && m.blend != 2 && (m.kind == "std" || m.kind == "stdT" || m.kind == "ext" || m.kind == "gen" || (m.kind == "basic" && m.blend == 0));
        static bool InWalk(Draw d, out Bounds b)
        {
            b = new Bounds();
            if (d.k != 0 || Mov(d) || d.g < 0 || d.g >= S.geos.Length) return false;
            var g = S.geos[d.g]; var M = ToM(d.M); bool first = true;
            for (int i = 0; i < g.vn; i++) { var w = Fz(M.MultiplyPoint3x4(new Vector3(F(g.pos, i * 3), F(g.pos, i * 3 + 1), F(g.pos, i * 3 + 2)))); if (first) { b = new Bounds(w, Vector3.zero); first = false; } else b.Encapsulate(w); }
            if (first) return false;
            float dg = b.size.magnitude; if (dg < .2f || dg > 300f) return false;
            if (!HOTEL) return true;   // 2026-12-27 指示 20261227161100260: 歩く範囲(WALKR)と階の高さ(WALKF)は宇宙ホテルの建物の数。新しいワールドは全部の止まった形に当たり判定を付ける(試しの部屋 r134 で当たり判定 0・出る場所の下に床なし)
            float hx = Mathf.Max(0, Mathf.Abs(b.center.x) - b.extents.x), hz = Mathf.Max(0, Mathf.Abs(b.center.z) - b.extents.z);
            if (hx * hx + hz * hz > WALKR * WALKR) return false;
            foreach (var f in WALKF) if (b.min.y < f + 2.2f && b.max.y > f - 2f) return true;
            return false;
        }
        // 2026-12-23 総点検 r3(docs/debug/inspect/2026-12-23-388fbf0-r3/inspect.md#L14・L17): 外周の窓ガラス(光を受けない半透明、半径 42 m・高さ 3.8 m)に当たり判定が無く、
        //   1F の入口の横・3F の外周から外へ出られた(⑦ 157 か所)。光を受けない半透明は、外周(軸から 38 m より外)にかかる高さ 1 m 以上の板だけ入れる(中の光の幕・表示は通れるまま)
        static bool OuterGlass(Mat m, Bounds b)
        {
            if (m == null || m.kind != "basic" || m.blend != 1 || b.size.y < 1f) return false;
            float fx = Mathf.Abs(b.center.x) + b.extents.x, fz = Mathf.Abs(b.center.z) + b.extents.z;
            return fx * fx + fz * fz >= 38f * 38f;
        }
        static bool Touchable(Draw d, out Bounds b) { b = new Bounds(); var m = MatOf(d); return d.k == 0 && m != null && InWalk(d, out b) && (TouchKind(m) || OuterGlass(m, b)); }
        static void BuildCollision(Transform root)
        {
            var cells = new Dictionary<string, KeyValuePair<List<Vector3>, List<int>>>(); int nObj = 0, nOld = 0; long tri = 0;
            var top = new GameObject("Collision").transform; top.SetParent(root, false);
            foreach (var d in S.draws)
            {
                var m0 = MatOf(d); if (m0 != null && d.k == 0 && m0.kind == "std" && d.ext == 0 && InWalk(d, out _)) nOld++;   // 前の決まり(まとめが広がる前、不透明の止まった物)で、人の歩く高さ・建物の内にかかる物の数
                if (!Touchable(d, out var b)) continue;
                nObj++;
                string key = $"{Mathf.FloorToInt(b.center.x / 16)}_{Mathf.FloorToInt(b.center.y / 8)}_{Mathf.FloorToInt(b.center.z / 16)}";
                if (!cells.TryGetValue(key, out var c)) { c = new KeyValuePair<List<Vector3>, List<int>>(new List<Vector3>(), new List<int>()); cells[key] = c; }
                var g = S.geos[d.g]; var M = ToM(d.M); bool keep = M.determinant < 0; int b0 = c.Key.Count;
                for (int i = 0; i < g.vn; i++) c.Key.Add(Fz(M.MultiplyPoint3x4(new Vector3(F(g.pos, i * 3), F(g.pos, i * 3 + 1), F(g.pos, i * 3 + 2)))));
                int start = d.s, count = g.idx >= 0 ? (d.c < 0 ? g.inum - start : Math.Min(d.c, g.inum - start)) : (d.c < 0 ? g.vn - start : Math.Min(d.c, g.vn - start));
                // 2026-12-23 総点検 r7(docs/debug/inspect/2026-12-23-34f28cb-r7/inspect_all.tsv#L598): 外周の壁(形#4021)・縦ガラス(形#4022)は両面の材質で、
                //   当たり判定の形は片面だけ(表の向き)にしていた。Unity の当たり判定の問い合わせは裏の面を通り抜ける(Physics.queriesHitBackfaces の既定は false)ので、
                //   建物の中から外へ出られた(⑦ 157)。見本の面の向き(0=表・1=裏・2=両面)どおりに、裏・両面の物は裏返した面も入れる(AddMesh の写しと同じ)
                var mm = MatOf(d); int sd = mm == null ? 0 : mm.side;
                if (!HOTEL) sd = 2;   // 2026-12-27 指示 20261227161100260: 新しいワールドは当たり判定を両面に(試しの部屋 r142: 内側から見る部屋の箱の床に、出る場所の真上から下へ当てても何も当たらなかった)
                for (int pass = 0; pass < 2; pass++)
                {
                    bool back = pass == 1; if ((sd == 0 && back) || (sd == 1 && !back)) continue;
                    bool kk = keep ^ back;
                    for (int t = 0; t + 2 < count; t += 3)
                    {   // z を反転すると面の向きが逆になるので、並びを入れ替えて元の向きに戻す(AddMesh と同じ)
                        int a = Ix(g, start + t), e1 = Ix(g, start + t + 1), e2 = Ix(g, start + t + 2);
                        if (kk) { c.Value.Add(b0 + a); c.Value.Add(b0 + e1); c.Value.Add(b0 + e2); } else { c.Value.Add(b0 + a); c.Value.Add(b0 + e2); c.Value.Add(b0 + e1); }
                        tri++;
                    }
                }
            }
            int nm = 0;
            foreach (var kv in cells)
            {
                if (kv.Value.Value.Count == 0) continue;
                var mesh = new Mesh { name = "col_" + kv.Key, indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
                mesh.SetVertices(kv.Value.Key); mesh.SetTriangles(kv.Value.Value, 0); mesh.RecalculateBounds();
                AssetDatabase.CreateAsset(mesh, $"{BUILT}/col_{kv.Key}.asset");
                var go = new GameObject("Col_" + kv.Key); go.transform.SetParent(top, false);
                go.AddComponent<MeshCollider>().sharedMesh = mesh; nm++;
            }
            Physics.SyncTransforms();
            // 見張り: 人が触れる物はどれも、その箱の中に当たり判定がある(無ければ組み立てを止める)。前の決まりの数より少なければ止める
            int miss = 0; var ms = new List<string>();
            foreach (var d in S.draws) { if (!Touchable(d, out var b)) continue; if (!Physics.CheckBox(b.center, b.extents + Vector3.one * .02f, Quaternion.identity, ~0, QueryTriggerInteraction.Ignore)) { miss++; if (ms.Count < 5) ms.Add($"({b.center.x:F1},{b.center.y:F1},{b.center.z:F1})"); } }
            CollisionReport = $"当たり判定(人が触れる物ごと): 物 {nObj} 個(前の決まり=不透明の止まった物のうち同じ範囲 {nOld} 個)・三角形 {tri:N0}・当たり判定の形 {nm} 個・箱に当たり判定の無い物 {miss}";
            Debug.Log("[宇宙ホテル] " + CollisionReport);
            if (miss > 0) throw new Exception($"[宇宙ホテル] 当たり判定の無い人が触れる物が {miss} 個(例 {string.Join(" ", ms)})");
            if (nObj < nOld) throw new Exception($"[宇宙ホテル] 当たり判定の物が前の決まり(不透明の止まった物)より少ない: {nObj} < {nOld}");
        }

        // ② 同じ形のモデル(凹凸の絵付き・不透明・動かない)を、形を1つだけ持って置き場所ごとに描く
        static bool InstOk(Draw d)
        {
            if (NOINST || d.k != 0 || Mov(d)) return false;
            var m = S.mats[d.m]; return IsStdN(m) && m.blend == 0;
        }
        static string InstKey(Draw d) => $"{d.g}_{d.m}_{d.s}_{d.c}";
        static readonly Matrix4x4 ZF = Matrix4x4.Scale(new Vector3(1, 1, -1));
        // 見本の行列 M を Unity の置き場所に直す: 焼く形は Fz(M·p) = ZF·M·p。形を ZF·p で持つので、置き場所は ZF·M·ZF。位置・回転・大きさに分けられない(斜めに歪む)時は false で前の形(焼く)
        static bool InstTRS(Draw d, out Vector3 pos, out Quaternion rot, out Vector3 scl)
        {
            var T = ZF * ToM(d.M) * ZF;
            Vector3 c0 = T.GetColumn(0), c1 = T.GetColumn(1), c2 = T.GetColumn(2);
            pos = T.GetColumn(3); scl = new Vector3(c0.magnitude, c1.magnitude, c2.magnitude); rot = Quaternion.identity;
            if (scl.x < 1e-6f || scl.y < 1e-6f || scl.z < 1e-6f) return false;
            if (T.determinant < 0) { scl.x = -scl.x; c0 = -c0; }
            rot = Quaternion.LookRotation(c2 / scl.z, c1 / scl.y);
            var R = Matrix4x4.TRS(pos, rot, scl); float e = 0, mx = Mathf.Max(Mathf.Abs(scl.x), Mathf.Max(scl.y, scl.z));
            for (int r = 0; r < 3; r++) for (int c = 0; c < 4; c++) e = Mathf.Max(e, Mathf.Abs(R[r, c] - T[r, c]));
            return e < 1e-3f * Mathf.Max(1, mx);
        }
        static readonly float[] ID16 = { 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1 };
        static void PlaceInstances(Transform root, List<Draw> inst, string meshPath, ref bool first)
        {
            if (inst.Count == 0) return;
            var meshes = new Dictionary<string, Mesh>(); var holder = new GameObject("Instanced_Models"); holder.transform.SetParent(root, false);
            foreach (var d in inst)
            {
                var m = S.mats[d.m]; string ik = InstKey(d);
                if (!meshes.TryGetValue(ik, out var mesh))
                {   // 形は1つだけ: 見本の形をそのまま(行列なし)で z を反転して作る
                    var G = new Grp { name = "inst_" + ik };
                    var di = new Draw { k = d.k, g = d.g, m = d.m, M = ID16, s = d.s, c = d.c, ic = d.ic, ext = d.ext, an = -1 };
                    AddMesh(G, di, m, true);
                    mesh = new Mesh { name = G.name, indexFormat = G.v.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
                    mesh.SetVertices(G.v); mesh.SetNormals(G.n); mesh.SetUVs(0, G.uv); mesh.SetColors(G.col);
                    mesh.SetIndices(G.idx.ToArray(), MeshTopology.Triangles, 0); mesh.RecalculateBounds(); mesh.RecalculateTangents();
                    if (first) { AssetDatabase.CreateAsset(mesh, meshPath); first = false; } else AssetDatabase.AddObjectToAsset(mesh, meshPath);
                    meshes[ik] = mesh;
                }
                InstTRS(d, out var pos, out var rot, out var scl);
                var go = new GameObject("inst_" + ik); go.transform.SetParent(holder.transform, false);
                go.transform.localPosition = pos; go.transform.localRotation = rot; go.transform.localScale = scl;
                go.AddComponent<MeshFilter>().sharedMesh = mesh;
                var mr = go.AddComponent<MeshRenderer>(); mr.sharedMaterial = MakeMat(d.m, d);
                mr.shadowCastingMode = ShadowCastingMode.Off; mr.receiveShadows = false; mr.lightProbeUsage = LightProbeUsage.Off; mr.reflectionProbeUsage = ReflectionProbeUsage.Off;
                GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.ReflectionProbeStatic);   // 焼いた形と同じ(BatchingStatic は付けない: 付けると Unity が形を焼き直して大きさが戻る)
                // 当たり判定は BuildCollision(2026-12-23 指示 00228)
                if (DM('I') || DM('D')) AddFarLod(go, mr, mesh, QHI, DM('I'), meshPath, ref first);   // I(本人「まぁ軽いならええよ？」指示 20261222120100199): 置き場所ごとの家具(椅子など)を遠くで粗い形に。D の試しは消す
            }
            Debug.Log($"[宇宙ホテル] 同じ形のモデルを置き場所ごとに描いた: 置き場所 {inst.Count}・形 {meshes.Count}");
        }

        // ---------- D・R(試し、指示 20261222120100199 のコーディネーター「遠くの小物を消す形と粗い形に切り替える形の両方で比べ画と数」) ----------
        //   D: 遠くで消す(LODGroup の LOD を1つだけ、画面の高さの QH 割より小さくなったら描かない)。R: 遠くで粗い形(格子 RCS m で頂点をまとめた形)に切り替え、もっと遠くで消す。
        //   資料: Unity LODGroup https://docs.unity3d.com/Manual/class-LODGroup.html 。見た目が変わるので main には入れず、本人に比べ画を見せて決める
        const float SMALL = 1.2f;
        static float QH => float.TryParse(Environment.GetEnvironmentVariable("SPACEHOTEL_QH") ?? "", out var c) && c > 0 ? c : .2f;
        static float QHI => float.TryParse(Environment.GetEnvironmentVariable("SPACEHOTEL_QHI") ?? "", out var c) && c > 0 ? c : .03f;
        const float RCS = .08f;
        static readonly Dictionary<string, Vector2> GeoBox = new Dictionary<string, Vector2>();
        static float DrawDiag(Draw d)
        {   // 形の頂点を置き場所の行列で写した箱の差し渡し(m、見本の大きさ。横は 1.3 倍前)
            var g = S.geos[d.g]; var M = ToM(d.M); Vector3 lo = Vector3.one * 1e9f, hi = -lo;
            for (int i = 0; i < g.vn; i++) { var p = M.MultiplyPoint3x4(new Vector3(F(g.pos, i * 3), F(g.pos, i * 3 + 1), F(g.pos, i * 3 + 2))); lo = Vector3.Min(lo, p); hi = Vector3.Max(hi, p); }
            return g.vn > 0 ? (hi - lo).magnitude : 0;
        }
        static readonly Dictionary<Mesh, Mesh> FarMesh = new Dictionary<Mesh, Mesh>();
        static void AddFarLod(GameObject go, Renderer mr, Mesh mesh, float h, bool coarse, string meshPath, ref bool first)
        {
            var lg = go.AddComponent<LODGroup>();
            if (coarse)
            {
                // r75: 置き場所ごとに粗い形を作り直し、同じ形のまとめ描き(インスタンシング)が効かず描く回数が 214→352 に増えた。粗い形は元の形ごとに1つ
                if (!FarMesh.TryGetValue(mesh, out var lo))
                {
                    lo = Decimate(mesh, RCS); lo.name = mesh.name + "_far"; FarMesh[mesh] = lo;
                    if (first) { AssetDatabase.CreateAsset(lo, meshPath); first = false; } else AssetDatabase.AddObjectToAsset(lo, meshPath);
                }
                var g2 = new GameObject(go.name + "_far"); g2.transform.SetParent(go.transform, false);
                g2.AddComponent<MeshFilter>().sharedMesh = lo; var r2 = g2.AddComponent<MeshRenderer>(); r2.sharedMaterial = mr.sharedMaterial;
                r2.shadowCastingMode = ShadowCastingMode.Off; r2.receiveShadows = false; r2.lightProbeUsage = LightProbeUsage.Off; r2.reflectionProbeUsage = ReflectionProbeUsage.Off;
                lg.SetLODs(new[] { new LOD(h * 1.5f, new Renderer[] { mr }), new LOD(h * .15f, new Renderer[] { r2 }) });
            }
            else lg.SetLODs(new[] { new LOD(h, new Renderer[] { mr }) });
            lg.RecalculateBounds();
        }
        static Mesh Decimate(Mesh src, float cs)
        {   // 格子 cs m ごとに頂点を1つにまとめ、つぶれた三角形を外す(色・絵の座標・頂点の値はまとめ先の頂点の物を使う)
            var v = src.vertices; var tri = src.triangles; var map = new int[v.Length]; var cell = new Dictionary<Vector3Int, int>(); var keep = new List<int>();
            for (int i = 0; i < v.Length; i++)
            {
                var k = new Vector3Int(Mathf.FloorToInt(v[i].x / cs), Mathf.FloorToInt(v[i].y / cs), Mathf.FloorToInt(v[i].z / cs));
                if (!cell.TryGetValue(k, out int j)) { j = keep.Count; cell[k] = j; keep.Add(i); }
                map[i] = j;
            }
            var nt = new List<int>();
            for (int t = 0; t + 2 < tri.Length; t += 3) { int a = map[tri[t]], b = map[tri[t + 1]], c = map[tri[t + 2]]; if (a != b && b != c && a != c) { nt.Add(a); nt.Add(b); nt.Add(c); } }
            var o = new Mesh { indexFormat = keep.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
            var nv = new List<Vector3>(); foreach (int i in keep) nv.Add(v[i]); o.SetVertices(nv);
            var nn = src.normals; if (nn != null && nn.Length == v.Length) { var l = new List<Vector3>(); foreach (int i in keep) l.Add(nn[i]); o.SetNormals(l); }
            var cc = src.colors; if (cc != null && cc.Length == v.Length) { var l = new List<Color>(); foreach (int i in keep) l.Add(cc[i]); o.SetColors(l); }
            for (int ch = 0; ch < 8; ch++) { var u = new List<Vector4>(); src.GetUVs(ch, u); if (u.Count != v.Length) continue; var l = new List<Vector4>(); foreach (int i in keep) l.Add(u[i]); o.SetUVs(ch, l); }
            o.SetIndices(nt.ToArray(), MeshTopology.Triangles, 0); o.RecalculateBounds(); return o;
        }

        static Color MirrorTint()
        {
            // 2026-12-21 指示 20261221185200182・20261221192400185 本人「もっと黒に映り込む星々のほうが」「黒い床いれて、clusterに反映して」= 案5: 床の色を見本の 4 分の 1。
            //   値の出どころ: 見本の床の tint(scene.json の k=4)× .25。予約表 r45 の 1F 3 か所の床の色の差(下の段 4×3 マス): 今の値 5.80・HDR High 4.62・×.5 4.03・×.25 3.89(見本に一番近い)。
            //   Mirror.shader は映り込みに tint を重ねる(ov)ので、暗い所は黒く、星など明るい映り込みは残る
            const float K = .25f;
            foreach (var d in S.draws) if (d.k == 4 && d.tint != null && d.tint.Length >= 3) { var c = Lin(d.tint, 1); return new Color(c.r * K, c.g * K, c.b * K, 1); }
            return new Color(.165f * K, .173f * K, .235f * K, 1);
        }

        // 見本の形を1つ足す。std は Unity の Standard と同じ光り方なので、両面・裏面は面を写して表にする
        static void AddMesh(Grp G, Draw d, Mat m, bool stdSides)
        {
            var g = S.geos[d.g];
            var M = ToM(d.M); var N = M.inverse.transpose; bool neg = M.determinant < 0;
            int side = m == null ? 0 : m.side;
            bool vcol = m != null && m.vcol == 1 && g.col >= 0;
            Color ic = d.ic != null && d.ic.Length >= 3 ? new Color(d.ic[0], d.ic[1], d.ic[2], 1) : Color.white;
            var passes = new List<bool>();   // true = 裏返した写し
            if (!stdSides || side == 0 || CullOffN(m)) passes.Add(false); else if (side == 1) passes.Add(true); else { passes.Add(false); passes.Add(true); }   // 両面の StdN は写しを足さない(①)

            int start = d.s, count;
            if (g.idx >= 0) count = d.c < 0 ? g.inum - start : Math.Min(d.c, g.inum - start);
            else count = d.c < 0 ? g.vn - start : Math.Min(d.c, g.vn - start);

            foreach (bool back in passes)
            {
                int b0 = G.v.Count;
                for (int i = 0; i < g.vn; i++)
                {
                    var lp = new Vector3(F(g.pos, i * 3), F(g.pos, i * 3 + 1), F(g.pos, i * 3 + 2));
                    G.v.Add(Fz(M.MultiplyPoint3x4(lp)));
                    var ln = g.nor >= 0 ? new Vector3(F(g.nor, i * 3), F(g.nor, i * 3 + 1), F(g.nor, i * 3 + 2)) : Vector3.up;
                    var wn = Fz(N.MultiplyVector(ln).normalized); G.n.Add(back ? -wn : wn);
                    G.uv.Add(g.uv >= 0 ? new Vector2(F(g.uv, i * 2), F(g.uv, i * 2 + 1)) : Vector2.zero);
                    Color c = Color.white;
                    if (vcol) c = new Color(F(g.col, i * g.colS), F(g.col, i * g.colS + 1), F(g.col, i * g.colS + 2), g.colS > 3 ? F(g.col, i * g.colS + 3) : 1);
                    if (G.colIn && m != null) c *= new Color(m.col[0], m.col[1], m.col[2], m.col.Length > 3 ? m.col[3] : 1);   // 色をまとめた形: 材質の色を頂点へ(MERGECOL)
                    G.col.Add(c * ic);
                    if (G.gen) { G.lp.Add(new Vector4(lp.x, lp.y, lp.z, 1)); G.ln.Add(new Vector4(ln.x, ln.y, ln.z, 0)); G.ex.Add(new Vector4(g.ex >= 0 ? F(g.ex, i) : 0, UpvVal(m), 0, 0)); AddMR(G, d); }   // V: ex.y
                    if (G.arr && m != null) G.sl.Add(new Vector2(ArrTex[ArrCls[m.map]].IndexOf(m.map), 0));   // X 何枚目か
                    if (G.pv && m != null) { G.pv3.Add(new Vector4(m.metal, m.smooth, m.envI, 1)); G.pv2.Add(m.emi != null && m.emi.Length >= 3 ? new Vector4(m.emi[0], m.emi[1], m.emi[2], 0) : Vector4.zero); }   // ⑥ 材質の値(SetFloat と同じ生の値。発光は Lin→材質で線形に戻る値 = 見本の値)
                }
                if (G.topo == MeshTopology.Lines)
                {
                    for (int t = 0; t + 1 < count; t += 2) { G.idx.Add(b0 + Ix(g, start + t)); G.idx.Add(b0 + Ix(g, start + t + 1)); }
                    continue;
                }
                // z を反転すると面の向きが逆になるので、並びを入れ替えて元の向きに戻す(行列が裏返しの時と、裏返した写しの時はさらに逆)
                bool keep = neg ^ back;
                for (int t = 0; t + 2 < count; t += 3)
                {
                    int a = b0 + Ix(g, start + t), b = b0 + Ix(g, start + t + 1), c = b0 + Ix(g, start + t + 2);
                    G.idx.Add(a); if (keep) { G.idx.Add(b); G.idx.Add(c); } else { G.idx.Add(c); G.idx.Add(b); }
                }
            }
        }
        static int Ix(Geo g, int k) => g.idx >= 0 ? I(g.idx, k) : k;
        // ④ まとめた自作シェーダーの形: 見本の modelMatrix の行 0〜2 を頂点に(MakeMat の _MR と同じ並び)
        static void AddMR(Grp G, Draw d)
        {
            if (!G.genMerge) return; var e = d.M;
            G.mr0.Add(new Vector4(e[0], e[4], e[8], e[12])); G.mr1.Add(new Vector4(e[1], e[5], e[9], e[13])); G.mr2.Add(new Vector4(e[2], e[6], e[10], e[14]));
        }

        // 見本の点の粒: 1粒を四角にする(広げるのはシェーダー)
        static void AddPoints(Grp G, Draw d, Mat m)
        {
            var g = S.geos[d.g]; var M = ToM(d.M);
            bool vcol = m.vcol == 1 && g.col >= 0;
            var corners = new[] { new Vector2(-1, -1), new Vector2(1, -1), new Vector2(1, 1), new Vector2(-1, 1) };
            for (int i = 0; i < g.vn; i++)
            {
                var lp = new Vector3(F(g.pos, i * 3), F(g.pos, i * 3 + 1), F(g.pos, i * 3 + 2));
                var w = Fz(M.MultiplyPoint3x4(lp));
                Color c = vcol ? new Color(F(g.col, i * g.colS), F(g.col, i * g.colS + 1), F(g.col, i * g.colS + 2), 1) : Color.white;
                if (G.colIn) c *= new Color(m.col[0], m.col[1], m.col[2], m.col.Length > 3 ? m.col[3] : 1);   // Q: 材質の色を頂点へ
                float seed = g.ex >= 0 ? F(g.ex, i) : 0;
                int b0 = G.v.Count;
                foreach (var k in corners)
                {
                    G.v.Add(w); G.n.Add(Vector3.up); G.uv.Add(G.colIn ? new Vector2(m.size, 0) : Vector2.zero); G.col.Add(c); G.uv1.Add(k);   // Q: 大きさを頂点へ
                    if (G.gen) { G.lp.Add(new Vector4(lp.x, lp.y, lp.z, 1)); G.ln.Add(Vector4.zero); G.ex.Add(new Vector4(seed, UpvVal(m), k.x, k.y)); AddMR(G, d); }   // V: ex.y
                }
                G.idx.Add(b0); G.idx.Add(b0 + 1); G.idx.Add(b0 + 2); G.idx.Add(b0); G.idx.Add(b0 + 2); G.idx.Add(b0 + 3);
            }
        }

        // 見本の Sprite: 真ん中の位置と、目の前の空間でのずれ(見本の center・scale の式)を持たせる
        static void AddSprite(Grp G, Draw d)
        {
            var e = d.M;
            var c = Fz(new Vector3(e[12], e[13], e[14]));
            float sx = new Vector3(e[0], e[1], e[2]).magnitude, sy = new Vector3(e[4], e[5], e[6]).magnitude;
            float cx = d.ctr != null && d.ctr.Length > 1 ? d.ctr[0] : .5f, cy = d.ctr != null && d.ctr.Length > 1 ? d.ctr[1] : .5f;
            var P = new[] { new Vector2(-.5f, -.5f), new Vector2(.5f, -.5f), new Vector2(.5f, .5f), new Vector2(-.5f, .5f) };
            int b0 = G.v.Count;
            foreach (var p in P)
            {
                var sm = S.mats[d.m]; G.v.Add(c); G.n.Add(Vector3.up); G.col.Add(G.colIn ? new Color(sm.col[0], sm.col[1], sm.col[2], sm.col.Length > 3 ? sm.col[3] : 1) : Color.white);   // ③
                G.uv.Add(new Vector2(p.x + .5f, p.y + .5f));
                G.uv1.Add(new Vector2((p.x - (cx - .5f)) * sx, (p.y - (cy - .5f)) * sy));
            }
            G.idx.Add(b0); G.idx.Add(b0 + 1); G.idx.Add(b0 + 2); G.idx.Add(b0); G.idx.Add(b0 + 2); G.idx.Add(b0 + 3);
        }

        // ================= 映り込みとまわりの光(見本の scene.environment と同じ、光る板5枚の小さな部屋) =================
        static void BuildEnvironment()
        {
            const int L = 31;   // 一時的に使う層(作り終えたら消す)
            var tmp = new GameObject("_EnvScene"); tmp.layer = L;
            var sph = GameObject.CreatePrimitive(PrimitiveType.Sphere); sph.layer = L; sph.transform.SetParent(tmp.transform, false);
            sph.transform.localScale = Vector3.one * 40; sph.GetComponent<Renderer>().sharedMaterial = EnvMat(LinHex(0x06), LinHex(0x0a), LinHex(0x26), 1);
            EnvPanel(tmp.transform, L, .4f, .7f, 2.2f, 0, 12, 0, 22, 4); EnvPanel(tmp.transform, L, 2.2f, 1.5f, .6f, 10, 2, 8, 6, 4); EnvPanel(tmp.transform, L, 1.1f, .5f, 2f, -12, 3, -4, 8, 3);
            EnvPanel(tmp.transform, L, 1.4f, 1.4f, 1.7f, 0, 4, -14, 10, 2); EnvPanel(tmp.transform, L, .5f, .9f, 1.6f, 6, -6, 12, 14, 4);
            var camGo = new GameObject("_EnvCam"); var cam = camGo.AddComponent<Camera>();
            cam.cullingMask = 1 << L; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = Color.black; cam.allowHDR = true; cam.nearClipPlane = .1f; cam.farClipPlane = 100;
            var cube = new Cubemap(128, TextureFormat.RGBAHalf, true) { name = "SpaceHotelEnv" };
            cam.RenderToCubemap(cube);
            UnityEngine.Object.DestroyImmediate(camGo); UnityEngine.Object.DestroyImmediate(tmp);
            AssetDatabase.CreateAsset(cube, $"{BUILT}/Env.cubemap");
            var sky = new Material(Shader.Find("Skybox/Cubemap")) { name = "EnvSky" }; sky.SetTexture("_Tex", cube);
            AssetDatabase.CreateAsset(sky, $"{BUILT}/EnvSky.mat");
            RenderSettings.skybox = sky;
            RenderSettings.ambientMode = AmbientMode.Skybox; RenderSettings.ambientIntensity = 1;
            RenderSettings.defaultReflectionMode = DefaultReflectionMode.Custom; RenderSettings.customReflectionTexture = cube; RenderSettings.reflectionIntensity = 1;
            DynamicGI.UpdateEnvironment();
        }
        static float LinHex(int v) => Mathf.GammaToLinearSpace(v / 255f);
        static Material EnvMat(float r, float g, float b, float cull)
        {
            var m = new Material(Shader.Find("SpaceHotel/Basic")); m.SetColor("_Color", new Color(r, g, b, 1).gamma); m.SetFloat("_Cull", cull); return m;
        }
        // 見本の ep(): 平らな板を真ん中に向けて置く(見本の座標の z を反転)
        static void EnvPanel(Transform parent, int layer, float r, float g, float b, float x, float y, float z, float w, float h)
        {
            var q = GameObject.CreatePrimitive(PrimitiveType.Quad); q.layer = layer; q.transform.SetParent(parent, false);
            var p = new Vector3(x, y, -z); q.transform.localPosition = p; q.transform.localScale = new Vector3(w, h, 1);
            q.transform.rotation = Quaternion.LookRotation(-p.normalized, Mathf.Abs(p.normalized.y) > .99f ? Vector3.forward : Vector3.up);
            q.GetComponent<Renderer>().sharedMaterial = EnvMat(r, g, b, 0);
        }

        // ================= 光(見本の点光源・スポット) =================
        // 見本(物理の単位、距離の decay 乗で弱まる)と Unity(1/(1+25(d/範囲)^2))の弱まり方は違うので、
        // 範囲の 3 割の距離で同じ明るさになるように強さを決める: 見本 I/(π d^decay) = Unity 強さ × 1/(1+25×0.09)
        // 2026-12-15 指示 20261215120000086(ユーザー「そうして欲しい」「描けるならよし」「スカイボックスにすべきものをオブジェクトにしてしまったのはミス」):
        //   見本の空(半径 3000 の球、星・天の川・太陽の光り)を、形ではなくスカイボックスにする。cluster のカメラの描く範囲(WorldRuntimeSetting の far)に頼らない。
        //   見つけ方: 自作シェーダー G{n} の形で、大きさが FAR_SKY を超え、gen_shaders.py が G{n}Sky(向きだけで色が決まる空)を作っている物。
        //   cluster の空は Lighting の Environment → Skybox Material(https://creator.cluster.mu/2021/08/02/skybox/)。遠景をスカイボックスにして軽くするのは
        //   cluster の手引き https://creator.cluster.mu/2022/08/29/rp_skyox/ と同じ考え。
        //   まわりの光(Environment Lighting の Source が Skybox だと空から取る。上の手引き)は今までどおり映り込みの部屋(EnvSky)の値にしたいので、
        //   EnvSky から出た値(ambientProbe)を上・横・下の 3 色(Trilight)にして持たせる。映り込み(customReflectionTexture)は変えない。流れ星は形のまま。
        const float FAR_SKY = 1000;   // cluster の WorldRuntimeSetting の far の既定(CLAUDE.md の cluster_camera_guard の行)
        static void SkyToSkybox(Transform root)
        {
            Renderer skyR = null; Shader skyS = null; int n = 0;
            foreach (var r in root.GetComponentsInChildren<Renderer>(true))
            {
                var m = r.sharedMaterial; if (m == null || m.shader == null || !m.shader.name.StartsWith("SpaceHotel/G")) continue;
                if (r.bounds.extents.magnitude < FAR_SKY) continue;
                var ss = Shader.Find(m.shader.name + "Sky"); if (ss == null) continue;
                skyR = r; skyS = ss; n++;
            }
            if (n != 1) { Debug.LogError($"[宇宙ホテル] 空の形が {n} 個(1 個のはず)。スカイボックスにしない"); return; }
            var sh = RenderSettings.ambientProbe; var dirs = new[] { new Vector3(0, 1, 0), new Vector3(0, -1, 0), new Vector3(0, 0, 1), new Vector3(0, 0, -1), new Vector3(-1, 0, 0), new Vector3(1, 0, 0) }; var col = new Color[6];
            sh.Evaluate(dirs, col);
            var eq = new Color((col[2].r + col[3].r + col[4].r + col[5].r) / 4, (col[2].g + col[3].g + col[4].g + col[5].g) / 4, (col[2].b + col[3].b + col[4].b + col[5].b) / 4);   // 横 4 向きの平均
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = col[0].gamma; RenderSettings.ambientEquatorColor = eq.gamma; RenderSettings.ambientGroundColor = col[1].gamma;
            var mat = new Material(skyS) { name = "SkyBox" }; mat.CopyPropertiesFromMaterial(skyR.sharedMaterial);
            var sc = skyR.bounds.center; mat.SetVector("_SkyC", new Vector4(sc.x, sc.y, -sc.z, skyR.bounds.extents.y));   // 見本の球の中心(z 反転)と半径。G{n}Sky がカメラの位置からの当たる所で向きを出す(回4 の視差のずれ)
            AssetDatabase.CreateAsset(mat, $"{BUILT}/SkyBox.mat");
            RenderSettings.skybox = mat;
            Debug.Log($"[宇宙ホテル] 空をスカイボックスに: {skyR.name}({skyS.name}、大きさ {skyR.bounds.extents.magnitude:0} m)を消した。まわりの光は上 {col[0]}・横 {eq}・下 {col[1]}");
            UnityEngine.Object.DestroyImmediate(skyR.gameObject);
        }

        // 2026-12-15 指示 20261215141000091(ユーザー「2からためそう」、docs/knowhow.md 3-4): 動かない点光源を Std・StdT・StdA のシェーダーの中で
        //   1回にまとめて描く。Unity の点光源は Important(必ず画素ごと)で、光1つにつき当たる物を全部描き直していた。
        //   BuildLights が作った点光源の位置・範囲・線形の色×強さ(lightsUseLinearIntensity=true なので color.linear×intensity)を材質へ写し、点光源は消す。
        //   スポットは Unity の光のまま。枠は 32(シェーダーの _SLP0〜31)。弱まり方は SpaceHotelStd.cginc の SHPt。
        static void FoldLights(Transform root)
        {
            var pts = new List<Light>(); foreach (var l in root.GetComponentsInChildren<Light>(true)) if (l.type == LightType.Point) pts.Add(l);
            if (pts.Count > 32) { Debug.LogError($"[宇宙ホテル] 点光源 {pts.Count} 個は枠 32 を超える。まとめずに Unity の光のまま"); return; }
            var names = new HashSet<string> { "SpaceHotel/Std", "SpaceHotel/StdN", "SpaceHotel/StdT", "SpaceHotel/StdA" };
            var mats = new HashSet<Material>();
            foreach (var r in root.GetComponentsInChildren<Renderer>(true))
                foreach (var m in r.sharedMaterials) if (m != null && m.shader != null && names.Contains(m.shader.name)) mats.Add(m);
            foreach (var m in mats)
            {
                for (int i = 0; i < 32; i++)
                {
                    if (i < pts.Count)
                    {
                        var L = pts[i]; var p = L.transform.position; var c = L.color.linear * L.intensity;
                        m.SetVector("_SLP" + i, new Vector4(p.x, p.y, p.z, L.range)); m.SetVector("_SLC" + i, new Vector4(c.r, c.g, c.b, 0));
                    }
                    else { m.SetVector("_SLP" + i, Vector4.zero); m.SetVector("_SLC" + i, Vector4.zero); }
                }
                EditorUtility.SetDirty(m);
            }
            foreach (var L in pts) UnityEngine.Object.DestroyImmediate(L.gameObject);
            Debug.Log($"[宇宙ホテル] 点光源 {pts.Count} 個をシェーダーにまとめた(材質 {mats.Count} 個)。Unity の光はスポットなど {root.GetComponentsInChildren<Light>(true).Length} 個");
        }

        static void BuildLights(Transform root)
        {
            var lr = new GameObject("Lights").transform; lr.SetParent(root, false);
            int n = 0;
            foreach (var l in S.lights)
            {
                // v19(見本 index.html の 1850〜1853 行で確定): 見本は建物の中の MeshStandard から太陽の光を外している
                //   (lights_fragment_begin の向きのある光を #if 0 にする。見本のコメント「つやのある床にまぶしい照り返しが出たため」)。
                //   太陽が当たるのは外の壁(extLit)だけで、Unity では ExtLit.shader が自分で太陽を足している。だから Unity の太陽は作らない。
                //   v14 の「建物の中も全部照らす」は見本の差し替えを見落とした誤り(床の右に白い筋が出た原因)。SPACEHOTEL_SUN=1 で v14 の形に戻せる
                if (l.type == "DirectionalLight")
                {
                    if (!SUN) continue;
                    var sg = new GameObject("DirectionalLight_sun"); sg.transform.SetParent(lr, false);
                    var dir = Fz(new Vector3(l.t[0] - l.p[0], l.t[1] - l.p[1], l.t[2] - l.p[2])).normalized;   // 光の進む向き(見本の位置 → 的)
                    sg.transform.rotation = Quaternion.LookRotation(dir, Mathf.Abs(dir.y) > .99f ? Vector3.forward : Vector3.up);
                    var SL = sg.AddComponent<Light>();
                    SL.type = LightType.Directional; SL.color = Lin(l.col, 1); SL.intensity = l.i / Mathf.PI;   // Standard は拡散に π を掛けないので ÷π(点光源と同じ)
                    SL.shadows = LightShadows.None; SL.renderMode = LightRenderMode.ForcePixel;
                    continue;
                }
                if (l.type != "PointLight" && l.type != "SpotLight") continue;
                var go = new GameObject($"{l.type}_{n++}"); go.transform.SetParent(lr, false);
                go.transform.position = Fz(new Vector3(l.p[0], l.p[1], l.p[2]));
                var L = go.AddComponent<Light>();
                float range = l.dist > 0 ? l.dist : 60, d0 = range * .3f;
                L.type = l.type == "SpotLight" ? LightType.Spot : LightType.Point;
                L.range = range; L.color = Lin(l.col, 1);
                L.intensity = l.i / (Mathf.PI * Mathf.Pow(d0, l.decay) * (1f / (1f + 25f * .09f)));
                if (FALLOFF && L.type == LightType.Point)
                {   // v12: 弱まり方はシェーダーが見本の式で掛ける(SpaceHotelStd.cginc)。強さは見本の値 ÷π(Standard は拡散に π を掛けないため)。
                    // 範囲に decay を 1/100 で入れて渡す(範囲は 0.5m 刻みに丸める。光ごとの値をシェーダーへ渡す所がほかに無いため)
                    L.intensity = l.i / Mathf.PI;
                    L.range = Mathf.Round(range * 2) / 2 + l.decay / 100f;
                }
                L.shadows = LightShadows.None; L.renderMode = LightRenderMode.ForcePixel;
                if (L.type == LightType.Spot)
                {
                    var t = Fz(new Vector3(l.t[0], l.t[1], l.t[2]));
                    go.transform.rotation = Quaternion.LookRotation((t - go.transform.position).normalized, Vector3.forward);
                    L.spotAngle = 2 * l.angle * Mathf.Rad2Deg; L.innerSpotAngle = L.spotAngle * (1 - l.pen);
                }
            }
        }

        // ================= 床の鏡の映り込み(ロビーの真ん中で焼く) =================
        public static string BuilderStamp()
        {
            var p = "Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs";
            if (!File.Exists(p)) return "none";
            using (var md5 = System.Security.Cryptography.MD5.Create())
                return BitConverter.ToString(md5.ComputeHash(File.ReadAllBytes(p))).Replace("-", "").Substring(0, 8).ToLowerInvariant();
        }
        // 見本(three.js)の座標 → Unity(SpaceHotelDiag.Place と同じ: x・z は 1.3 倍、z は反転)
        static Vector3 RefPos(float x, float y, float z) => new Vector3(x * HK, y, -z * HK);
        static void BuildMirrorProbe(Transform root)
        {
            var go = new GameObject("MirrorProbe"); go.transform.SetParent(root, false);
            // 撮る点: 1F の床の空いた所。真ん中(0,3,0)は見本のバーの柱(半径 1.15・高さ 3.05)と丸い棚(1.54m に半径 1.6 など、index.html 816〜819行)の中で、
            // 箱の中身の上の面が棚で黒くなっていた(v32: 上 [9,16,30])。高さ 1.5m は cluster 公式(creator.cluster.mu/2022/03/22/misaka-1/)、
            // x・z は 04 のカメラが立つ床(SpaceHotelDiag の 04 = 見本の (15.4, -7.2))。見本の座標は RefPos で ×1.3・z 反転して置く(v33 で変換を忘れた)
            // v35: 高さは見本の Reflector(three r160 Reflector.js)と同じく「カメラを床の面で折り返した所」= 2×鏡の高さ .002(index.html 298行)− 目の高さ 1.7(04)。
            // 撮る点・床の点・映る先が一直線になるので、04 から見た床の映り込みは箱の形によらず見本の鏡と同じ向きを引く(受付の机が壁を隠す所も)
            var cap = RefPos(15.4f, 2 * .002f - 1.7f, -7.2f);
            go.transform.localPosition = cap;
            // 2026-12-23 総点検 回10(docs/debug/inspect/2026-12-23-4c92657-r10/inspect_all.tsv#L597、指示 20261223…00226「床の表面が変 1階」「傷？があるよ」):
            //   床の 1.0 mm 上に貼った光る帯(形#4404・4405、加算の両面、t39 の銀河の帯)が、床の下から焼く箱の映り込みに入り、
            //   256 の粗い箱で場所のずれた水色の段々の帯として床に映っていた。見本の鏡(Reflector.js)では床に貼った物の映り込みは
            //   その物と重なって見えない。床に貼った平らな物(厚さ 5 cm 未満・床から 5 cm 以内)は焼く間だけ消して箱に入れない
            var flat = FloorDecals(root);
            if (flat.Count == 0) throw new Exception("床に貼った光る帯(総点検 回10 tsv#L597 の形#4404・4405)が見つからない。ほかの物とまとめられて映り込みの焼きから外せていない");
            foreach (var r in flat) r.enabled = false;
            FloorDecalReport = $"床に貼った物 {flat.Count} 個を映り込みの焼きから外した";
            try {
            var rp = go.AddComponent<ReflectionProbe>();
            // 箱: Unity の資料(AdvancedRefProbe)は「箱の大きさを部屋に合わせる」。箱は向きを持てないので、丸い壁のうち 04 の奥の受付の壁にだけ +x の面を合わせる:
            // 受付の瓶の棚の壁は半径 31.7・向き -25°(index.html 1052・1066行)、×1.3(152・1841行)→ +x の面 = 31.7×1.3×cos25° = 37.35。
            // ほかの面(-x・±z = 外の壁の 44.2、高さ -9〜15)は今までのまま
            float xMax = 31.7f * HK * Mathf.Cos(25f * Mathf.Deg2Rad), xMin = -WR * HK, zH = WR * HK;
            rp.mode = ReflectionProbeMode.Baked; rp.size = new Vector3(xMax - xMin, 24f, 2 * zH); rp.center = new Vector3((xMax + xMin) / 2, 3f, 0) - cap;
            rp.resolution = 256; rp.boxProjection = true; rp.intensity = 1f; rp.hdr = true;   // 2026-12-14 指示 20261214062700054(ユーザー「おすすめで」): 512→256(重さ 12.6MB→3.2MB)
            // 色空間ごとに別の名前で残す(v9 までの MirrorProbe.exr は Gamma で焼いた物なので使わず消す。FAST=1 でも Linear で1回は焼き直す)
            string path = $"{CACHE}/MirrorProbe_{PlayerSettings.colorSpace}_v38.exr"; // 撮る点が変わったら名前も変え、前の点で焼いた物を使い回さない
            if (AssetDatabase.LoadAssetAtPath<Texture>($"{CACHE}/MirrorProbe.exr") != null) AssetDatabase.DeleteAsset($"{CACHE}/MirrorProbe.exr");
            var old = Fast ? AssetDatabase.LoadAssetAtPath<Texture>(path) : null;
            if (old != null) { rp.mode = ReflectionProbeMode.Custom; rp.customBakedTexture = old; }
            else
            {
                try { var tq = DateTime.Now; Lightmapping.BakeReflectionProbe(rp, path); BakeTimes.Append($" 主 {(DateTime.Now - tq).TotalSeconds:0.0}"); rp.mode = ReflectionProbeMode.Custom; rp.customBakedTexture = AssetDatabase.LoadAssetAtPath<Texture>(path); }
                catch (Exception e) { Debug.LogWarning("[宇宙ホテル] 床の映り込みを焼けませんでした: " + e.Message); }
            }
            BuildOwnCubes(root, rp.transform.position + rp.center, rp.size);
            } finally { foreach (var r in flat) r.enabled = true; }
        }
        public static string FloorDecalReport = "";
        // 1F の床(高さ 0)に貼った平らな物。Floor_Mirror(鏡そのもの)は外す
        static List<Renderer> FloorDecals(Transform root)
        {
            var L = new List<Renderer>();
            foreach (var r in root.GetComponentsInChildren<Renderer>())
            {
                if (r.name == "Floor_Mirror" || !r.enabled) continue;
                var b = r.bounds;
                if (b.size.y < .05f && b.min.y > -.05f && b.max.y < .06f) L.Add(r);
            }
            return L;
        }

        // v37: 撮る点が 04 用1つだと、ほかの 1F の場所で受付の壁などが床に大きく映った(v36: 10 は床の形 0.32、12 は 0.38)。
        // Unity の資料(AdvancedRefProbe)のとおり場所ごとに箱を分け、1F で床が見える見本の場所6か所(見本 index.html 1735行の VIEWS: 01・05・09・10・11・12)ごとに、
        // 目の高さを床の面で折り返した所で焼く(Reflector.js と同じ)。床の材質(Mirror.shader)がカメラに近い2つを選んで混ぜる。箱の位置・大きさは上と同じ
        static readonly (float x, float y, float z)[] OwnViews = { (0, 1.7f, -29), (2, 1.7f, 9.8f), (1, 1.7f, 22.3f), (-18.3f, 1.6f, 14.3f), (15.4f, 1.7f, -7.2f), (3, 1.8f, -5.5f) };
        static void BuildOwnCubes(Transform root, Vector3 boxCenter, Vector3 boxSize)
        {
            var mat = AssetDatabase.LoadAssetAtPath<Material>($"{BUILT}/Mirror.mat"); if (mat == null) return;
            var go = new GameObject("MirrorProbe_bake"); go.transform.SetParent(root, false);
            var rp = go.AddComponent<ReflectionProbe>();
            rp.mode = ReflectionProbeMode.Baked; rp.resolution = 256;   /* 指示 20261214062700054: 512→256 */ rp.boxProjection = true; rp.intensity = 1f; rp.hdr = true; rp.size = boxSize;
            int n = 0;
            for (int i = 0; i < OwnViews.Length; i++)
            {
                var v = OwnViews[i]; var cap = RefPos(v.x, 2 * .002f - v.y, v.z);
                go.transform.position = cap; rp.center = boxCenter - cap;
                string path = $"{CACHE}/MirrorOwn_{PlayerSettings.colorSpace}_v38_{i}.exr";
                var tex = Fast ? AssetDatabase.LoadAssetAtPath<Texture>(path) : null;
                if (tex == null)
                {
                    try { var tq = DateTime.Now; Lightmapping.BakeReflectionProbe(rp, path); BakeTimes.Append($" {i} {(DateTime.Now - tq).TotalSeconds:0.0}"); tex = AssetDatabase.LoadAssetAtPath<Texture>(path); }
                    catch (Exception e) { Debug.LogWarning("[宇宙ホテル] 床の映り込み(場所ごと)を焼けませんでした: " + e.Message); }
                }
                if (tex == null) continue;
                mat.SetTexture("_Cube" + i, tex); mat.SetVector("_Cap" + i, new Vector4(cap.x, cap.y, cap.z, 1)); n++;
            }
            UnityEngine.Object.DestroyImmediate(go);
            Vector3 bmin = boxCenter - boxSize / 2, bmax = boxCenter + boxSize / 2;
            mat.SetVector("_BoxMin", new Vector4(bmin.x, bmin.y, bmin.z, 1)); mat.SetVector("_BoxMax", new Vector4(bmax.x, bmax.y, bmax.z, 1));
            mat.SetFloat("_Own", n == OwnViews.Length ? 1 : 0); EditorUtility.SetDirty(mat);
        }

        // ================= 後処理(見本の bloom と色の仕上げ) =================
        static void BuildPostProcess(Transform root)
        {
#if UNITY_POST_PROCESSING_STACK_V2
            var go = new GameObject("PostProcessVolume"); go.transform.SetParent(root, false);
            int ppLayer = LayerMask.NameToLayer("PostProcessing");
            go.layer = ppLayer >= 0 ? ppLayer : 0;
            var vol = go.AddComponent<UnityEngine.Rendering.PostProcessing.PostProcessVolume>();
            vol.isGlobal = true;
            var prof = ScriptableObject.CreateInstance<UnityEngine.Rendering.PostProcessing.PostProcessProfile>();
            // 見本: UnrealBloomPass(強さ .6, 半径 .85, しきい値 .78)。PPv2 のしきい値は sRGB の値で書くので .78 を直す
            var bloom = prof.AddSettings<UnityEngine.Rendering.PostProcessing.Bloom>();
            // v46(2026-12-14): 見本はしきい値を超えた画素を丸ごとにじませるが、PPv2 は超えた分だけ(Colors.hlsl QuadraticThreshold)。
            //   強さは 2^(強さ/10)−1 倍(Bloom.cs:212)。Unity の HDR に見本の後処理を当てた画に一番近い組を tools/postfit/fit.py で探した(しきい値 .82・強さ 6・広がり 10)。
            //   ひざ(softKnee)は 2F〜 の後処理(SpaceHotelFloors.BuildUpperPost)が上書きしないので .1 のまま。16bit の的で 12 は明るさ −7.3→−2.1(docs/debug/ci/2026-12-14-04d3efe-r35)
            //   v58(2026-12-14 [色]): v56 r46 でにじみを切ると Unity の画は色の表の計算と合い、明るすぎはにじみと分かった(写し ppbloom.py は実際の PPv2 より弱く、6 は強すぎ)。
            //   v57 r47(docs/debug/ci/2026-12-14-e21dbab-r47、新見本=時刻 10 秒)で 1F 12 か所を4項目で比べ、強さ 6・3.9・4.7・5.5 のうち 4.7 が一番近い
            //   (色の差の平均 5.62→5.25、明るさの差(絶対値)2.97→2.76、形 .93 のまま)。r05 だけは 3.9 が近い(場面は見本と同じ所)
            //   v65(2026-12-14 [色]、コーディネーター「建物全体で1つ」): 見本と Unity の 29 か所をにじみあり・なしで撮り、にじみの分の合計は Unity が 0.89 倍(1F)・0.85 倍(2F〜7F)。
            //   1F の r55(docs/debug/ci/2026-12-14-e67dd51-r55)で 4.7 = 色 5.16・5.5 ひざ 0 = 5.12・5.5 ひざ .1 = 5.16・5.2 ひざ .1 = 5.08。2F〜7F は強さを変えた時の見当(にじみの分を倍率で伸ばす、1F で実測と 0.03 以内)で
            //   5 = 6.21・5.2 = 6.23(明るさの差の絶対値 3.49→3.44)。2F〜7F(SpaceHotelFloors.UpBloom*)と同じ 5.2・.82・ひざ 0・広がり 10 にする。ひざ 0 = 見本 UnrealBloomPass.js の smoothWidth .01
            bloom.intensity.Override(5.2f); bloom.threshold.Override(Mathf.LinearToGammaSpace(.82f)); bloom.softKnee.Override(0f); bloom.diffusion.Override(10f);
            // 見本: ACES(露出 .66)→ sRGB → 色の仕上げ(彩度 1.3・pow 1.4×1.72・色味・ロビーは .88)。全部を1つの色の表(LUT)にまとめる
            var cg = prof.AddSettings<UnityEngine.Rendering.PostProcessing.ColorGrading>();
            cg.gradingMode.Override(UnityEngine.Rendering.PostProcessing.GradingMode.External);
            var lut = MakeLut(); AssetDatabase.CreateAsset(lut, $"{BUILT}/SampleGradeLut.asset");
            cg.externalLut.Override(lut);
            // 見本: 仕上げの最後に画面のふちを 0.68 倍まで暗くする(楕円、smoothstep(.85,.25,|(uv-.5)·(1,1.2)|))。
            // v13 まで Classic(.35, .6)で、ふちでは見本の約1/10まで暗くしていた(v12 の画を計算して分かった)。見本の式のマスクにする
            var vig = prof.AddSettings<UnityEngine.Rendering.PostProcessing.Vignette>();
            var mask = RefVignetteMask(VIG_SRGB); AssetDatabase.CreateAsset(mask, $"{BUILT}/RefVignette.asset");
            vig.mode.Override(UnityEngine.Rendering.PostProcessing.VignetteMode.Masked); vig.mask.Override(mask);
            vig.opacity.Override(1f); vig.color.Override(Color.black);
            AssetDatabase.CreateAsset(prof, $"{BUILT}/SpaceHotelPost.asset");
            // v16 直し: にじみ・色・周辺減光の設定は profile の中の別の物なので、同じファイルに入れないと保存されない
            // (v16 で保存したシーンを開くと後処理が空になり、毎回シーンを作り直していた。PPv2 の画面で作る時と同じく AddObjectToAsset で入れる)
            foreach (var st in prof.settings) { st.hideFlags = HideFlags.HideInInspector | HideFlags.HideInHierarchy; AssetDatabase.AddObjectToAsset(st, prof); }
            AssetDatabase.SaveAssets();
            vol.sharedProfile = prof;
            BuildCenterPost(root, vol.gameObject.layer);
            if (!float.IsNaN(BarBloom)) BuildBarPost(root, vol.gameObject.layer, BarBloom);
#else
            Debug.LogWarning("[宇宙ホテル] Post Processing v2 が見つからないので、後処理は作りませんでした");
#endif
        }

        // v54(2026-12-14 [色]): 見本 script.js 1687 行 onLobby = カメラの高さ 11 未満 かつ 横の距離 > 4·HK+.8(=6.0 m)の時だけ仕上げ .88、それ以外は 1。
        //   1F でも吹き抜けの真ん中(半径 6.0 m)は 1 なので、そこだけ仕上げ 1 の色の表の後処理を置く(にじみ・周辺減光は全体の物のまま)。
        //   v53 r43 で真ん中の 3 か所(r06・r07・r16)だけ Unity が暗かった(明るさ −6.0・−10.5・−7.2、新見本)。ロビーの 9 か所は −0.? 〜 +5.0。
        //   形: 円柱(Unity の Cylinder、20 角)を凸の MeshCollider にする。PPv2 は Collider.ClosestPoint で中かどうかを見る
        //   (https://github.com/Unity-Technologies/PostProcessing/blob/v2/PostProcessing/Runtime/PostProcessManager.cs 151 行、
        //    ClosestPoint は凸の MeshCollider で使える https://docs.unity3d.com/ScriptReference/Collider.ClosestPoint.html)。
        //   高さ −10〜11(2F〜 の後処理の箱は 11 から)。見本の判定は一瞬で切り替わる(時間で .88 へなじむだけ)ので混ぜ幅 0
        public const string CENTER_NAME = "PostProcess_1F中央";
        static void BuildCenterPost(Transform root, int layer)
        {
#if UNITY_POST_PROCESSING_STACK_V2
            foreach (var c in System.Linq.Enumerable.ToList(System.Linq.Enumerable.Where(root.GetComponentsInChildren<Transform>(true), x => x.name.StartsWith(CENTER_NAME)))) UnityEngine.Object.DestroyImmediate(c.gameObject);
            var go = GameObject.CreatePrimitive(PrimitiveType.Cylinder); go.name = CENTER_NAME; go.transform.SetParent(root, false); go.layer = layer;
            UnityEngine.Object.DestroyImmediate(go.GetComponent<CapsuleCollider>()); UnityEngine.Object.DestroyImmediate(go.GetComponent<MeshRenderer>());
            float r = 4 * HK + .8f, y0 = -10f, y1 = 11f;   // Cylinder は半径 .5・高さ 2
            go.transform.localPosition = new Vector3(0, (y0 + y1) / 2, 0); go.transform.localScale = new Vector3(2 * r, (y1 - y0) / 2, 2 * r);
            var mc = go.AddComponent<MeshCollider>(); mc.sharedMesh = go.GetComponent<MeshFilter>().sharedMesh; mc.convex = true; mc.isTrigger = true;
            UnityEngine.Object.DestroyImmediate(go.GetComponent<MeshFilter>());
            var vol = go.AddComponent<UnityEngine.Rendering.PostProcessing.PostProcessVolume>();
            vol.isGlobal = false; vol.priority = 1; vol.blendDistance = 0; vol.weight = 1;
            var prof = ScriptableObject.CreateInstance<UnityEngine.Rendering.PostProcessing.PostProcessProfile>();
            var cg = prof.AddSettings<UnityEngine.Rendering.PostProcessing.ColorGrading>();
            cg.gradingMode.Override(UnityEngine.Rendering.PostProcessing.GradingMode.External);
            var lut = MakeLut(1f); lut.name = "SampleGradeLut1"; AssetDatabase.CreateAsset(lut, $"{BUILT}/SampleGradeLut1.asset");
            cg.externalLut.Override(lut);
            AssetDatabase.CreateAsset(prof, $"{BUILT}/CenterPost.asset");
            foreach (var st in prof.settings) { st.hideFlags = HideFlags.HideInInspector | HideFlags.HideInHierarchy; AssetDatabase.AddObjectToAsset(st, prof); }
            AssetDatabase.SaveAssets();
            vol.sharedProfile = prof;
#endif
        }

        // v71(2026-12-15 [色]、指示 20261214062700056・ユーザー「おすすめで」= バーの中だけにじみを強くする): 1F のバー(r07・r08)では
        //   にじみの分(にじみあり−なしの線形の明るさ)が見本の 0.51 倍・0.46 倍(v65 r54、強さ 4.7。5.2 なら見当で 0.55・0.52)。光は原因でない(PointLight_15 は 0.81 倍)。
        //   PPv2 のにじみは 2^(強さ/10)−1 倍(Bloom.cs:212)なので、5.2 の 2 倍 = 2·(2^.52−1) = 0.868 → 強さ 10·log2(1.868) = 9.0。
        //   場所: 見本の水槽バーの席の外まで(index.html 860 行 obs(0,0,BR+1.35,y)、BR=4 → 5.35 m → Unity 6.96 m)。高さは 1F(−10〜11、BuildCenterPost と同じ)。
        //   境目は 1 m ぼかす(blendDistance、2F〜 の後処理 SpaceHotelFloors.BuildUpperPost と同じ)。にじみの強さだけを上書きし、色の表は真ん中の後処理のまま
        //   NaN = 置かない(試しの SET barbloom=強さ で置いて 1F の 12 か所を比べてから既定にする)
        public static float BarBloom = float.NaN;
        public const string BAR_NAME = "PostProcess_1Fバー";
        public static GameObject BuildBarPost(Transform root, int layer, float intensity)
        {
#if UNITY_POST_PROCESSING_STACK_V2
            foreach (var c in System.Linq.Enumerable.ToList(System.Linq.Enumerable.Where(root.GetComponentsInChildren<Transform>(true), x => x.name.StartsWith(BAR_NAME)))) UnityEngine.Object.DestroyImmediate(c.gameObject);
            var go = GameObject.CreatePrimitive(PrimitiveType.Cylinder); go.name = BAR_NAME; go.transform.SetParent(root, false); go.layer = layer;
            UnityEngine.Object.DestroyImmediate(go.GetComponent<CapsuleCollider>()); UnityEngine.Object.DestroyImmediate(go.GetComponent<MeshRenderer>());
            float r = (4 + 1.35f) * HK, y0 = -10f, y1 = 11f;   // Cylinder は半径 .5・高さ 2
            go.transform.localPosition = new Vector3(0, (y0 + y1) / 2, 0); go.transform.localScale = new Vector3(2 * r, (y1 - y0) / 2, 2 * r);
            var mc = go.AddComponent<MeshCollider>(); mc.sharedMesh = go.GetComponent<MeshFilter>().sharedMesh; mc.convex = true; mc.isTrigger = true;
            UnityEngine.Object.DestroyImmediate(go.GetComponent<MeshFilter>());
            var vol = go.AddComponent<UnityEngine.Rendering.PostProcessing.PostProcessVolume>();
            vol.isGlobal = false; vol.priority = 2; vol.blendDistance = 1; vol.weight = 1;
            var prof = ScriptableObject.CreateInstance<UnityEngine.Rendering.PostProcessing.PostProcessProfile>();
            var b = prof.AddSettings<UnityEngine.Rendering.PostProcessing.Bloom>(); b.intensity.Override(intensity);
            AssetDatabase.CreateAsset(prof, $"{BUILT}/BarPost.asset");
            foreach (var st in prof.settings) { st.hideFlags = HideFlags.HideInInspector | HideFlags.HideInHierarchy; AssetDatabase.AddObjectToAsset(st, prof); }
            AssetDatabase.SaveAssets();
            vol.sharedProfile = prof;
            return go;
#else
            return null;
#endif
        }

        // PPv2 の Masked はマスクを色の表の前(線形)に掛けるので、v12 の画で「表の前に m を掛けると後で v 倍」になる m を合わせた(m≈v^1.06、差 2/255 ほど)。
        // srgb=true はマスクの値を PPv2 が sRGB→線形に直す読み方。v13 で V(こちら)の平均の色 [18,28,75] が計算の [18,28,74] と合った(W は [16,25,69] で暗すぎ)
        const bool VIG_SRGB = true;
        public const string SCENE_PATH = "Assets/SpaceHotel_1F.unity";
        public static Texture2D RefVignetteMask(bool srgb)
        {
            const int N = 256;
            var t = new Texture2D(N, N, TextureFormat.RGBA32, false, true) { wrapMode = TextureWrapMode.Clamp, name = srgb ? "RefVignetteV" : "RefVignetteW" };
            var px = new Color[N * N];
            for (int y = 0; y < N; y++) for (int x = 0; x < N; x++)
                {
                    float qx = (x + .5f) / N - .5f, qy = ((y + .5f) / N - .5f) * 1.2f;
                    float u = Mathf.Clamp01((.85f - Mathf.Sqrt(qx * qx + qy * qy)) / .6f);
                    float m = Mathf.Pow(Mathf.Lerp(.68f, 1f, u * u * (3 - 2 * u)), 1.06f);
                    float a = srgb ? Mathf.LinearToGammaSpace(m) : m;
                    px[x + y * N] = new Color(a, a, a, a);
                }
            t.SetPixels(px); t.Apply();
            return t;
        }

        // 色の表: 入力は PPv2 の決まり(LogC で 0〜1)、出力は線形の色
        // expo: 見本の色の仕上げの明るさ(script.js 1687 行: 1F のロビーは .88、吹き抜けの真ん中と 2F〜は 1)。仕上げの途中(pow 1.4 の前)に掛かるので、出来た表を割っても同じにならない
        public static Texture3D MakeLut(float expo = .88f)
        {
            const int N = 32;
            var t = new Texture3D(N, N, N, TextureFormat.RGBAHalf, false) { name = "SampleGradeLut", wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
            var px = new Color[N * N * N];
            for (int b = 0; b < N; b++) for (int g = 0; g < N; g++) for (int r = 0; r < N; r++)
                    {
                        var x = new Vector3(LogCToLinear(r / (N - 1f)), LogCToLinear(g / (N - 1f)), LogCToLinear(b / (N - 1f))) * (.66f / .6f);
                        var v = new Vector3(.59719f * x.x + .35458f * x.y + .04823f * x.z, .07600f * x.x + .90834f * x.y + .01566f * x.z, .02840f * x.x + .13383f * x.y + .83777f * x.z);
                        v = new Vector3(Rrt(v.x), Rrt(v.y), Rrt(v.z));
                        var o = new Vector3(1.60475f * v.x - .53108f * v.y - .07367f * v.z, -.10208f * v.x + 1.10813f * v.y - .00605f * v.z, -.00327f * v.x - .07276f * v.y + 1.07602f * v.z);
                        var c = new Vector3(Mathf.LinearToGammaSpace(Mathf.Clamp01(o.x)), Mathf.LinearToGammaSpace(Mathf.Clamp01(o.y)), Mathf.LinearToGammaSpace(Mathf.Clamp01(o.z))) * expo;
                        float l = c.x * .299f + c.y * .587f + c.z * .114f;
                        c = new Vector3(Mathf.Max(l + (c.x - l) * 1.3f, 0), Mathf.Max(l + (c.y - l) * 1.3f, 0), Mathf.Max(l + (c.z - l) * 1.3f, 0));
                        c = new Vector3(Mathf.Pow(c.x, 1.4f) * 1.72f * .84f, Mathf.Pow(c.y, 1.4f) * 1.72f * .8f, Mathf.Pow(c.z, 1.4f) * 1.72f * .82f);
                        px[r + g * N + b * N * N] = new Color(Mathf.GammaToLinearSpace(Mathf.Clamp01(c.x)), Mathf.GammaToLinearSpace(Mathf.Clamp01(c.y)), Mathf.GammaToLinearSpace(Mathf.Clamp01(c.z)), 1);
                    }
            t.SetPixels(px); t.Apply();
            return t;
        }
        static float Rrt(float v) => (v * (v + .0245786f) - .000090537f) / (v * (.983729f * v + .4329510f) + .238081f);
        static float LogCToLinear(float x)
        {
            const float cut = .011361f, a = 5.555556f, b = .047996f, c = .244161f, d = .386036f, e = 5.301883f, f = .092819f;
            return x > e * cut + f ? (Mathf.Pow(10, (x - d) / c) - b) / a : (x - f) / e;
        }

        // ================= 出現する場所(CCK の SpawnPoint を動かす) =================
        // 見本の出現は (0, 0, -29)、向きは窓の方。Unity では (0, 0, 29*1.3)、Y 回転 180 度。
        // ================= BGM(2026-12-15 [色]、指示 20261215081600066) =================
        // 音は見本の「音を出す」(script.js startAudio、index.html 1773〜1786 行)を、見本のコードのまま GitHub のブラウザで書き出した物(render-bgm.yml)。
        // くり返し: 32〜96 秒の 64 秒(見本のパッドが 32 秒で一回り)を loop。音量は見本のまま(master .8 は書き出しに入っている)なので volume 1。
        // 2D(spatialBlend 0)= どこにいても同じ大きさ。見本も場所で音量が変わらない(パンだけ)。
        // 読み方 Streaming: Unity の Audio Clip の説明 https://docs.unity.com/ja-jp/engine/6000.6/manual/audio/reference/class-audio-clip
        //   (Decompress On Load は「大きいファイルには使わない」、Streaming は「メモリが最小」)。音質(Quality)は Unity の既定のまま。
        // cluster ではワールドの AudioSource が鳴る(https://docs.cluster.mu/creatorkit/en/world/unity-spec/asset の AudioLink の項)。
        const string BGM = "Assets/SpaceHotel/Audio/bgm_loop.ogg";
        static void BuildAudio(Transform root)
        {
            var imp = AssetImporter.GetAtPath(BGM) as AudioImporter;
            if (imp == null) { Debug.LogWarning("[宇宙ホテル] BGM がありません: " + BGM); return; }
            var ss = imp.defaultSampleSettings;
            if (ss.loadType != AudioClipLoadType.Streaming) { ss.loadType = AudioClipLoadType.Streaming; imp.defaultSampleSettings = ss; imp.SaveAndReimport(); }
            var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(BGM);
            var go = new GameObject("BGM"); go.transform.SetParent(root, false);
            var a = go.AddComponent<AudioSource>();
            a.clip = clip; a.loop = true; a.playOnAwake = true; a.spatialBlend = 0f; a.volume = 1f;
        }

        // ================= 座れる椅子(2026-12-15 [2F〜7F]、指示 20261215090800068) =================
        // 席は見本の形から書き出した Assets/SpaceHotel/Data/seats.json(tools/export/seats.js、GitHub の seats.yml)。座標は見本の世界 → z を反転。
        // cluster の Ridable Item: Seat(座る所・向き)と Exit(降りる所)を指し、同じ物か子に Collider が1つ以上要る
        //   https://docs.cluster.mu/creatorkit/en/item-components/ridable-item 。CCK 3.4.0 RidableItem.cs は [RequireComponent(typeof(Item))] で Item も付く。
        // Seat の前は +Z(https://zenn.dev/vkao/articles/ebc54353d41020 で Seat を Z だけで前後にずらす)。座る所は座面の上の真ん中。
        // CCK の型は名前で探す(GitHub の見た目の試しには CCK が無い。その時は箱と Seat・Exit だけ作る)。
        // Item の ID は席の番号から決める(0x5348… + 番号)。cluster の組み立てと上げで別々に作り直しても同じ ID になるように
        //   (CCK の上げの画面は ItemIdAssigner で空の ID だけを乱数で埋める。CCK 3.4.0 Editor/Builder/ItemIdAssigner.cs)。
        // 椅子にぶつかる当たり判定は、椅子の形そのもの(不透明の止まった物の MeshCollider)が前から持っている。この箱は座る時に押す所。
        [Serializable] class SeatList { public SeatOne[] seats; }
        // 2026-12-20 指示 20261220141300130「2にしよう」: 座れる席の切り替え表(ブラウザ版 sit.js と同じ seats_on.json)。外した席には Ridable Item も箱も置かない(椅子の形は見本のまま残る)
        [Serializable] class SeatOn { public bool all = true; public string[] on; }
        [Serializable] class SeatOne { public int f; public string k; public float[] s, fw, c, z, e; }
        public static string SeatReport = "座れる椅子: 作っていない";
        static bool ExitFree(Vector3 p, Transform own)
        {   // 足元(上 1 m から下 2 m)に床があり、人の大きさ(半径 .25、高さ .6〜1.2 m)がほかの当たり判定に入らない
            bool floor = false;
            foreach (var h in Physics.RaycastAll(p + Vector3.up, Vector3.down, 2f, ~0, QueryTriggerInteraction.Ignore)) if (!h.collider.transform.IsChildOf(own)) { floor = true; break; }
            if (!floor) return false;
            foreach (var c in Physics.OverlapCapsule(p + Vector3.up * .6f, p + Vector3.up * 1.2f, .25f, ~0, QueryTriggerInteraction.Ignore)) if (!c.transform.IsChildOf(own)) return false;
            return true;
        }
        static void BuildSeats(Transform root)
        {
            const string P = DATA + "/seats.json";
            if (!File.Exists(P)) { SeatReport = "座れる椅子: seats.json が無い"; Debug.LogWarning("[宇宙ホテル] " + SeatReport); return; }
            var L = JsonUtility.FromJson<SeatList>(File.ReadAllText(P));
            var ON = File.Exists(DATA + "/seats_on.json") ? JsonUtility.FromJson<SeatOn>(File.ReadAllText(DATA + "/seats_on.json")) : new SeatOn();
            var onSet = ON.all || ON.on == null ? null : new HashSet<string>(ON.on); int nOff = 0; int nMoved = 0, nStuck = 0; Physics.SyncTransforms();
            Type ridT = null;
            foreach (var asm in AppDomain.CurrentDomain.GetAssemblies()) { ridT = asm.GetType("ClusterVR.CreatorKit.Item.Implements.RidableItem", false); if (ridT != null) break; }
            var top = new GameObject("Seats"); top.transform.SetParent(root, false);
            var per = new SortedDictionary<string, int>(); int nRide = 0, nExit = 0;
            for (int i = 0; i < L.seats.Length; i++)
            {
                var q = L.seats[i];
                if (onSet != null && !onSet.Contains($"{q.f}F {q.k}")) { nOff++; continue; }
                var fw = Fz(new Vector3(q.fw[0], 0, q.fw[1]));
                var go = new GameObject($"Seat_{q.f}F_{q.k}_{i:000}"); go.transform.SetParent(top.transform, false);
                go.transform.SetPositionAndRotation(Fz(new Vector3(q.s[0], q.s[1], q.s[2])), Quaternion.LookRotation(fw, Vector3.up));
                var bc = go.AddComponent<BoxCollider>();
                bc.center = go.transform.InverseTransformPoint(Fz(new Vector3(q.c[0], q.c[1], q.c[2])));
                bc.size = new Vector3(q.z[0], q.z[1], q.z[2]);
                var seat = new GameObject("Seat").transform; seat.SetParent(go.transform, false);
                Transform exit = null;
                if (q.e != null && q.e.Length == 3)
                {
                    exit = new GameObject("Exit").transform; exit.SetParent(go.transform, false);
                    var ep = Fz(new Vector3(q.e[0], q.e[1], q.e[2]));
                    // 2026-12-20 指示 20261220150500133: 見本の降りる所(seats.js が歩ける床で選んだ所)が、机や台の当たり判定に入っている席があった
                    //   (r17 の動きの確かめで 44 席「ふさがり」)。そこが人の大きさでふさがっていたら、座る所のまわり(後ろ・左右・前、0.5〜1.2 m)で空いている所に動かす。
                    //   床の高さは見本の降りる所のまま。人の大きさ 半径 .25・高さ .6〜1.2 m は SpaceHotelCluster.Stand と同じ(見当)
                    if (!ExitFree(ep, go.transform))
                    {
                        var fw3 = go.transform.forward; var rt = go.transform.right; bool ok = false;
                        foreach (var dv in new[] { -fw3, rt, -rt, fw3 })
                        {
                            for (float d = .5f; d <= 1.21f && !ok; d += .1f)
                            {
                                var p2 = go.transform.position + dv * d; p2.y = ep.y;
                                if (ExitFree(p2, go.transform)) { ep = p2; ok = true; }
                            }
                            if (ok) break;
                        }
                        if (ok) nMoved++; else nStuck++;
                    }
                    exit.SetPositionAndRotation(ep, go.transform.rotation); nExit++;
                }
                if (ridT != null)
                {
                    var rid = go.AddComponent(ridT);
                    var so = new SerializedObject(rid);
                    so.FindProperty("seat").objectReferenceValue = seat;
                    if (exit != null) so.FindProperty("exitTransform").objectReferenceValue = exit;
                    so.ApplyModifiedPropertiesWithoutUndo();
                    foreach (var c in go.GetComponentsInChildren<Component>())
                    {
                        if (c == null || c.GetType().FullName != "ClusterVR.CreatorKit.Item.Implements.Item") continue;
                        var si = new SerializedObject(c);
                        si.FindProperty("itemName").stringValue = q.k == "sofa" ? "ソファ" : "椅子";
                        si.FindProperty("id.value").ulongValue = 0x5348000000000000UL + (ulong)(i + 1);
                        si.ApplyModifiedPropertiesWithoutUndo(); nRide++;
                    }
                }
                var key = $"{q.f}F {q.k}"; per[key] = per.TryGetValue(key, out var n) ? n + 1 : 1;
            }
            var sb = new System.Text.StringBuilder();
            sb.Append($"座れる椅子: {L.seats.Length - nOff} 席(表 {L.seats.Length} のうち seats_on.json で外した {nOff}・降りる所を空いた所へ動かした {nMoved}・空きが無い {nStuck}・Ridable Item {nRide}・降りる所あり {nExit}・CCK {(ridT != null ? "あり" : "なし")})");
            foreach (var kv in per) sb.Append($" / {kv.Key} {kv.Value}");
            SeatReport = sb.ToString(); Debug.Log("[宇宙ホテル] " + SeatReport);
        }

        // エレベーターの階のボタン(指示 20261215121400076「カゴの中に入れなくて良い・ボタンで階にワープできて欲しい」)。
        // ボタンの形は見本側(make_site.py が乗り場の扉の右に足す板)から書き出し済み。ここでは押す所と行き先だけを作る。
        // ボタンごと: Item + 押せる箱(BoxCollider)+ InteractItemTrigger(Target Player = 押した人へ合図 key)。
        // 行き先ごと: WarpPlayerGimmick(Target Player・同じ key)。押した人だけがその階の乗り場の前へ移る。
        //   https://docs.cluster.mu/creatorkit/en/trigger-components/interact-item-trigger
        //   https://docs.cluster.mu/creatorkit/en/gimmick-components/warp-player-gimmick
        // 位置・向きは tools/export/lift_buttons.js が見本から書き出した Data/lift_buttons.json(見本の世界の座標、z を反転して置く)。
        // Item の ID は 0x4C49… + 番号で決める(上げ直しても同じ ID。椅子は 0x5348…)。
        [Serializable] class LiftBtnList { public LiftBtn[] btns; public LiftWarp[] warps; public LiftBlock[] blocks; }
        [Serializable] class LiftBlock { public int l, f; public float[] c, n, s; }
        [Serializable] class LiftBtn { public int l, f, t; public float[] c, r, u, n; }
        [Serializable] class LiftWarp { public int l, t; public float[] p, fw; }
        public static string LiftReport = "エレベーターのボタン: 作っていない";
        static Type FindCck(string name)
        {
            foreach (var asm in AppDomain.CurrentDomain.GetAssemblies()) { var t = asm.GetType(name, false); if (t != null) return t; }
            return null;
        }
        static bool LIFTBTN => Environment.GetEnvironmentVariable("SPACEHOTEL_LIFTBTN") == "1";   // 1 なら前の形(小さい行き先ボタンも押せる)
        static readonly int[] STOPS = { 0, 1, 2, 6 };   // エレベーターが止まる階(見本 script.js の STOPS、0 始まり)
        public static int DoorTo(int l, int f)
        {   // 扉を押した時の行き先(2026-12-20 指示 00140「1階　最上階はそれぞれ片方の扉を　最上階、一回　に行くボタンとする」):
            //   0 番は上へ・1 番は下へ。1F は 0 番が 2F・1 番が 7F へ直行。7F は 1 番が 3F(1 つ下の止まる階)・0 番が 1F へ直行。止まらない階なら -1
            int i = Array.IndexOf(STOPS, f); if (i < 0) return -1; int last = STOPS.Length - 1;
            if (i == 0) return l == 0 ? STOPS[1] : STOPS[last];
            if (i == last) return l == 1 ? STOPS[last - 1] : STOPS[0];
            return l == 0 ? STOPS[i + 1] : STOPS[i - 1];
        }
        static void BuildLiftButtons(Transform root)
        {
            const string P = DATA + "/lift_buttons.json";
            if (!File.Exists(P)) { LiftReport = "エレベーターのボタン: lift_buttons.json が無い"; Debug.LogWarning("[宇宙ホテル] " + LiftReport); return; }
            var L = JsonUtility.FromJson<LiftBtnList>(File.ReadAllText(P));
            var trigT = FindCck("ClusterVR.CreatorKit.Trigger.Implements.InteractItemTrigger");
            var warpT = FindCck("ClusterVR.CreatorKit.Gimmick.Implements.WarpPlayerGimmick");
            var top = new GameObject("LiftButtons"); top.transform.SetParent(root, false);
            int nWarp = 0, nTrig = 0;
            foreach (var w in L.warps)
            {
                var go = new GameObject($"LiftWarp_L{w.l}_{w.t + 1}F"); go.transform.SetParent(top.transform, false);
                go.transform.SetPositionAndRotation(Fz(new Vector3(w.p[0], w.p[1], w.p[2])), Quaternion.LookRotation(Fz(new Vector3(w.fw[0], 0, w.fw[1])), Vector3.up));
                if (warpT == null) continue;
                var so = new SerializedObject(go.AddComponent(warpT));
                so.FindProperty("key.target").intValue = 1;   // GimmickTarget.Player
                so.FindProperty("key.key").stringValue = $"lift{w.l}_to{w.t + 1}F";
                so.FindProperty("targetTransform").objectReferenceValue = go.transform;
                so.ApplyModifiedPropertiesWithoutUndo(); nWarp++;
            }
            // 乗り場の扉の見えない壁: カゴ・扉は動く物で当たり判定が無い。扉を抜けて縦穴に落ちないよう、閉じた扉の所に箱だけを置く(カゴには入れなくてよい 00076)
            int nBlk = 0, nDoor = 0;
            foreach (var k in L.blocks ?? new LiftBlock[0])
            {
                var go = new GameObject($"LiftDoorWall_L{k.l}_{k.f + 1}F"); go.transform.SetParent(top.transform, false);
                go.transform.SetPositionAndRotation(Fz(new Vector3(k.c[0], k.c[1], k.c[2])), Quaternion.LookRotation(Fz(new Vector3(k.n[0], 0, k.n[1])), Vector3.up));
                go.AddComponent<BoxCollider>().size = new Vector3(k.s[0], k.s[1], k.s[2]); nBlk++;
                // 2026-12-20 指示 20261220160300140「上へ　下へ」「扉を押したら移動で」「1階は2機とも上へいく」: 見た目は変えず、扉そのものを押す所にする。
                //   扉の見えない壁の前(乗り場の側 = n)に薄い押す箱を重ね、押すと 1 つ上・1 つ下の止まる階(1F・2F・3F・7F、見本の STOPS)の同じ機の前へワープ。
                //   エレベーター 0 = 上へ、1 = 下へ。1F は 1 番が 7F へ直行、7F は 0 番が 1F へ直行(DoorTo。7F の 1 つ下の止まる階は 3F。4F〜6F の客室の階には乗り場が無い)
                if (trigT == null || warpT == null) continue;
                int to = DoorTo(k.l, k.f); if (to < 0) continue;
                var db = new GameObject($"LiftDoor_L{k.l}_{k.f + 1}F_to{to + 1}F"); db.transform.SetParent(top.transform, false);
                db.transform.SetPositionAndRotation(go.transform.position, go.transform.rotation); db.layer = 14;
                var dc = db.AddComponent<BoxCollider>(); dc.size = new Vector3(k.s[0], k.s[1], .06f); dc.center = new Vector3(0, 0, k.s[2] / 2 + .03f);
                var dtr = db.AddComponent(trigT);
                foreach (var c in db.GetComponentsInChildren<Component>())
                {
                    if (c == null || c.GetType().FullName != "ClusterVR.CreatorKit.Item.Implements.Item") continue;
                    var si = new SerializedObject(c);
                    si.FindProperty("itemName").stringValue = $"エレベーター {(Math.Abs(Array.IndexOf(STOPS, to) - Array.IndexOf(STOPS, k.f)) > 1 ? "直行" : to > k.f ? "上へ" : "下へ")}({to + 1}F)";
                    si.FindProperty("id.value").ulongValue = 0x4C44000000000000UL + (ulong)(k.l * 16 + k.f + 1);
                    si.ApplyModifiedPropertiesWithoutUndo();
                }
                var sd = new SerializedObject(dtr); var ad = sd.FindProperty("triggers"); ad.arraySize = 1; var ed = ad.GetArrayElementAtIndex(0);
                ed.FindPropertyRelative("target").intValue = 2;   // 行き先ボタンと同じ(値 2 = 画面では Owner、押した人)
                ed.FindPropertyRelative("key").stringValue = $"lift{k.l}_to{to + 1}F"; ed.FindPropertyRelative("type").intValue = 0;
                sd.ApplyModifiedPropertiesWithoutUndo(); nDoor++;
            }
            // 2026-12-20 指示 20261220160300140「小さい行き先ボタンは押しづらいのでなしだ」: 行き先ボタンの押す仕掛けは置かない(板の見た目は見本のまま残る)。扉の上へ・下へだけ
            for (int i = 0; i < (LIFTBTN ? L.btns.Length : 0); i++)
            {
                var b = L.btns[i];
                var go = new GameObject($"LiftBtn_L{b.l}_{b.f + 1}F_to{b.t + 1}F"); go.transform.SetParent(top.transform, false);
                go.transform.SetPositionAndRotation(Fz(new Vector3(b.c[0], b.c[1], b.c[2])), Quaternion.LookRotation(Fz(new Vector3(b.n[0], b.n[1], b.n[2])), Fz(new Vector3(b.u[0], b.u[1], b.u[2]))));
                var bc = go.AddComponent<BoxCollider>(); bc.size = new Vector3(.18f, .13f, .14f); bc.center = new Vector3(0, 0, .04f);
                // 2026-12-20 指示 20261220150500133「エレベーターも使えないじゃないか」: 押す箱を前(+Z = 板の外向き n)へ 11 cm 出す。
                //   前は箱の厚み 6 cm が板の中心にあり、板の形(建物の当たり判定)と重なってクリックが板に当たっていた見当(SpaceHotelCluster の「クリックの線」で確かめる)
                if (trigT == null) continue;
                var trig = go.AddComponent(trigT);
                go.layer = 14;   // CCK LayerName.InteractableItem(InteractItemTrigger の Reset と同じ)
                foreach (var c in go.GetComponentsInChildren<Component>())
                {
                    if (c == null || c.GetType().FullName != "ClusterVR.CreatorKit.Item.Implements.Item") continue;
                    var si = new SerializedObject(c);
                    si.FindProperty("itemName").stringValue = $"エレベーター {b.t + 1}F へ";
                    si.FindProperty("id.value").ulongValue = 0x4C49000000000000UL + (ulong)(i + 1);
                    si.ApplyModifiedPropertiesWithoutUndo();
                }
                var st = new SerializedObject(trig);
                var arr = st.FindProperty("triggers"); arr.arraySize = 1;
                var e = arr.GetArrayElementAtIndex(0);
                e.FindPropertyRelative("target").intValue = 2;   // TriggerTarget.Player(画面では Owner。押した人)
                // 2026-12-20 指示 20261220150500133: 一度「Player は物の仕掛けで使えない」と読んで Owner の名前で選び直したが、CCK 3.4.0 の列挙に Owner という名前は無く
                //   Unity で止まった(予約表 r18)。値 2(Player)は、物の仕掛けの画面では Owner と出る(上の行の元の説明どおり)。値は戻し、名前と画面の表示名を報告に出して確かめる
                e.FindPropertyRelative("key").stringValue = $"lift{b.l}_to{b.t + 1}F";
                e.FindPropertyRelative("type").intValue = 0;     // ParameterType.Signal
                st.ApplyModifiedPropertiesWithoutUndo(); nTrig++;
            }
            LiftReport = $"エレベーターのボタン: {L.btns.Length} 個(押せる Item {nTrig})・押せる扉 {nDoor}(0 番 上へ・1 番 下へ、1F の 1 番は 7F へ・7F の 0 番は 1F へ直行)・行き先 {L.warps.Length} か所(ワープ {nWarp})・扉の見えない壁 {nBlk}・CCK {(trigT != null && warpT != null ? "あり" : "なし")}";
            Debug.Log("[宇宙ホテル] " + LiftReport);
        }

        [Serializable] class Spawn { public float[] pos; public float[] look; }
        static void PlaceSpawn()
        {
            var pos = new Vector3(0, 0, 29 * HK); var rot = Quaternion.Euler(0, 180, 0);
            // 2026-12-27 指示 20261227161100260: 新しいワールドは見本の最初の視点(views.json の1つ目、書き出しの段が Data/spawn.json に写す)に出る
            if (File.Exists(DATA + "/spawn.json"))
            {
                var sp = JsonUtility.FromJson<Spawn>(File.ReadAllText(DATA + "/spawn.json"));
                // 雛形の見本の座標はそのまま書き出した形の座標(宇宙ホテルの見本と違い 1.3 倍は形の中に無い)ので、z の反転だけ(RefPos の ×1.3 を掛けると部屋の外に出た、試しの部屋 r144)
                pos = Fz(new Vector3(sp.pos[0], Mathf.Max(0, sp.pos[1] - 1.6f), sp.pos[2]));
                var d = Fz(new Vector3(sp.look[0], 0, sp.look[2])) - new Vector3(pos.x, 0, pos.z);
                if (d.sqrMagnitude > 1e-6f) rot = Quaternion.LookRotation(d.normalized, Vector3.up);
            }
            bool found = false;
            foreach (var mb in UnityEngine.Object.FindObjectsByType<MonoBehaviour>(FindObjectsSortMode.None))
            {
                if (mb == null || mb.GetType().Name != "SpawnPoint") continue;
                mb.transform.SetPositionAndRotation(pos, rot); found = true;
            }
            if (!found) Debug.LogWarning("[宇宙ホテル] SpawnPoint が見つかりません。CCK のワールドのひな形のシーンで実行してください");
        }
    }
}
