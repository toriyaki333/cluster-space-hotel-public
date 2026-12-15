// 見本の MeshBasicMaterial / LineBasicMaterial(光を受けない色)。色×模様×頂点色、透明・加算・霧も見本と同じ
Shader "SpaceHotel/Basic" {
 Properties {
  _Color ("color", Color) = (1,1,1,1)
  _MainTex ("map", 2D) = "white" {}
  _AlphaTex ("alphaMap", 2D) = "white" {}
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
   #include "UnityCG.cginc"
   sampler2D _MainTex; float4 _MainTex_ST; sampler2D _AlphaTex; float4 _AlphaTex_ST; float4 _Color; float _Cutoff; float _Fog;
   struct appdata { float4 vertex:POSITION; float2 uv:TEXCOORD0; float4 color:COLOR; };
   struct v2f { float4 pos:SV_POSITION; float2 uv:TEXCOORD0; float2 uva:TEXCOORD1; float4 color:COLOR; UNITY_FOG_COORDS(2) };
   v2f vert(appdata v) { v2f o; o.pos=UnityObjectToClipPos(v.vertex); o.uv=TRANSFORM_TEX(v.uv,_MainTex); o.uva=TRANSFORM_TEX(v.uv,_AlphaTex); o.color=v.color; UNITY_TRANSFER_FOG(o,o.pos); return o; }
   float4 frag(v2f i) : SV_Target {
     float4 c=_Color*tex2D(_MainTex,i.uv)*i.color; c.a*=tex2D(_AlphaTex,i.uva).g;
     clip(c.a-_Cutoff);
     if (_Fog > .5 && _WorldSpaceCameraPos.y < 11) { UNITY_APPLY_FOG(i.fogCoord,c); }   /* 霧は 1F のカメラだけ(見本 script.js 1687 行) */
     return c;
   }
   ENDCG
  }
 }
}
