// 宇宙ホテル: GitHub Actions の Unity(GameCI の Docker)だけで使う入口(2026-12-13)。
// tools/ci/unity_diag.sh が CI 用のプロジェクトの Assets/Editor/ に写して使う。Muse のプロジェクトには写さない。
//   Prepare: 色空間を Linear にして保存する(SpaceHotelBuilder は Gamma だと作らずに止まるため。初回だけ。2回目からは Library と一緒に残る)
//   Run:     プロジェクトの設定(画質の段・MSAA・影・描く物)を ci_project.txt に書き、Muse と同じ SpaceHotelTrigger.RunNow を呼ぶ
//            (Muse の機械と色がずれた時に、設定の違いを先に比べられるように)
using System;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace SpaceHotel
{
    public static class SpaceHotelCi
    {
        public static void Prepare()
        {
            if (PlayerSettings.colorSpace != ColorSpace.Linear) PlayerSettings.colorSpace = ColorSpace.Linear;
            AssetDatabase.SaveAssets();
            Debug.Log("[宇宙ホテル CI] 色空間: " + PlayerSettings.colorSpace);
        }

        public static void Run()
        {
            try
            {
                var outDir = Environment.GetEnvironmentVariable("CI_OUT");
                if (!string.IsNullOrEmpty(outDir))
                {
                    var s = new StringBuilder();
                    int q = QualitySettings.GetQualityLevel();
                    s.AppendLine($"色空間: {PlayerSettings.colorSpace}");
                    s.AppendLine($"画質の段: {q} {(q >= 0 && q < QualitySettings.names.Length ? QualitySettings.names[q] : "?")}");
                    s.AppendLine($"MSAA: {QualitySettings.antiAliasing} / 影: {QualitySettings.shadows} / 点光源(ピクセル): {QualitySettings.pixelLightCount}");
                    s.AppendLine($"描く物: {SystemInfo.graphicsDeviceName} / {SystemInfo.graphicsDeviceVersion} / CPU {SystemInfo.processorCount} 個");
                    File.WriteAllText(Path.Combine(outDir, "ci_project.txt"), s.ToString(), Encoding.UTF8);
                }
            }
            catch (Exception e) { Debug.LogWarning("[宇宙ホテル CI] ci_project.txt を書けません: " + e.Message); }
            SpaceHotelTrigger.RunNow();
        }
    }
}
