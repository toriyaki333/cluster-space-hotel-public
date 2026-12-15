// 見本の「外の白い壁」用の光(script.js の exterior: whiter surfaces の式をそのまま)。太陽の光と下からの惑星の照り返し
Shader "SpaceHotel/ExtLit" {
 Properties {
  _Color ("color", Color) = (1,1,1,1)
  _MainTex ("map", 2D) = "white" {}
  _EmissionColor ("emissive", Color) = (0,0,0,1)
  _EmisTex ("emissiveMap", 2D) = "white" {}
  _Metallic ("metalness", Float) = 0
  _EnvI ("envMapIntensity", Float) = 1
  _Cutoff ("alphaTest", Float) = 0
  [Enum(UnityEngine.Rendering.BlendMode)] _Src ("src", Float) = 1
  [Enum(UnityEngine.Rendering.BlendMode)] _Dst ("dst", Float) = 0
  _ZW ("zwrite", Float) = 1
 }
 SubShader {
  Tags { "RenderType"="Opaque" }
  Pass {
   Blend [_Src] [_Dst]
   ZWrite [_ZW]
   CGPROGRAM
   #pragma vertex vert
   #pragma fragment frag
   #pragma multi_compile_fog
   #include "UnityCG.cginc"
   sampler2D _MainTex; float4 _MainTex_ST; sampler2D _EmisTex; float4 _EmisTex_ST;
   float4 _Color, _EmissionColor; float _Metallic, _EnvI, _Cutoff;
   struct appdata { float4 vertex:POSITION; float3 normal:NORMAL; float2 uv:TEXCOORD0; float4 color:COLOR; };
   struct v2f { float4 pos:SV_POSITION; float2 uv:TEXCOORD0; float2 uve:TEXCOORD1; float3 n:TEXCOORD2; float3 w:TEXCOORD3; float4 color:COLOR; UNITY_FOG_COORDS(4) };
   v2f vert(appdata v) { v2f o; o.pos=UnityObjectToClipPos(v.vertex); o.uv=TRANSFORM_TEX(v.uv,_MainTex); o.uve=TRANSFORM_TEX(v.uv,_EmisTex);
     o.n=UnityObjectToWorldNormal(v.normal); o.w=mul(unity_ObjectToWorld,v.vertex).xyz; o.color=v.color; UNITY_TRANSFER_FOG(o,o.pos); return o; }
   float4 frag(v2f i) : SV_Target {
     float4 dc=_Color*tex2D(_MainTex,i.uv)*i.color; clip(dc.a-_Cutoff);
     float3 n=normalize(i.n); float3 V=normalize(_WorldSpaceCameraPos-i.w);
     // 見本の光(三.js の座標の z を反転): 太陽 SUN、key=(-.35,.75,.55)、照り返し=(0,-.6,.8)
     float3 SUN=normalize(float3(1,.18,-.15)), kd=normalize(float3(-.35,.75,-.55)), pd=normalize(float3(0,-.6,-.8));
     float3 lit=_EmissionColor.rgb*tex2D(_EmisTex,i.uve).rgb + dc.rgb*(1-_Metallic)*(1.1*max(dot(n,SUN),0)/3.14159 + ShadeSH9(float4(n,1))*_EnvI);
     float key=max(dot(n,kd),0), bounce=max(dot(n,pd),0), up=.5+.5*n.y, rim=pow(1-max(dot(n,V),0),3);
     float3 c=lit*.6+dc.rgb*(key*float3(.38,.37,.36)+bounce*float3(.06,.1,.18)+lerp(float3(.1,.11,.15),float3(.2,.21,.26),up))+rim*float3(.06,.08,.14);
     c*=float3(.82,.98,1.08); c=lerp(c,float3(.3,.58,.72),.34);
     float4 o=float4(c,dc.a); if (_WorldSpaceCameraPos.y < 11) { UNITY_APPLY_FOG(i.fogCoord,o); }   /* 霧は 1F のカメラだけ(見本 script.js 1687 行) */ return o;
   }
   ENDCG
  }
 }
}
