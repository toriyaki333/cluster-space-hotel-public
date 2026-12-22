// 見本の PointsMaterial(点の粒)。手で書いたシェーダー(G* と違い生成物ではない)。
// 2026-12-13 v10: TRANSFORM_TEX はマクロで「引数.xy」に広がるため、式をそのまま渡すと「.5.xy」になって v9 でエラーだった。先に変数に入れて渡す。
// 点1つを四角2枚にして、見本と同じ画面上の大きさ(size×画面の高さ/2÷奥行き)に広げる
Shader "SpaceHotel/Points" {
 Properties {
  _Color ("color", Color) = (1,1,1,1)
  _MainTex ("map", 2D) = "white" {}
  _Size ("size", Float) = 1
  _Att ("sizeAttenuation", Float) = 1
  [Enum(UnityEngine.Rendering.BlendMode)] _Src ("src", Float) = 5
  [Enum(UnityEngine.Rendering.BlendMode)] _Dst ("dst", Float) = 1
  _ZW ("zwrite", Float) = 0
  _PSZ ("size per vertex", Float) = 0   // 2026-12-22 軽量化 Q: 1 の時は大きさを頂点(TEXCOORD0.x)から読む(大きさ・色だけ違う点の材質を1つにまとめた形)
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
   sampler2D _MainTex; float4 _MainTex_ST; float4 _Color; float _Size, _Att, _PSZ;
   struct appdata { float4 vertex:POSITION; float2 sz:TEXCOORD0; float2 corner:TEXCOORD1; float4 color:COLOR; };
   struct v2f { float4 pos:SV_POSITION; float2 uv:TEXCOORD0; float4 color:COLOR; UNITY_FOG_COORDS(1) };
   v2f vert(appdata v) { v2f o; float4 p=UnityObjectToClipPos(v.vertex); float depth=-UnityObjectToViewPos(v.vertex.xyz).z;
     float size=_PSZ>.5 ? v.sz.x : _Size; float px=_Att>.5 ? size*_ScreenParams.y*.5/max(depth,1e-4) : size;
     p.xy+=v.corner*px/_ScreenParams.xy*p.w; o.pos=p; float2 cuv=v.corner*.5+.5; o.uv=TRANSFORM_TEX(cuv,_MainTex); o.color=v.color; UNITY_TRANSFER_FOG(o,o.pos); return o; }
   float4 frag(v2f i) : SV_Target { float4 c=_Color*tex2D(_MainTex,i.uv)*i.color; if (_WorldSpaceCameraPos.y < 11) { UNITY_APPLY_FOG(i.fogCoord,c); }   /* 霧は 1F のカメラだけ(見本 script.js 1687 行) */ return c; }
   ENDCG
  }
 }
}
