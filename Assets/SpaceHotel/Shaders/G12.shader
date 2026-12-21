// 見本 script.js のシェーダー 12 を tools/export/gen_shaders.py で写した物(手で直さない)
Shader "SpaceHotel/G12" {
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
  float3 vp:TEXCOORD0;
};

v2f vert(appdata v) {
  if(_MRV>.5) MRV_=float4x4(v.mr0,v.mr1,v.mr2,float4(0,0,0,1));
  v2f OUT_; float3 position=v.lp.xyz; float3 normal=v.ln.xyz; float2 uv=v.uv; float seedA=v.ex.x; float seed=v.ex.x;
  float4 gl_Position=0; float gl_PointSize=1;
  float3 vp=(float3)0;
vp=position;gl_Position=mul(UNITY_MATRIX_P,mul(MV_(),V4_(position,1.)));
  OUT_.pos=gl_Position;
  OUT_.vp=vp;
  return OUT_;
}
float hash(float3 p){p=frac(p*.3183099+.1);p*=17.;return frac(p.x*p.y*p.z*(p.x+p.y+p.z));}
float vnoise(float3 x){float3 i=floor(x),f=frac(x);f=f*f*(3.-2.*f);
return lerp(lerp(lerp(hash(i),hash(i+V3_(1.,0.,0.)),f.x),lerp(hash(i+V3_(0.,1.,0.)),hash(i+V3_(1.,1.,0.)),f.x),f.y),lerp(lerp(hash(i+V3_(0.,0.,1.)),hash(i+V3_(1.,0.,1.)),f.x),lerp(hash(i+V3_(0.,1.,1.)),hash(i+V3_(1.,1.,1.)),f.x),f.y),f.z);}
float fbm(float3 p){float v=0.,a=.5;for(int i=0;i<6;i++){v+=a*vnoise(p);p=p*2.03+V3_(1.7,9.2,3.1);a*=.5;}return v;}
float stars(float3 d,float sc,float th){float3 p=d*sc;float3 c=floor(p);float h=hash(c);if(h<th)return 0.;float3 o=frac(p)-.5-(V3_(hash(c+3.1),hash(c+7.7),hash(c+1.3))-.5)*.6;return pow(max(0.,1.-length(o)*2.4),5.)*(.4+1.6*hash(c+9.1));}

float4 frag(v2f IN_) : SV_Target {
  float3 vp=IN_.vp;
  float2 PC_=float2(0,0);
  float4 gl_FragColor=float4(0,0,0,1);
float3 d=normalize(vp);float h=d.y;
  float3 top=V3_(.015,.02,.13),mid=V3_(.12,.06,.36),rim=V3_(.5,.2,.5);
  float3 c=lerp(rim,mid,smoothstep(0.,.35,h));c=lerp(c,top,smoothstep(.35,.95,h));
  float ang=time*.035;float2x2 R=float2x2(cos(ang),-sin(ang),sin(ang),cos(ang));float3 q=d;q.xz=mul(q.xz,R);
  float w=fbm(q*2.+V3_(time*.05,time*.03,-time*.04));
  float cl=fbm(q*3.+V3_(time*.07,w*1.2,time*.05));float cl2=fbm(q*7.+V3_(-time*.12,time*.04,w*1.5));
  float cm=smoothstep(.45,.8,cl*.7+cl2*.4)*(1.-smoothstep(.15,.7,h));
  c=lerp(c,lerp(V3_(.62,.5,.95),V3_(.8,.75,1.),cl2),cm*.7);
  float s=stars(d,140.,.955)*1.6+stars(d,50.,.985)*2.5;c+=s*V3_(.9,.95,1.)*(1.-cm);
  gl_FragColor=V4_(c,1.);
  gl_FragColor.rgb=clamp(gl_FragColor.rgb,0,60);
  if(any(isnan(gl_FragColor))) gl_FragColor=float4(0,0,0,1);
  return gl_FragColor;
}
   ENDCG
  }
 }
}
