// 宇宙ホテル: Unity を開いたままで、短い試しを外から始める(2026-12-13 v14。1回の試しを1分以内にするため、毎回の起動・コンパイル 約47秒を省く)。
// デスクトップ/宇宙ホテルSS/run_diag.txt を置くと、1秒以内に始まる。中身は 1行に1つ「名前=値」(例 SPACEHOTEL_DIAG=AS)。
// BUILD=1 の行があればシーンを作ってから撮る。C# が変わっていれば先に読み直す(コンパイルのあと、もう一度ここに来て撮る)。
// 終わると run_diag_done.txt に終わった時刻を書く(Muse はこれを待ってから diag_report.txt を push する)。
using System;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace SpaceHotel
{
    [InitializeOnLoad]
    static class SpaceHotelTrigger
    {
        static double next, nextAlive;
        static SpaceHotelTrigger() { EditorApplication.update += Tick; }
        static string Dir => Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "宇宙ホテルSS");

        static void Tick()
        {
            if (EditorApplication.timeSinceStartup < next) return;
            next = EditorApplication.timeSinceStartup + 1;
            // v15: 生きている印(5秒ごと)。tools/muse/keep_unity.sh が古くなったら固まったとみて開き直す。run.sh は開いているかをこれで見る
            if (EditorApplication.timeSinceStartup >= nextAlive)
            {
                nextAlive = EditorApplication.timeSinceStartup + 5;
                try { Directory.CreateDirectory(Dir); File.WriteAllText(Path.Combine(Dir, "unity_alive.txt"), DateTimeOffset.UtcNow.ToUnixTimeSeconds().ToString()); } catch (Exception) { }
            }
            var f = Path.Combine(Dir, "run_diag.txt");
            if (!File.Exists(f) || EditorApplication.isCompiling || EditorApplication.isUpdating) return;
            var mark = f + ".refreshed";
            // v15: C# もデータも変わっていない回(run.sh が REFRESH=0 を書く)は読み直しを省いてすぐ撮る
            if (!File.Exists(mark) && Array.IndexOf(File.ReadAllLines(f), "REFRESH=0") >= 0) { Process(f, mark, 0); return; }
            if (!File.Exists(mark))
            {   // 1回目: 取り込んだ C# やデータを読み直す。コンパイルが起きれば、終わったあと次の Tick で続きをする
                // v15: 見つけた時刻を書いておき、読み直し・コンパイルにかかった秒を測る(コンパイルで中の値は消えるのでファイルに残す)
                File.WriteAllText(mark, DateTime.Now.Ticks.ToString());
                AssetDatabase.Refresh();
                return;
            }
            long ticks;
            double reload = long.TryParse(File.ReadAllText(mark).Trim(), out ticks) ? (DateTime.Now - new DateTime(ticks)).TotalSeconds : -1;
            Process(f, mark, reload);
        }

        // v15: Unity が開いていない時に tools/muse/run.sh が使う入口(-batchmode -executeMethod SpaceHotel.SpaceHotelTrigger.RunNow、-quit は付けない)。
        // 起動したばかりでコンパイルは済んでいるので読み直しを省いてすぐ撮る。そのあと Unity は開いたままになり、次からは Tick が拾う
        public static void RunNow()
        {
            var f = Path.Combine(Dir, "run_diag.txt");
            if (!File.Exists(f)) { Debug.LogError("[宇宙ホテル] run_diag.txt がありません"); return; }
            Process(f, f + ".refreshed", EditorApplication.timeSinceStartup);
        }

        // v15 直し(2026-12-13): batchmode で開いたままにすると、見張り(Tick)が回らず Unity が閉じて開き直すのをくり返した。
        // そこで keep_unity.sh は -executeMethod SpaceHotel.SpaceHotelTrigger.Serve で起こし、この中で止まらずに見張る(1つの流れの中で待つので、
        // Unity の毎こまの更新に頼らない)。C# やデータが変わった回は、読み直しのため Unity を閉じる(keep_unity.sh が開き直し、起動の時にコンパイルされる)
        public static void Serve()
        {
            var f = Path.Combine(Dir, "run_diag.txt");
            Directory.CreateDirectory(Dir);
            Debug.Log("[宇宙ホテル] 見張りを始めます: " + f);
            bool first = true;
            while (true)
            {
                try { File.WriteAllText(Path.Combine(Dir, "unity_alive.txt"), DateTimeOffset.UtcNow.ToUnixTimeSeconds().ToString()); } catch (Exception) { }
                if (File.Exists(f))
                {
                    bool unchanged = Array.IndexOf(File.ReadAllLines(f), "REFRESH=0") >= 0;
                    if (first || unchanged) Process(f, f + ".refreshed", first ? EditorApplication.timeSinceStartup : 0);
                    else { Debug.Log("[宇宙ホテル] C# やデータが変わったので、読み直すために Unity を閉じます(すぐ開き直されます)"); EditorApplication.Exit(0); return; }
                }
                first = false;
                System.Threading.Thread.Sleep(500);
            }
        }

        static void Process(string f, string mark, double reload)
        {
            string[] lines = File.ReadAllLines(f);
            File.Delete(f); if (File.Exists(mark)) File.Delete(mark);
            bool build = false;
            foreach (var raw in lines)
            {
                var line = raw.Trim(); int eq = line.IndexOf('=');
                if (eq <= 0) continue;
                string k = line.Substring(0, eq).Trim(), v = line.Substring(eq + 1).Trim();
                if (k == "BUILD") build = v == "1"; else if (k != "REFRESH") Environment.SetEnvironmentVariable(k, v);
            }
            Environment.SetEnvironmentVariable("SPACEHOTEL_T_RELOAD", reload.ToString(System.Globalization.CultureInfo.InvariantCulture));
            Environment.SetEnvironmentVariable("SPACEHOTEL_T_BUILD", "0");
            var t0 = DateTime.Now;
            try
            {
                if (build)
                {
                    SpaceHotelBuilder.Build();
                    Environment.SetEnvironmentVariable("SPACEHOTEL_T_BUILD", (DateTime.Now - t0).TotalSeconds.ToString(System.Globalization.CultureInfo.InvariantCulture));
                }
                SpaceHotelDiag.Run();
            }
            catch (Exception e) { Debug.LogError("[宇宙ホテル] 短い試しが止まりました: " + e); }
            File.WriteAllText(Path.Combine(Dir, "run_diag_done.txt"), $"{DateTime.Now:yyyy-MM-dd HH:mm:ss} 終わり({(DateTime.Now - t0).TotalSeconds:0.0} 秒)");
        }
    }
}
