// 2026-12-22 指示 20261222120100199(コーディネーター「試し用の小さなプレイヤーで本当の SetPass を測る」): 本番と同じシーンを Linux のプレイヤーで開き、
//   比べの場所(SpaceHotelFloors の 29 か所)ごとに数フレーム描いてから、Unity の Rendering の数え(ProfilerRecorder の LastValue = 前のフレームの値)を書き出して終わる。
//   資料: https://docs.unity.com/en-us/engine/6000.0/manual/analysis/graphics-performance-profiling/profile-rendering/profiler-rendering
//   この組(SpaceHotel.Probe.asmdef)は SPACEHOTEL_PROBE が有る時だけ作る(試しのプレイヤーの組み立てだけ。エディタ・cluster に上げる形には入らない)
#if SPACEHOTEL_PROBE
using System.Collections;
using System.IO;
using System.Text;
using Unity.Profiling;
using UnityEngine;

namespace SpaceHotel.Probe
{
    public class SetPassProbe : MonoBehaviour
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot() { Debug.Log("[SetPassProbe] 起動"); Application.runInBackground = true; QualitySettings.vSyncCount = 0;   // r2: 起動の後フレームが進まず 25 分止まった(画面の前に出ていないと止まる見当)
            Application.targetFrameRate = -1; new GameObject("SetPassProbe").AddComponent<SetPassProbe>(); }

        static string Arg(string k) { var a = System.Environment.GetCommandLineArgs(); for (int i = 0; i + 1 < a.Length; i++) if (a[i] == k) return a[i + 1]; return null; }

        IEnumerator Start()
        {
            string outp = Arg("-probeOut") ?? Path.Combine(Application.persistentDataPath, "probe_out.txt");
            var sb = new StringBuilder();
            var go = new GameObject("ProbeCam"); var cam = go.AddComponent<Camera>();
            cam.fieldOfView = 64; cam.nearClipPlane = .05f; cam.farClipPlane = 6000; cam.clearFlags = CameraClearFlags.Skybox; cam.allowHDR = true;   // SpaceHotelFloors と同じ(後処理は付けない)
            foreach (var c in Camera.allCameras) if (c != cam) c.enabled = false;
            var sp = ProfilerRecorder.StartNew(ProfilerCategory.Render, "SetPass Calls Count");
            var dc = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Draw Calls Count");
            var bt = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Batches Count");
            var tr = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Triangles Count");
            sb.AppendLine($"画面 {Screen.width}x{Screen.height}・描く道 {SystemInfo.graphicsDeviceType}・{SystemInfo.graphicsDeviceName}・数えが有るか SetPass {sp.Valid}・Draw {dc.Valid}");
            File.WriteAllText(outp, sb.ToString());
            var t0 = Time.realtimeSinceStartup;
            for (int i = 0; i < 3; i++) yield return null;
            Debug.Log($"[SetPassProbe] 最初の 3 フレーム {Time.realtimeSinceStartup - t0:0.0} 秒");
            foreach (var raw in File.ReadAllLines(Path.Combine(Application.streamingAssetsPath, "probe_views.txt")))
            {
                var f = raw.Split('\t'); if (f.Length < 6) continue;
                var ci = System.Globalization.CultureInfo.InvariantCulture; float x = float.Parse(f[1], ci), y = float.Parse(f[2], ci), z = float.Parse(f[3], ci), yaw = float.Parse(f[4], ci), pitch = float.Parse(f[5], ci);
                go.transform.position = new Vector3(x * 1.3f, y, -z * 1.3f);   // 見本の x,z は 1.3 倍・z は反転(SpaceHotelFloors と同じ)
                go.transform.rotation = Quaternion.Euler(-pitch * Mathf.Rad2Deg, -yaw * Mathf.Rad2Deg, 0);
                for (int i = 0; i < 2; i++) yield return null;   // 動かした後の1フレームを描き、次のフレームで前のフレーム(この場所)の数え LastValue を読む
                sb.AppendLine($"{f[0]}\tSetPass {sp.LastValue}\tDraw {dc.LastValue}\tBatches {bt.LastValue}\t三角形 {tr.LastValue}");
                File.WriteAllText(outp, sb.ToString());   // r1: 10 分で止められ何も残らなかった。場所ごとに書き足す
                Debug.Log($"[SetPassProbe] {f[0]} {Time.realtimeSinceStartup - t0:0.0} 秒");
            }
            File.WriteAllText(outp, sb.ToString());
            Application.Quit();
        }
    }
}
#endif
