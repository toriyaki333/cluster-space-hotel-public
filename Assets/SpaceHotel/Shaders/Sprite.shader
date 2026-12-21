// 見本の Sprite(いつもこちらを向く板。光のにじみ・星座の光など)。見本の sprite の式と同じく、目の前の空間で広げて回す
// 2026-12-22 指示 20261222081800195(軽量化): 頂点の色を掛ける。Builder が色だけ違う板を1つにまとめた時、材質の色は頂点に入る(まとめない板は頂点の色が白で前と同じ)
Shader "SpaceHotel/Sprite" {
 Properties {
  _Color ("color", Color) = (1,1,1,1)
  _MainTex ("map", 2D) = "white" {}
  _Rot ("rotation", Float) = 0
  _Att ("sizeAttenuation", Float) = 1
  [Enum(UnityEngine.Rendering.BlendMode)] _Src ("src", Float) = 5
  [Enum(UnityEngine.Rendering.BlendMode)] _Dst ("dst", Float) = 1
  _ZW ("zwrite", Float) = 0
 }
 SubShader {
  Tags { "RenderType"="Transparent" "Queue"="Transparent" "IgnoreProjector"="True" }
  Pass {
   Blend [_Src] [_Dst]
   ZWrite [_ZW]
   Cull Off
   CGPROGRAM
   #pragma vertex vert
   #pragma fragment frag
   #pragma multi_compile_fog
   #include "UnityCG.cginc"
   sampler2D _MainTex; float4 _MainTex_ST; float4 _Color; float _Rot, _Att;
   struct appdata { float4 vertex:POSITION; float2 uv:TEXCOORD0; float2 ofs:TEXCOORD1; float4 color:COLOR; };
   struct v2f { float4 pos:SV_POSITION; float2 uv:TEXCOORD0; float4 color:COLOR; UNITY_FOG_COORDS(1) };
   v2f vert(appdata v) { v2f o; float3 vp=UnityObjectToViewPos(v.vertex.xyz); float2 a=v.ofs; if(_Att<.5) a*=-vp.z;
     float cs=cos(_Rot), sn=sin(_Rot); vp.xy+=float2(cs*a.x-sn*a.y, sn*a.x+cs*a.y);
     o.pos=mul(UNITY_MATRIX_P,float4(vp,1)); o.uv=TRANSFORM_TEX(v.uv,_MainTex); o.color=v.color; UNITY_TRANSFER_FOG(o,o.pos); return o; }
   float4 frag(v2f i) : SV_Target { float4 c=_Color*tex2D(_MainTex,i.uv)*i.color;   /* 2026-12-22 00195: 色だけ違う板をまとめた時の色(まとめない板は白) */ if (_WorldSpaceCameraPos.y < 11) { UNITY_APPLY_FOG(i.fogCoord,c); }   /* 霧は 1F のカメラだけ(見本 script.js 1687 行) */ return c; }
   ENDCG
  }
 }
}
