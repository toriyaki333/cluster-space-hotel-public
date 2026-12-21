// 見本 script.js のシェーダー 14 を tools/export/gen_shaders.py で写した物(手で直さない)
Shader "SpaceHotel/G14" {
 Properties {
  _MR0 ("m0", Vector) = (1,0,0,0)
  _MR1 ("m1", Vector) = (0,1,0,0)
  _MR2 ("m2", Vector) = (0,0,1,0)
  _MR3 ("m3", Vector) = (0,0,0,1)
  _MOV ("moving", Float) = 0
  _MRV ("matrix per vertex", Float) = 0
  [Enum(UnityEngine.Rendering.BlendMode)] _Src ("src", Float) = 1
  [Enum(UnityEngine.Rendering.BlendMode)] _Dst ("dst", Float) = 0
  [Enum(UnityEngine.Rendering.CullMode)] _Cull ("cull", Float) = 2
  _ZW ("zwrite", Float) = 1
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
   #pragma target 3.5
   #include "UnityCG.cginc"

float sq_(float x){return x*x;}
float mod_(float x,float y){return x-y*floor(x/y);} float2 mod_(float2 x,float y){return x-y*floor(x/y);} float3 mod_(float3 x,float y){return x-y*floor(x/y);} float2 mod_(float2 x,float2 y){return x-y*floor(x/y);}
float2 V2_(float a){return float2(a,a);} float2 V2_(float a,float b){return float2(a,b);} float2 V2_(float2 a){return a;}
float3 V3_(float a){return float3(a,a,a);} float3 V3_(float a,float b,float c){return float3(a,b,c);} float3 V3_(float2 a,float b){return float3(a,b);} float3 V3_(float a,float2 b){return float3(a,b);} float3 V3_(float3 a){return a;} float3 V3_(float4 a){return a.xyz;}
float4 V4_(float a){return float4(a,a,a,a);} float4 V4_(float a,float b,float c,float d){return float4(a,b,c,d);} float4 V4_(float3 a,float b){return float4(a,b);} float4 V4_(float2 a,float2 b){return float4(a,b);} float4 V4_(float2 a,float b,float c){return float4(a,b,c);} float4 V4_(float4 a){return a;}
float4 _MR0,_MR1,_MR2,_MR3; float _MOV, _MRV;
// 2026-12-22 指示 20261222081800195(軽量化): Builder が同じ材質の止まった形を1つにまとめた時(_MRV=1)は、見本の modelMatrix の行 0〜2 を頂点(TEXCOORD5〜7)から読む。
//   vert の頭で MRV_ に入れる(frag は modelMatrix を使わない: 今の 21 本の frag に M3_・MV_ が無いのを確かめた)
static float4x4 MRV_=float4x4(1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1);
static const float4x4 FZ_=float4x4(1,0,0,0, 0,1,0,0, 0,0,-1,0, 0,0,0,1);
// 止まった物: modelMatrix = _MR(書き出した行列)。動く物(_MOV=1): 動く物の Transform(Unity の向き)を見本の向きに戻して、その中の置き場所 _MR を掛ける
float4x4 M3_(){float4x4 m=_MRV>.5?MRV_:float4x4(_MR0,_MR1,_MR2,_MR3);return _MOV>.5?mul(mul(FZ_,mul(unity_ObjectToWorld,FZ_)),m):m;}
float4x4 VIEW3_(){return mul(UNITY_MATRIX_V,FZ_);}
float4x4 MV_(){return mul(VIEW3_(),M3_());}
#define cameraPosition float3(_WorldSpaceCameraPos.x,_WorldSpaceCameraPos.y,-_WorldSpaceCameraPos.z)
float _SHFixT;   // 比べの時だけ Diag が時刻を止める(0 のままなら本番どおり _Time.y)。見本の画は時刻 10 秒で撮る(make_site.py)
#define time (_SHFixT>0?_SHFixT:_Time.y)


struct appdata { float4 vertex:POSITION; float2 uv:TEXCOORD0; float4 lp:TEXCOORD2; float4 ln:TEXCOORD3; float4 ex:TEXCOORD4; float4 mr0:TEXCOORD5; float4 mr1:TEXCOORD6; float4 mr2:TEXCOORD7; };
struct v2f {
  float4 pos:SV_POSITION;
  float2 vu:TEXCOORD0;
  float3 vw:TEXCOORD1;
  float vs:TEXCOORD2;
};

v2f vert(appdata v) {
  if(_MRV>.5) MRV_=float4x4(v.mr0,v.mr1,v.mr2,float4(0,0,0,1));
  v2f OUT_; float3 position=v.lp.xyz; float3 normal=v.ln.xyz; float2 uv=v.uv; float seedA=v.ex.x; float seed=v.ex.x;
  float4 gl_Position=0; float gl_PointSize=1;
  float2 vu=(float2)0;
  float3 vw=(float3)0;
  float vs=(float)0;
vu=uv;vs=seedA;float3 p=position;float b=1.-uv.y;
    float s=atan2(p.z,p.x)*length(p.xz);float2 n=normalize(p.xz);p.xz+=n*(sin(s*5.5)*.07+sin(s*.9+time*.5+seedA)*.25*b*b);
    vw=(mul(M3_(),V4_(p,1.))).xyz;gl_Position=mul(UNITY_MATRIX_P,mul(VIEW3_(),V4_(vw,1.)));
  OUT_.pos=gl_Position;
  OUT_.vu=vu;
  OUT_.vw=vw;
  OUT_.vs=vs;
  return OUT_;
}

    float caus(float2 p,float t){float2 i=p;float c=1.;for(int n=0;n<4;n++){float tt=t*(1.-3.5/float(n+1));i=p+V2_(cos(tt-i.x)+sin(tt+i.y),sin(tt-i.y)+cos(tt+i.x));c+=1./length(V2_(p.x/(sin(i.x+tt)/.005),p.y/(cos(i.y+tt)/.005)));}
      c/=4.;c=1.17-pow(c,1.4);return pow(abs(c),8.);}
    
float4 frag(v2f IN_) : SV_Target {
  float2 vu=IN_.vu;
  float3 vw=IN_.vw;
  float vs=IN_.vs;
  float2 PC_=float2(0,0);
  float4 gl_FragColor=float4(0,0,0,1);
float v=1.-vu.y;float s=atan2(vw.z,vw.x)*length(vw.xz);
      float edge=.82+.12*sin(s*.55+vs)+.04*sin(s*1.7+vs*2.);float a=smoothstep(edge,edge-.03,v);if(a<.01)discard;
      float pleat=.62+.38*pow(.5+.5*sin(s*5.5),1.5);
      float2 q=mod_(V2_(s*.55,vw.y*.55)*6.2831,6.2831)-250.;float c=caus(q,time*.35+vs);float c2=caus(q*1.7+3.,time*.27+vs*2.);
      float3 col=V3_(.02,.07,.42)*pleat+V3_(.35,.7,1.5)*clamp(c*.9+c2*.4,0.,1.6)*(.6+.4*pleat);
      col*=.75+.25*smoothstep(1.,.2,v);float cc=clamp(c*.9+c2*.4,0.,1.);gl_FragColor=V4_(col,a*(.16+.1*pleat+.3*cc));
  gl_FragColor.rgb=clamp(gl_FragColor.rgb,0,60);
  if(any(isnan(gl_FragColor))) gl_FragColor=float4(0,0,0,1);
  return gl_FragColor;
}
   ENDCG
  }
 }
}
