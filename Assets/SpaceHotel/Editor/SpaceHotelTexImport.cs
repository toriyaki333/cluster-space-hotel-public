// 模様の画像(Data/Tex)を、最初の読み込みの時から正しい設定で読ませる。
// 前は Unity が一度ふつうに読んだ後、Builder が設定を変えてもう一度読み直していた(85枚を2回。v8 で確認が遅かった原因)。
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using UnityEditor;
using UnityEngine;

namespace SpaceHotel
{
    public class SpaceHotelTexImport : AssetPostprocessor
    {
        const string TEXDIR = "Assets/SpaceHotel/Data/Tex/";
        const string SCENE = "Assets/SpaceHotel/Data/scene.json.gz";
        [System.Serializable] class Tex { public string file, wrapS, wrapT; public int srgb; }
        [System.Serializable] class Scene { public Tex[] texs; }
        static Dictionary<string, Tex> map;

        static Tex Find(string file)
        {
            if (map == null)
            {
                map = new Dictionary<string, Tex>();
                if (!File.Exists(SCENE)) return null;
                using (var fs = File.OpenRead(SCENE)) using (var gz = new GZipStream(fs, CompressionMode.Decompress)) using (var sr = new StreamReader(gz))
                {
                    var s = JsonUtility.FromJson<Scene>(sr.ReadToEnd());
                    foreach (var t in s.texs) if (!map.ContainsKey(t.file)) map[t.file] = t;
                }
            }
            map.TryGetValue(file, out var r); return r;
        }

        static TextureWrapMode Wrap(string w) => w == "repeat" ? TextureWrapMode.Repeat : (w == "mirror" ? TextureWrapMode.Mirror : TextureWrapMode.Clamp);

        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith(TEXDIR)) return;
            var t = Find(Path.GetFileName(assetPath)); if (t == null) return;
            var imp = (TextureImporter)assetImporter;
            // SpaceHotelBuilder.LoadTextures と同じ設定(変えたら両方を直す)
            imp.textureType = TextureImporterType.Default; imp.sRGBTexture = t.srgb == 1; imp.wrapModeU = Wrap(t.wrapS); imp.wrapModeV = Wrap(t.wrapT);
            imp.npotScale = TextureImporterNPOTScale.None; imp.mipmapEnabled = true; imp.anisoLevel = 8; imp.filterMode = FilterMode.Trilinear;
            imp.maxTextureSize = SpaceHotelBuilder.TEXMAX; imp.textureCompression = TextureImporterCompression.CompressedHQ; imp.alphaIsTransparency = false;   // 2026-12-20 指示 00135: 上限は Builder の TEXMAX と同じ
        }

        // scene.json.gz が変わったら、次の読み込みで読み直す
        static void OnPostprocessAllAssets(string[] imported, string[] deleted, string[] moved, string[] movedFrom)
        {
            foreach (var p in imported) if (p == SCENE) map = null;
        }
    }
}
