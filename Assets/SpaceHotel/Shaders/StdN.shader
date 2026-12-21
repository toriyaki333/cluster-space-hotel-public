// 見本の MeshStandardMaterial(不透明)で、凹凸の絵・粗さの絵・金属の絵がある物(2026-12-20 指示 20261220185500154、Poly Haven のモデル)。中身は Std と同じで SH_NMAP の所だけ足す。色×模様、金属・つや、発光、映り込みの強さ(envMapIntensity)は見本の値
Shader "SpaceHotel/StdN" {
 Properties {
  _Color ("color", Color) = (1,1,1,1)
  [Enum(UnityEngine.Rendering.CullMode)] _Cull ("cull", Float) = 2
  _MainTex ("map", 2D) = "white" {}
  _EmissionColor ("emissive", Color) = (0,0,0,1)
  _EmisTex ("emissiveMap", 2D) = "white" {}
  _AlphaTex ("alphaMap", 2D) = "white" {}
  _BumpMap ("normalMap", 2D) = "bump" {}
  _RoughTex ("roughnessMap (G)", 2D) = "white" {}
  _MetalTex ("metalnessMap (B)", 2D) = "white" {}
  _BumpScale ("normalScale xy, has map z", Vector) = (1,1,0,0)
  _Metallic ("metalness", Float) = 0
  _Glossiness ("1-roughness", Float) = .5
  _EnvI ("envMapIntensity", Float) = 1
  _Cutoff ("alphaTest", Float) = 0
  _Falloff ("three falloff", Float) = 0
  _Frs ("rim alpha+glow (onBeforeCompile)", Float) = 0
  _LiqE ("self glow x color (onBeforeCompile)", Float) = 0
  _SLP0 ("fold light 0 pos+range", Vector) = (0,0,0,0)
  _SLC0 ("fold light 0 color", Vector) = (0,0,0,0)
  _SLP1 ("fold light 1 pos+range", Vector) = (0,0,0,0)
  _SLC1 ("fold light 1 color", Vector) = (0,0,0,0)
  _SLP2 ("fold light 2 pos+range", Vector) = (0,0,0,0)
  _SLC2 ("fold light 2 color", Vector) = (0,0,0,0)
  _SLP3 ("fold light 3 pos+range", Vector) = (0,0,0,0)
  _SLC3 ("fold light 3 color", Vector) = (0,0,0,0)
  _SLP4 ("fold light 4 pos+range", Vector) = (0,0,0,0)
  _SLC4 ("fold light 4 color", Vector) = (0,0,0,0)
  _SLP5 ("fold light 5 pos+range", Vector) = (0,0,0,0)
  _SLC5 ("fold light 5 color", Vector) = (0,0,0,0)
  _SLP6 ("fold light 6 pos+range", Vector) = (0,0,0,0)
  _SLC6 ("fold light 6 color", Vector) = (0,0,0,0)
  _SLP7 ("fold light 7 pos+range", Vector) = (0,0,0,0)
  _SLC7 ("fold light 7 color", Vector) = (0,0,0,0)
  _SLP8 ("fold light 8 pos+range", Vector) = (0,0,0,0)
  _SLC8 ("fold light 8 color", Vector) = (0,0,0,0)
  _SLP9 ("fold light 9 pos+range", Vector) = (0,0,0,0)
  _SLC9 ("fold light 9 color", Vector) = (0,0,0,0)
  _SLP10 ("fold light 10 pos+range", Vector) = (0,0,0,0)
  _SLC10 ("fold light 10 color", Vector) = (0,0,0,0)
  _SLP11 ("fold light 11 pos+range", Vector) = (0,0,0,0)
  _SLC11 ("fold light 11 color", Vector) = (0,0,0,0)
  _SLP12 ("fold light 12 pos+range", Vector) = (0,0,0,0)
  _SLC12 ("fold light 12 color", Vector) = (0,0,0,0)
  _SLP13 ("fold light 13 pos+range", Vector) = (0,0,0,0)
  _SLC13 ("fold light 13 color", Vector) = (0,0,0,0)
  _SLP14 ("fold light 14 pos+range", Vector) = (0,0,0,0)
  _SLC14 ("fold light 14 color", Vector) = (0,0,0,0)
  _SLP15 ("fold light 15 pos+range", Vector) = (0,0,0,0)
  _SLC15 ("fold light 15 color", Vector) = (0,0,0,0)
  _SLP16 ("fold light 16 pos+range", Vector) = (0,0,0,0)
  _SLC16 ("fold light 16 color", Vector) = (0,0,0,0)
  _SLP17 ("fold light 17 pos+range", Vector) = (0,0,0,0)
  _SLC17 ("fold light 17 color", Vector) = (0,0,0,0)
  _SLP18 ("fold light 18 pos+range", Vector) = (0,0,0,0)
  _SLC18 ("fold light 18 color", Vector) = (0,0,0,0)
  _SLP19 ("fold light 19 pos+range", Vector) = (0,0,0,0)
  _SLC19 ("fold light 19 color", Vector) = (0,0,0,0)
  _SLP20 ("fold light 20 pos+range", Vector) = (0,0,0,0)
  _SLC20 ("fold light 20 color", Vector) = (0,0,0,0)
  _SLP21 ("fold light 21 pos+range", Vector) = (0,0,0,0)
  _SLC21 ("fold light 21 color", Vector) = (0,0,0,0)
  _SLP22 ("fold light 22 pos+range", Vector) = (0,0,0,0)
  _SLC22 ("fold light 22 color", Vector) = (0,0,0,0)
  _SLP23 ("fold light 23 pos+range", Vector) = (0,0,0,0)
  _SLC23 ("fold light 23 color", Vector) = (0,0,0,0)
  _SLP24 ("fold light 24 pos+range", Vector) = (0,0,0,0)
  _SLC24 ("fold light 24 color", Vector) = (0,0,0,0)
  _SLP25 ("fold light 25 pos+range", Vector) = (0,0,0,0)
  _SLC25 ("fold light 25 color", Vector) = (0,0,0,0)
  _SLP26 ("fold light 26 pos+range", Vector) = (0,0,0,0)
  _SLC26 ("fold light 26 color", Vector) = (0,0,0,0)
  _SLP27 ("fold light 27 pos+range", Vector) = (0,0,0,0)
  _SLC27 ("fold light 27 color", Vector) = (0,0,0,0)
  _SLP28 ("fold light 28 pos+range", Vector) = (0,0,0,0)
  _SLC28 ("fold light 28 color", Vector) = (0,0,0,0)
  _SLP29 ("fold light 29 pos+range", Vector) = (0,0,0,0)
  _SLC29 ("fold light 29 color", Vector) = (0,0,0,0)
  _SLP30 ("fold light 30 pos+range", Vector) = (0,0,0,0)
  _SLC30 ("fold light 30 color", Vector) = (0,0,0,0)
  _SLP31 ("fold light 31 pos+range", Vector) = (0,0,0,0)
  _SLC31 ("fold light 31 color", Vector) = (0,0,0,0)
 }
 SubShader {
  Tags { "RenderType"="Opaque" }
  Cull [_Cull]   // 両面の材質は 0(Builder の CullOffN)
  CGPROGRAM
  #pragma surface surf SH finalcolor:SHFog nofog
  #pragma multi_compile_fog   // 霧は SHFog(SpaceHotelStd.cginc)でカメラの高さを見て足す
  #pragma target 3.5
  #include "UnityPBSLighting.cginc"
  #define SH_NMAP
  #include "SpaceHotelStd.cginc"
  ENDCG
 }
 FallBack "Diffuse"
}
