// 見本の 1F の床の鏡(Reflector)。映った景色と色 0x2a2c3c を「オーバーレイ」で混ぜる式は見本と同じ。
// 映る景色は、見本のように毎フレーム描き直す代わりに、ロビーの映り込み(ReflectionProbe)を箱に合わせて引く
Shader "SpaceHotel/Mirror" {
 Properties { _Tint ("color", Color) = (0.165,0.173,0.235,1)
  // 映り込みの強さ。_Split=1 の時だけ、画面を左・中・右の3つに分けて _K0/_K1/_K2 を使う(短い試しで1枚に3つの強さを撮るため。ふだんは _K0=1 だけ)
  _K0 ("strength", Float) = 1  _K1 ("strength mid", Float) = 1  _K2 ("strength right", Float) = 1  _Split ("split test", Float) = 0
  // 短い試しだけ: _Planar=1 の時、見本の Reflector と同じ「平らな映り込みの画」(_PlanarTex)を使う。ふだんは 0(重さは増えない)
  _Planar ("planar test", Float) = 0  _Dbg ("debug view", Float) = 0  _PlanarTex ("planar", 2D) = "black" {}
  // v37: 1F の見どころ6か所ごとに焼いた映り込み(撮る点 = 見本の VIEWS の目の高さを床の面で折り返した所、Reflector.js と同じ)。
  // 見る人(カメラ)に近い2つを、近さで混ぜて使う。箱に合わせる式は Unity の BoxProjectedCubemapDirection そのまま。_Own=0 ならロビーの箱(unity_SpecCube0)
  _Own ("own cubes", Float) = 0
  _Cube0 ("c0", Cube) = "black" {} _Cube1 ("c1", Cube) = "black" {} _Cube2 ("c2", Cube) = "black" {}
  _Cube3 ("c3", Cube) = "black" {} _Cube4 ("c4", Cube) = "black" {} _Cube5 ("c5", Cube) = "black" {}
  _Cap0 ("p0", Vector) = (0,0,0,0) _Cap1 ("p1", Vector) = (0,0,0,0) _Cap2 ("p2", Vector) = (0,0,0,0)
  _Cap3 ("p3", Vector) = (0,0,0,0) _Cap4 ("p4", Vector) = (0,0,0,0) _Cap5 ("p5", Vector) = (0,0,0,0)
  _BoxMin ("box min", Vector) = (0,0,0,1) _BoxMax ("box max", Vector) = (0,0,0,1) }
 SubShader {
  Tags { "RenderType"="Opaque" }
  // v24: cluster の資料どおり、映り込みの箱を受けるのは光を当てる形の Pass(ForwardBase)。タグの無い Pass(Always)には箱の映り込みが渡らない見当(v22・v23 で×8でも黒)
  Pass {
   Tags { "LightMode"="ForwardBase" }
   CGPROGRAM
   #pragma vertex vert
   #pragma fragment frag
   #include "UnityCG.cginc"
   #include "UnityStandardUtils.cginc"
   float4 _Tint; float _K0,_K1,_K2,_Split,_Planar,_Dbg; sampler2D _PlanarTex;
   float _Own; float4 _BoxMin,_BoxMax,_Cap0,_Cap1,_Cap2,_Cap3,_Cap4,_Cap5;
   UNITY_DECLARE_TEXCUBE(_Cube0); UNITY_DECLARE_TEXCUBE(_Cube1); UNITY_DECLARE_TEXCUBE(_Cube2);
   UNITY_DECLARE_TEXCUBE(_Cube3); UNITY_DECLARE_TEXCUBE(_Cube4); UNITY_DECLARE_TEXCUBE(_Cube5);
   float4 _Cube0_HDR,_Cube1_HDR,_Cube2_HDR,_Cube3_HDR,_Cube4_HDR,_Cube5_HDR;
   // i 番の撮る点の映り込み(撮る点 c・Unity の箱に合わせる式)。i はカメラだけで決まるので、画面の中で分かれ道がそろい重くならない
   float3 OwnCube(int i, float3 R0, float3 w) {
     float4 c = i==0?_Cap0:(i==1?_Cap1:(i==2?_Cap2:(i==3?_Cap3:(i==4?_Cap4:_Cap5))));
     float3 R = BoxProjectedCubemapDirection(R0, w, float4(c.xyz,1), _BoxMin, _BoxMax);
     if (i==0) return DecodeHDR(UNITY_SAMPLE_TEXCUBE_LOD(_Cube0,R,0),_Cube0_HDR);
     if (i==1) return DecodeHDR(UNITY_SAMPLE_TEXCUBE_LOD(_Cube1,R,0),_Cube1_HDR);
     if (i==2) return DecodeHDR(UNITY_SAMPLE_TEXCUBE_LOD(_Cube2,R,0),_Cube2_HDR);
     if (i==3) return DecodeHDR(UNITY_SAMPLE_TEXCUBE_LOD(_Cube3,R,0),_Cube3_HDR);
     if (i==4) return DecodeHDR(UNITY_SAMPLE_TEXCUBE_LOD(_Cube4,R,0),_Cube4_HDR);
     return DecodeHDR(UNITY_SAMPLE_TEXCUBE_LOD(_Cube5,R,0),_Cube5_HDR); }
   struct v2f { float4 pos:SV_POSITION; float3 w:TEXCOORD0; float4 sp:TEXCOORD1; };
   v2f vert(float4 v:POSITION) { v2f o; o.pos=UnityObjectToClipPos(v); o.w=mul(unity_ObjectToWorld,v).xyz; o.sp=ComputeScreenPos(o.pos); return o; }
   float3 ov(float3 b, float3 c) { return lerp(2*b*c, 1-2*(1-b)*(1-c), step(.5,b)); }
   float4 frag(v2f i) : SV_Target {
     float3 V=normalize(i.w-_WorldSpaceCameraPos); float3 R=reflect(V,float3(0,1,0));
     R=BoxProjectedCubemapDirection(R,i.w,unity_SpecCube0_ProbePosition,unity_SpecCube0_BoxMin,unity_SpecCube0_BoxMax);
     float3 base=DecodeHDR(UNITY_SAMPLE_TEXCUBE_LOD(unity_SpecCube0,R,0),unity_SpecCube0_HDR);
     if (_Own > .5) {
       // カメラに近い2つの撮る点(xz の距離。w=1 の物だけ)を選び、近さで混ぜる: 一番近い所に立てば その1つだけ
       float4 cs[6] = {_Cap0,_Cap1,_Cap2,_Cap3,_Cap4,_Cap5}; int a=0, b=0; float da=1e9, db=1e9;
       for (int k=0; k<6; k++) { if (cs[k].w < .5) continue; float2 q=cs[k].xz-_WorldSpaceCameraPos.xz; float d=dot(q,q);
         if (d<da) { db=da; b=a; da=d; a=k; } else if (d<db) { db=d; b=k; } }
       float3 R0=reflect(V,float3(0,1,0)); base = OwnCube(a,R0,i.w);
       if (db < 1e8) { float t = sqrt(da)/(sqrt(da)+sqrt(db)+1e-4); base = lerp(base, OwnCube(b,R0,i.w), t); } }
     if (_Planar > .5) base = tex2D(_PlanarTex, i.sp.xy/i.sp.w).rgb;
     float x=i.sp.x/i.sp.w; float k=_Split>.5 ? (x<1./3 ? _K0 : (x<2./3 ? _K1 : _K2)) : _K0;
     // 短い試しだけ(v22): _Dbg=1 で画面の左=赤一色(この式が画に写っているか)・中=箱の映り込みの生の値・右=平らな映り込みの生の値。ふだんは 0
     // _Dbg=2(v23): 左=箱に合わせない映り込みの生×8・中=平らな映り込みの生(奥の壁が写る所)・右=箱に合わせた映り込みの生×8(暗い値も見えるように8倍)
     if (_Dbg > 1.5) { float sx=i.sp.x/i.sp.w; float3 R0=reflect(V,float3(0,1,0));
       if (sx < 1./3) return float4(8*DecodeHDR(UNITY_SAMPLE_TEXCUBE_LOD(unity_SpecCube0,R0,0),unity_SpecCube0_HDR),1);
       if (sx < 2./3) return float4(tex2D(_PlanarTex, i.sp.xy/i.sp.w).rgb,1);
       return float4(8*DecodeHDR(UNITY_SAMPLE_TEXCUBE_LOD(unity_SpecCube0,R,0),unity_SpecCube0_HDR),1); }
     if (_Dbg > .5) { float sx=i.sp.x/i.sp.w; if (sx < 1./3) return float4(1,0,0,1);
       if (sx < 2./3) return float4(DecodeHDR(UNITY_SAMPLE_TEXCUBE_LOD(unity_SpecCube0,R,0),unity_SpecCube0_HDR),1);
       return float4(tex2D(_PlanarTex, i.sp.xy/i.sp.w).rgb,1); }
     return float4(ov(base*k,_Tint.rgb),1);
   }
   ENDCG
  }
 }
}
