// 2026-12-13 v8 の Builder(書き出しを読む方式)で使う Unity の関数の形だけ
using System; using System.Collections.Generic;
namespace UnityEngine {
public partial struct Matrix4x4 { public float this[int r,int c]{get=>0;set{}} public Matrix4x4 inverse=>this; public Matrix4x4 transpose=>this; public float determinant=>0; public Vector3 MultiplyPoint3x4(Vector3 p)=>p; public Vector3 MultiplyVector(Vector3 v)=>v; public Vector3 MultiplyPoint(Vector3 p)=>p; public static Matrix4x4 identity; public float m11,m13; public static Matrix4x4 operator*(Matrix4x4 a,Matrix4x4 b)=>a; }
public partial struct Vector4 { public float x,y,z,w; public Vector4(float x,float y,float z,float w){this.x=x;this.y=y;this.z=z;this.w=w;} public static Vector4 zero; }
public enum MeshTopology{Triangles,Quads,Lines,LineStrip,Points}
public enum TextureWrapMode{Repeat,Clamp,Mirror,MirrorOnce}
public enum FilterMode{Point,Bilinear,Trilinear}
public enum FogMode{Linear=1,Exponential,ExponentialSquared}
public enum ColorSpace{Uninitialized=-1,Gamma,Linear}
public enum LightShadows{None,Hard,Soft} public enum LightRenderMode{Auto,ForcePixel,ForceVertex}
public class Texture3D:Texture{ public Texture3D(int w,int h,int d,TextureFormat f,bool m){} public TextureWrapMode wrapMode; public FilterMode filterMode; public void SetPixels(Color[] c){} public void Apply(){} public int depth; public TextureFormat format; public Color[] GetPixels()=>null; }
public class BoxCollider:Collider{ public Vector3 size, center; }
public class Cubemap:Texture{ public Cubemap(int w,TextureFormat f,bool m){} public TextureFormat format; public int mipmapCount; }
public class QualitySettings{ public static int pixelLightCount, antiAliasing; public static string[] names; public static ShadowQuality shadows; public static int GetQualityLevel()=>0; } public enum ShadowQuality{Disable,HardOnly,All}
public class DynamicGI{ public static void UpdateEnvironment(){} }
}
namespace UnityEngine { public static class JsonUtility { public static T FromJson<T>(string s)=>default(T); } }
namespace UnityEditor { public class AssetPostprocessor{ public string assetPath; public AssetImporter assetImporter; } }
// 2026-12-13 v10: 通り道の確認で、手前の飾りの奥まで全部の当たりを見る
namespace UnityEngine { public partial struct RaycastHit{ public float distance; public Vector3 point; } public partial class Physics{ public static RaycastHit[] RaycastAll(Vector3 o,Vector3 d,float m)=>null; } }
// 2026-12-13 v11: 短い試し(SpaceHotelDiag.cs)
namespace UnityEngine { public struct Ray{ public Ray(Vector3 o,Vector3 d){} } public struct Color32{ public byte r,g,b,a; public static implicit operator Color(Color32 c)=>default(Color); } public static partial class ImageConversion{ public static bool LoadImage(Texture2D t,byte[] d)=>true; } public partial class Physics{ public static RaycastHit[] RaycastAll(Ray r,float m)=>null; } public class Color2{} }
namespace UnityEngine.Profiling { public class Profiler{ public static long GetRuntimeMemorySizeLong(UnityEngine.Object o)=>0; } }
namespace UnityEngine { public partial class StubExtra{ } }
// 2026-12-13 v12
namespace UnityEngine { public partial class StubExtra{} }
// v14: Unity を開いたまま試しを始める所(SpaceHotelTrigger)
namespace UnityEditor { public class InitializeOnLoadAttribute:System.Attribute{} public static class EditorApplication{ public delegate void CallbackFunction(); public static CallbackFunction update; public static double timeSinceStartup; public static bool isCompiling, isUpdating; public static void Exit(int c){} } }
namespace UnityEngine { public static class SystemInfo{ public static string graphicsDeviceName, graphicsDeviceVersion; public static int processorCount; public static UnityEngine.Rendering.GraphicsDeviceType graphicsDeviceType; } }
namespace UnityEngine { public static class Application{ public static bool isBatchMode; public static string unityVersion; } }
// v28: 映り込みの設定を書く(型は Unity の本当の名前空間に置く。ScriptReference で確かめた)
namespace UnityEngine { public enum RenderingPath{UsePlayerSettings=-1,VertexLit=0,Forward=1,DeferredLighting=2,DeferredShading=3} public class Graphics{ public static UnityEngine.Rendering.GraphicsTier activeTier; public static void Blit(Texture s, RenderTexture d, Material m, int pass){} } }
namespace UnityEngine.Rendering { public enum GraphicsTier{Tier1=0,Tier2=1,Tier3=2} public enum GraphicsDeviceType{OpenGLCore=17,Vulkan=21,Null=4} }
namespace UnityEditor { public enum BuildTargetGroup{Unknown=0,Standalone=1} }
namespace UnityEditor.Rendering { public struct TierSettings{ public bool reflectionProbeBoxProjection, reflectionProbeBlending; } public static class EditorGraphicsSettings{ public static TierSettings GetTierSettings(UnityEditor.BuildTargetGroup g, UnityEngine.Rendering.GraphicsTier t)=>default(TierSettings); } }

// 2026-12-13 動く物(天球儀)の AnimationClip・Animator と、確認で使う関数
namespace UnityEngine {
 public partial struct Quaternion{ public float x,y,z,w; public Quaternion(float x,float y,float z,float w){this.x=x;this.y=y;this.z=z;this.w=w;} public static float Angle(Quaternion a,Quaternion b)=>0; }
 public partial struct Keyframe{ public Keyframe(float t,float v,float i,float o){} }
 public partial class AnimationClip{ public string name; public float length; public void EnsureQuaternionContinuity(){} public void SampleAnimation(GameObject g,float t){} }
 public enum AnimatorCullingMode{AlwaysAnimate,CullUpdateTransforms,CullCompletely}
 public partial class Animator{ public AnimatorCullingMode cullingMode; public void Rebind(){} public void Update(float dt){} }
 public partial class RuntimeAnimatorController{ public AnimationClip[] animationClips; }
 public partial class Transform{ public void LookAt(Vector3 p){} }
}
namespace UnityEditor { public partial class AnimationClipSettings{ public float stopTime; } }
// AnimatorController.CreateAnimatorControllerAtPathWithClip は UnityStubs.cs にある
// 2026-12-15 [色] cluster に上げる前の確かめ(tools/ci/SpaceHotelCluster.cs。名前空間は ScriptReference の EditorSceneManager.NewScene のとおり)
namespace UnityEditor.SceneManagement { public enum NewSceneSetup{EmptyScene=0,DefaultGameObjects=1} public enum NewSceneMode{Single=0,Additive=1} }
// 2026-12-15 [色] cluster に上げる(tools/ci/SpaceHotelClusterUpload.cs。BuildTarget は UnityEditor。値は ScriptReference の BuildTarget)
namespace UnityEditor { public enum BuildTarget{StandaloneOSX=2,StandaloneWindows=5,iOS=9,Android=13,StandaloneLinux64=24} }
// 2026-12-15 [色] BGM(SpaceHotelBuilder.BuildAudio、指示 20261215081600066)。名前空間は ScriptReference の AudioSource・AudioClipLoadType(UnityEngine)、AudioImporter・AudioImporterSampleSettings(UnityEditor)
namespace UnityEngine { public class AudioClip:Object{ public float length; } public class AudioSource:Behaviour{ public AudioClip clip; public bool loop, playOnAwake; public float spatialBlend, volume; } public enum AudioClipLoadType{DecompressOnLoad=0,CompressedInMemory=1,Streaming=2} }
namespace UnityEditor { public struct AudioImporterSampleSettings{ public UnityEngine.AudioClipLoadType loadType; } public class AudioImporter:AssetImporter{ public AudioImporterSampleSettings defaultSampleSettings; } }
// 2026-12-15 [2F〜7F] 座れる椅子(BuildSeats)で使う物
namespace UnityEditor { public partial class SerializedProperty{ public UnityEngine.Object objectReferenceValue; public string stringValue; public ulong ulongValue; } public class SerializedObject{ public SerializedObject(UnityEngine.Object o){} public SerializedProperty FindProperty(string n)=>null; public bool ApplyModifiedPropertiesWithoutUndo()=>true; } }
namespace UnityEngine { public partial class Transform{ public Vector3 InverseTransformPoint(Vector3 p)=>p; } }
// 2026-12-15 [色] 海の生き物を骨で動かす(BuildAnim の群れの Animator・BuildMeshes の SkinnedMeshRenderer)で使う物
namespace UnityEngine { public partial class Transform{ public Matrix4x4 worldToLocalMatrix; } public struct BoneWeight{ public int boneIndex0; public float weight0; } public partial class Mesh{ public Bounds bounds; public BoneWeight[] boneWeights; public Matrix4x4[] bindposes; } public enum SkinQuality{Auto=0,Bone1=1,Bone2=2,Bone4=4} public class SkinnedMeshRenderer:Renderer{ public Mesh sharedMesh; public Transform[] bones; public Transform rootBone; public SkinQuality quality; public bool updateWhenOffscreen; public Bounds localBounds; } public partial struct Bounds{ public void Expand(float a){} } }
namespace UnityEditor { public partial class AnimationUtility{ public static string CalculateTransformPath(UnityEngine.Transform t,UnityEngine.Transform r)=>null; public static EditorCurveBinding[] GetCurveBindings(UnityEngine.AnimationClip c)=>null; } public struct EditorCurveBinding{ public string path, propertyName; public System.Type type; public static EditorCurveBinding FloatCurve(string p,System.Type t,string n)=>default(EditorCurveBinding); } }
namespace UnityEditor.Animations { public partial class AnimatorController{ public static AnimatorController CreateAnimatorControllerAtPath(string p)=>null; public void AddLayer(AnimatorControllerLayer l){} } public partial class AnimatorControllerLayer{ public string name; public float defaultWeight; } public partial class AnimatorStateMachine:UnityEngine.Object{ public AnimatorState AddState(string n)=>null; } public partial class AnimatorState{ public UnityEngine.Motion motion; } }
// 2026-12-15 [色] cluster のカメラの描く範囲(WorldRuntimeSetting)と、物の数の実測(SpaceHotelCluster.Stats)で使う物
namespace UnityEngine { public partial class Mesh{ public int subMeshCount; public uint GetIndexCount(int i)=>0; } }
namespace UnityEditor { public partial class SerializedProperty{ public bool boolValue; public float floatValue; } }
// 2026-12-15 [道具] 場所ごとの重さ(SpaceHotelFloors.Measure、指示 20261215125900089)。名前空間は ScriptReference の UnityEngine.GeometryUtility・UnityEngine.Rendering.ShaderTagId・UnityEditor.Editor
namespace UnityEngine { public struct Plane { } public static class GeometryUtility { public static Plane[] CalculateFrustumPlanes(Camera c)=>null; public static bool TestPlanesAABB(Plane[] p, Bounds b)=>false; } public partial class Shader { public int passCount; public UnityEngine.Rendering.ShaderTagId FindPassTagValue(int i, UnityEngine.Rendering.ShaderTagId t)=>default; } }
namespace UnityEngine.Rendering { public struct ShaderTagId { public ShaderTagId(string n){ name = n; } public string name; } }
namespace UnityEditor { public class Editor : UnityEngine.ScriptableObject { } }

namespace UnityEngine { public partial struct Bounds { public Vector3 extents; } public partial class Material { public void CopyPropertiesFromMaterial(Material m){} } }

namespace UnityEngine { public partial class Material { public Vector4 GetVector(string n)=>default(Vector4); } }
// 2026-12-15 [2F〜7F] エレベーターのボタン(InteractItemTrigger の triggers 配列を書く)。UnityEditor.SerializedProperty
namespace UnityEditor { public partial class SerializedProperty{ public int intValue; public int arraySize; public SerializedProperty GetArrayElementAtIndex(int i)=>null; public SerializedProperty FindPropertyRelative(string n)=>null; } }
// 2026-12-20 指示 20261220120400116: 描く回数の内訳(一番上の親ごと)。Transform.root は ScriptReference の UnityEngine.Transform
namespace UnityEngine { public partial class Transform{ public Transform root => this; } }
// 2026-12-20 指示 20261220120400116: 色だけ違う材質をまとめる(Builder.ColMergeMat)。Material(Material) は ScriptReference の UnityEngine.Material の写しの作り方
namespace UnityEngine { public partial class Material { public Material(Material source) : this((Shader)null) {} } }
// 2026-12-20 指示 20261220132600127: 上げる前の動きの確かめ(SpaceHotelCluster.PlayCheck)。Unity 6 の形(ScriptReference の Physics.RaycastAll・Physics.OverlapCapsule・Object.FindObjectsByType(Type, FindObjectsSortMode))
namespace UnityEngine { public enum QueryTriggerInteraction{UseGlobal,Ignore,Collide} public partial class Transform{ public bool IsChildOf(Transform p)=>false; } public partial class Physics{ public static RaycastHit[] RaycastAll(Vector3 o,Vector3 d,float m,int l,QueryTriggerInteraction q)=>null; public static Collider[] OverlapCapsule(Vector3 a,Vector3 b,float r,int l,QueryTriggerInteraction q)=>null; } }
// 2026-12-20 指示 20261220150500133: 送る先・受け手の列挙の名前を報告に出す(SerializedProperty.enumNames・enumValueIndex)
namespace UnityEditor { public partial class SerializedProperty{ public string[] enumNames, enumDisplayNames; public int enumValueIndex; } }
// 2026-12-20 指示 20261220150500133: 降りる所を動かす・クリックの線を4つの向きから(Transform.right)
namespace UnityEngine { public partial class Transform{ public Vector3 right; } }
// 2026-12-21 同じ形のモデルを置き場所ごとに描く(Builder の InstTRS・PlaceInstances)。Unity の本当の名前空間は UnityEngine(ScriptReference の Matrix4x4・Vector4・Material)
namespace UnityEngine { public partial struct Matrix4x4 { public Vector4 GetColumn(int i)=>default(Vector4); public static Matrix4x4 Scale(Vector3 v)=>default(Matrix4x4); public static Matrix4x4 TRS(Vector3 p,Quaternion q,Vector3 s)=>default(Matrix4x4); } public partial struct Vector4 { public static implicit operator Vector3(Vector4 v)=>default(Vector3); } public partial class Material { public bool enableInstancing; } public partial struct Quaternion { public static Quaternion identity; } public partial class Object { public int GetInstanceID()=>0; } }
// 2026-12-22 軽量化 X: 絵の束(Texture2DArray)
namespace UnityEngine { public partial class Texture2DArray : Texture { public Texture2DArray(int w, int h, int d, TextureFormat f, bool mip, bool linear) {} public string name; public TextureWrapMode wrapModeU, wrapModeV; public FilterMode filterMode; public int anisoLevel; public void SetPixels32(Color32[] c, int slice, int mip) {} public void Apply(bool mip, bool nolonger) {} } }
// 2026-12-22 軽量化 O: 壁の向こうを描かない(オクルージョンカリング)の焼き込み
namespace UnityEditor { public static class StaticOcclusionCulling { public static float smallestOccluder, smallestHole, backfaceThreshold; public static bool Compute() => true; } }
// 2026-12-22 軽量化の試し D・R: 遠くで消す・粗い形(LODGroup)
namespace UnityEngine { public struct LOD { public LOD(float h, Renderer[] r) {} } public class LODGroup : Component { public void SetLODs(LOD[] l) {} public void RecalculateBounds() {} } public struct Vector3Int { public Vector3Int(int x, int y, int z) {} } public partial class Mesh { public Vector3[] normals; public Color[] colors; public void GetUVs(int ch, System.Collections.Generic.List<Vector4> u) {} } }
// 2026-12-22 SetPass の数え(ProfilerRecorder)
namespace Unity.Profiling { public enum ProfilerCategoryEnum { } public struct ProfilerCategory { public static ProfilerCategory Render; } public struct ProfilerRecorder : System.IDisposable { public static ProfilerRecorder StartNew(ProfilerCategory c, string n) => default(ProfilerRecorder); public bool Valid; public long CurrentValue; public long LastValue; public void Dispose() {} } }
// 2026-12-22 SetPass の試しのプレイヤー(SpaceHotelProbe)
namespace UnityEditor { public enum BuildOptions { None = 0 } public struct BuildPlayerOptions { public string[] scenes; public string locationPathName; public BuildTarget target; public BuildOptions options; public string[] extraScriptingDefines; } public static class BuildPipeline { public static UnityEditor.Build.Reporting.BuildReport BuildPlayer(BuildPlayerOptions o) => null; } }
namespace UnityEditor.Build.Reporting { public enum BuildResult { Unknown, Succeeded, Failed, Cancelled } public struct BuildSummary { public BuildResult result; public int totalErrors; } public struct BuildStepMessage { public UnityEngine.LogType type; public string content; } public struct BuildStep { public BuildStepMessage[] messages; } public class BuildReport { public BuildSummary summary; public BuildStep[] steps; } }
namespace UnityEngine { public enum LogType { Error = 0, Assert = 1, Warning = 2, Log = 3, Exception = 4 } }

// 2026-12-23 [道具] 指示 20261223071400230: 仕上げの総点検(SpaceHotelInspect)が使う当たり判定の問い合わせ(UnityEngine.Physics、ScriptReference の形)
namespace UnityEngine { public partial class Physics { public static bool CheckBox(Vector3 c, Vector3 h, Quaternion r, int m, QueryTriggerInteraction q) => false; public static Collider[] OverlapBox(Vector3 c, Vector3 h, Quaternion r, int m, QueryTriggerInteraction q) => new Collider[0]; public static bool Linecast(Vector3 a, Vector3 b, int m, QueryTriggerInteraction q) => false; public static bool Raycast(Vector3 o, Vector3 d, out RaycastHit h, float max, int m, QueryTriggerInteraction q) { h = default(RaycastHit); return false; } public static bool Raycast(Vector3 o, Vector3 d, float max, int m, QueryTriggerInteraction q) => false; public static bool CheckSphere(Vector3 p, float r, int m, QueryTriggerInteraction q) => false; public static Collider[] OverlapSphere(Vector3 p, float r, int m, QueryTriggerInteraction q) => new Collider[0]; } }
namespace UnityEngine { public partial struct Bounds { public Bounds(Vector3 c, Vector3 s) : this() { center = c; size = s; extents = s; } } }
namespace UnityEngine { public partial struct Bounds { public void Encapsulate(Vector3 p){} } }
// 2026-12-23 [2F〜7F] 総点検の扉: 組み立てた動きの曲線の値を読む(UnityEditor.AnimationUtility.GetEditorCurve・EditorCurveBinding.FloatCurve)
namespace UnityEditor { public partial class AnimationUtility{ public static UnityEngine.AnimationCurve GetEditorCurve(UnityEngine.AnimationClip c,EditorCurveBinding b)=>null; } }
