// 2026-12-22 指示 20261222120100199(軽量化 X): Basic と同じで、模様だけ絵の束(Texture2DArray)から頂点の何枚目か(TEXCOORD4.x)で読む。
//   絵だけ違う材質を1つの形にまとめる時に Builder が使う。資料: https://docs.unity.com/ko-kr/engine/6000.7/manual/materials-and-shaders/textures/class-texture2darray/use-in-shader
// 2026-12-15 [2F〜7F] 指示 20261215121400071: 見本で offset が毎こま進む画像(看板の文字・矢印、script.js 1685 行)は _MainTexScroll で時間でずらす(見本の offset += dt*速さ と同じ。frac は長い時間でも細かさを保つため)。
//   書き出した offset は見本の時刻 10 秒の姿なので、ずらすのは (時刻 − 10)。比べの時は Diag・Floors が _SHFixT=10 にして 0 になる(gen_shaders.py の _SHFixT と同じ)
// 見本の MeshBasicMaterial / LineBasicMaterial(光を受けない色)。色×模様×頂点色、透明・加算・霧も見本と同じ
Shader "SpaceHotel/BasicArr" {
 Properties {
  _Color ("color", Color) = (1,1,1,1)
  _MainTex ("map (繰り返し・ずらしの値だけ使う)", 2D) = "white" {}
  _MainArr ("map array", 2DArray) = "" {}
  _AlphaTex ("alphaMap", 2D) = "white" {}
  _MainTexScroll ("mapScroll", Vector) = (0,0,0,0)
  _AlphaTexScroll ("alphaScroll", Vector) = (0,0,0,0)
  _Cutoff ("alphaTest", Float) = 0
  [Enum(UnityEngine.Rendering.BlendMode)] _Src ("src", Float) = 1
  [Enum(UnityEngine.Rendering.BlendMode)] _Dst ("dst", Float) = 0
  [Enum(UnityEngine.Rendering.CullMode)] _Cull ("cull", Float) = 2
  _ZW ("zwrite", Float) = 1
  _Fog ("fog", Float) = 1   // 見本の fog:false の材質は 0(流れ星だけ、script.js 1269 行)
 }
 SubShader {
  Tags { "RenderType"="Opaque" "IgnoreProjector"="True" }
  Pass {
   Blend [_Src] [_Dst]
   ZWrite [_ZW]
   Cull [_Cull]
   CGPROGRAM
   #pragma vertex vert
   #pragma fragment frag
   #pragma multi_compile_fog
   #pragma require 2darray
   #include "UnityCG.cginc"
   UNITY_DECLARE_TEX2DARRAY(_MainArr); float4 _MainTex_ST; sampler2D _AlphaTex; float4 _AlphaTex_ST; float4 _Color; float _Cutoff; float _Fog; float4 _MainTexScroll, _AlphaTexScroll; float _SHFixT;
   struct appdata { float4 vertex:POSITION; float2 uv:TEXCOORD0; float2 sl:TEXCOORD4; float4 color:COLOR; };
   struct v2f { float4 pos:SV_POSITION; float2 uv:TEXCOORD0; float2 uva:TEXCOORD1; float4 color:COLOR; float sl:TEXCOORD3; UNITY_FOG_COORDS(2) };
   v2f vert(appdata v) { v2f o; o.pos=UnityObjectToClipPos(v.vertex); float st=(_SHFixT>0?_SHFixT:_Time.y)-10; o.uv=TRANSFORM_TEX(v.uv,_MainTex)+frac(_MainTexScroll.xy*st); o.uva=TRANSFORM_TEX(v.uv,_AlphaTex)+frac(_AlphaTexScroll.xy*st); o.color=v.color; o.sl=v.sl.x; UNITY_TRANSFER_FOG(o,o.pos); return o; }
   float4 frag(v2f i) : SV_Target {
     float4 c=_Color*UNITY_SAMPLE_TEX2DARRAY(_MainArr,float3(i.uv,i.sl))*i.color; c.a*=tex2D(_AlphaTex,i.uva).g;
     clip(c.a-_Cutoff);
     if (_Fog > .5 && _WorldSpaceCameraPos.y < 11) { UNITY_APPLY_FOG(i.fogCoord,c); }   /* 霧は 1F のカメラだけ(見本 script.js 1687 行) */
     return c;
   }
   ENDCG
  }
 }
}
