// 2026-12-22 指示 20261222120100199(コーディネーター「試し用の小さなプレイヤーで本当の SetPass を測る」): 本番と同じシーンを組み、
//   Linux のプレイヤー(SPACEHOTEL_PROBE 付き、Assets/SpaceHotel/Probe の SetPassProbe が入る)を作って、画面のある形(xvfb-run)で起こす。
//   プレイヤーが比べの 29 か所の Unity の数え(SetPass・Draw Calls・Batches・三角形)を書き、それを probe_report.txt に写す。
//   止まった時は、どの段で何が出たかをそのまま報告に書く(組み立ての結果・プレイヤーのログの終わり)。.github/workflows/setpass-probe.yml から呼ぶ
using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace SpaceHotel
{
    public static class SpaceHotelProbe
    {
        static string SS => Environment.GetEnvironmentVariable("SPACEHOTEL_SS") is string s && s != "" ? s : Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "宇宙ホテルSS");
        public static void RunCi()
        {
            var t0 = DateTime.Now; var r = new StringBuilder(); string D = Path.Combine(SS, "Unity_probe"); Directory.CreateDirectory(D);
            string sa = "Assets/StreamingAssets", vf = sa + "/probe_views.txt";
            try
            {
                SpaceHotelBuilder.Build(); string scene = EditorSceneManager.GetActiveScene().path;
                r.AppendLine($"シーン: {scene}(組み立て {(DateTime.Now - t0).TotalSeconds:0} 秒)");
                Directory.CreateDirectory(sa); File.WriteAllText(vf, SpaceHotelFloors.ViewsText()); AssetDatabase.Refresh();
                string dir = "/tmp/probe", exe = dir + "/probe.x86_64"; Directory.CreateDirectory(dir);
                var opt = new BuildPlayerOptions { scenes = new[] { scene }, locationPathName = exe, target = BuildTarget.StandaloneLinux64, options = BuildOptions.None, extraScriptingDefines = new[] { "SPACEHOTEL_PROBE" } };
                var t1 = DateTime.Now; var rep = BuildPipeline.BuildPlayer(opt);
                r.AppendLine($"プレイヤーの組み立て: {rep.summary.result}・{(DateTime.Now - t1).TotalSeconds:0} 秒・誤り {rep.summary.totalErrors}");
                if (rep.summary.result != BuildResult.Succeeded) { foreach (var st in rep.steps) foreach (var m in st.messages) if (m.type == LogType.Error) r.AppendLine("  " + m.content); }
                else
                {
                    string o = dir + "/out.txt", log = dir + "/player.log";
                    var psi = new ProcessStartInfo("xvfb-run", $"-a -s \"-screen 0 800x450x24\" {exe} -force-glcore -screen-width 800 -screen-height 450 -screen-fullscreen 0 -logFile {log} -probeOut {o}") { UseShellExecute = false };
                    var t2 = DateTime.Now; var p = Process.Start(psi); bool done = p.WaitForExit(600000); if (!done) p.Kill();
                    r.AppendLine($"プレイヤー: {(done ? "終わった(コード " + p.ExitCode + ")" : "10 分で止めた")}・{(DateTime.Now - t2).TotalSeconds:0} 秒");
                    if (File.Exists(o)) r.Append(File.ReadAllText(o));
                    else { r.AppendLine("数えの書き出しが無い。プレイヤーのログの終わり:"); if (File.Exists(log)) { var L = File.ReadAllLines(log); for (int i = Math.Max(0, L.Length - 40); i < L.Length; i++) r.AppendLine("  " + L[i]); } }
                }
            }
            catch (Exception e) { r.AppendLine("止まった: " + e); }
            finally { if (File.Exists(vf)) { AssetDatabase.DeleteAsset(vf); } }
            File.WriteAllText(Path.Combine(D, "probe_report.txt"), r.ToString(), Encoding.UTF8);
            File.WriteAllText(Path.Combine(SS, "run_diag_done.txt"), $"{DateTime.Now:yyyy-MM-dd HH:mm:ss} 終わり({(DateTime.Now - t0).TotalSeconds:0.0} 秒)");
        }
    }
}
