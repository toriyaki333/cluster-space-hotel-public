// Std/StdT/StdA の中身。見本の映り込みの強さ(envMapIntensity)を Unity のまわりの光と映り込みに掛ける
// 2026-12-13 v12: _Falloff=1 の時、点光源の弱まり方を見本(three.js)と同じにする。
//   Unity の点光源は 1/(1+25(d/範囲)^2) 風の形で、見本は 1/d^decay ×(1-(d/範囲)^4)^2(decay は 1.5〜2)。
//   v11 の計算で、光の近くが約2〜5倍弱く・遠くが最大約10倍強かった(暖色が弱く青一色に見える原因の候補)。
//   Unity が掛けた弱まり方を割って外し、見本の式を掛け直す。光の強さは Builder が「見本の値 ÷π」にする。
sampler2D _MainTex; sampler2D _EmisTex; sampler2D _AlphaTex;
float4 _Color, _EmissionColor; float _Metallic, _Glossiness, _EnvI, _Cutoff, _Falloff, _Frs, _LiqE;
// 2026-12-22 指示 20261222120100199(軽量化、描く回数 100 以下へ): _PV=1 の時は金属感・光沢・映り込みの強さ(TEXCOORD3 の xyz)と発光の色(TEXCOORD2 の xyz)を
//   材質でなく頂点から読む。Builder がそれだけ違う材質を1つの形にまとめた時に使う(まとめない材質は _PV=0 で前と同じ)。凹凸の絵付き(SH_NMAP)は使わない
float _PV;
#if defined(SH_NMAP)
// 2026-12-20 指示 20261220185500154: 凹凸の絵(接線の向き、glTF と同じ +Y)・粗さの絵(緑)・金属の絵(青)。uv は色の絵と同じ(Poly Haven のモデルは1つの uv)
sampler2D _BumpMap; sampler2D _RoughTex; sampler2D _MetalTex; float4 _BumpScale;
// 2026-12-21 指示 20261221092700167(軽くする): 両面の材質は形を裏返して2枚にせず Cull Off で1枚を両面に描く。裏の面は見本(three.js の DoubleSide)と同じく法線を裏返す(facing)
struct Input { float2 uv_MainTex; float2 uv_EmisTex; float2 uv_AlphaTex; float4 color:COLOR; float3 worldPos; float3 worldNormal; float facing : VFACE; INTERNAL_DATA };
#else
struct Input { float2 uv_MainTex; float2 uv_EmisTex; float2 uv_AlphaTex; float4 color:COLOR; float3 worldPos; float3 worldNormal; float4 pvp; float3 pve; };
void SHVert(inout appdata_full v, out Input o) { UNITY_INITIALIZE_OUTPUT(Input, o); o.pvp = v.texcoord3; o.pve = v.texcoord2.xyz; }
#endif
struct SurfaceOutputSH { fixed3 Albedo; float3 Normal; half3 Emission; half Metallic; half Smoothness; half Occlusion; fixed Alpha; float3 WP; half EnvI; };
inline SurfaceOutputStandard ToStd(SurfaceOutputSH s) {
  SurfaceOutputStandard o; o.Albedo = s.Albedo; o.Normal = s.Normal; o.Emission = s.Emission; o.Metallic = s.Metallic;
  o.Smoothness = s.Smoothness; o.Occlusion = s.Occlusion; o.Alpha = s.Alpha; return o; }
// 2026-12-15 指示 20261215141000091(ユーザー「2からためそう」): 動かない点光源をシェーダーの中で1回にまとめて描く(光の描き足しの回を無くす)。
//   前は光1つごとに、その光の当たる物を全部描き直していた(docs/knowhow.md 3-4。Important の光は必ず画素ごと、1つにつき描き足しの回が1回)。
//   Builder(FoldLights)が点光源の位置・範囲(_SLPn.xyz・.w)と線形の色×強さ(_SLCn.rgb)を Std・StdT・StdA の材質に入れ、Unity の点光源は消す。
//   弱まり方は Unity の点光源と同じ形にする: 1/(1+25(d/範囲)^2) に、範囲の 8 割から先で 0 まで下げる((1-r2)/0.36)。
//   調べた所: https://www.kittehface.com/2020/05/light-universal-render-pipeline-to.html(1/(1+25 d^2) と、最後の 2 割で 0 にする形)。
//   スポット 1 つは Unity の光のまま(描き足しは 1 回だけ)。SPACEHOTEL_NOFOLD=1 で前の形(Unity の点光源 25 個)に戻せる。
float4 _SLP0, _SLC0, _SLP1, _SLC1, _SLP2, _SLC2, _SLP3, _SLC3, _SLP4, _SLC4, _SLP5, _SLC5, _SLP6, _SLC6, _SLP7, _SLC7, _SLP8, _SLC8, _SLP9, _SLC9, _SLP10, _SLC10, _SLP11, _SLC11, _SLP12, _SLC12, _SLP13, _SLC13, _SLP14, _SLC14, _SLP15, _SLC15, _SLP16, _SLC16, _SLP17, _SLC17, _SLP18, _SLC18, _SLP19, _SLC19, _SLP20, _SLC20, _SLP21, _SLC21, _SLP22, _SLC22, _SLP23, _SLC23, _SLP24, _SLC24, _SLP25, _SLC25, _SLP26, _SLC26, _SLP27, _SLC27, _SLP28, _SLC28, _SLP29, _SLC29, _SLP30, _SLC30, _SLP31, _SLC31;
inline half3 SHPt(SurfaceOutputStandard so, half3 viewDir, float3 wp, float4 P, float4 C) {
  if (P.w <= 0) return 0;                                     // 使っていない枠
  float3 L = P.xyz - wp; float d2 = max(dot(L, L), 1e-6); float r2 = d2 / (P.w * P.w);
  if (r2 >= 1) return 0;                                      // 範囲の外
  UnityGI g; g.light.color = C.rgb * (saturate((1 - r2) / .36) / (1 + 25 * r2)); g.light.dir = L * rsqrt(d2);
  g.indirect.diffuse = 0; g.indirect.specular = 0;
  return LightingStandard(so, viewDir, g).rgb; }
#define SH_L(i) c.rgb += SHPt(so, viewDir, s.WP, _SLP##i, _SLC##i);
inline half4 LightingSH(SurfaceOutputSH s, half3 viewDir, UnityGI gi) {
#if defined(POINT)
  if (_Falloff > .5) {
    float3 lc = mul(unity_WorldToLight, float4(s.WP, 1)).xyz;
    float r2 = dot(lc, lc);                                            // (距離/範囲)^2
    float ua = tex2D(_LightTexture0, r2.rr).UNITY_ATTEN_CHANNEL;     // Unity が掛けた弱まり方
    float range = 1 / max(length(unity_WorldToLight[0].xyz), 1e-6);   // 光の範囲(行列の縮みから)
    float x2 = range * 2;                                              // Builder は 範囲 = 0.5m 刻みの見本の範囲 + decay/100 にしている
    float decay = (x2 - floor(x2)) * 50;                               // 見本の decay(1.5・1.6・2)
    float d = sqrt(r2) * range;
    float w = saturate(1 - r2 * r2); w *= w;                           // 見本の範囲の窓 (1-(d/範囲)^4)^2
    float ours = w / max(pow(d, decay), .01);                          // 見本: 1/max(d^decay, 0.01)
    gi.light.color *= ua > 1e-5 ? ours / ua : 0;
  }
#endif
  SurfaceOutputStandard so = ToStd(s); half4 c = LightingStandard(so, viewDir, gi);
#if defined(UNITY_PASS_FORWARDBASE)
  SH_L(0) SH_L(1) SH_L(2) SH_L(3) SH_L(4) SH_L(5) SH_L(6) SH_L(7) SH_L(8) SH_L(9) SH_L(10) SH_L(11) SH_L(12) SH_L(13) SH_L(14) SH_L(15) SH_L(16) SH_L(17) SH_L(18) SH_L(19) SH_L(20) SH_L(21) SH_L(22) SH_L(23) SH_L(24) SH_L(25) SH_L(26) SH_L(27) SH_L(28) SH_L(29) SH_L(30) SH_L(31)
#endif
  return c; }
inline void LightingSH_GI(SurfaceOutputSH s, UnityGIInput data, inout UnityGI gi) {
  LightingStandard_GI(ToStd(s), data, gi); gi.indirect.diffuse *= s.EnvI; gi.indirect.specular *= s.EnvI; }
void surf(Input IN, inout SurfaceOutputSH o) {
  float4 c = _Color * tex2D(_MainTex, IN.uv_MainTex) * IN.color;
  c.a *= tex2D(_AlphaTex, IN.uv_AlphaTex).g;
  clip(c.a - _Cutoff);
  o.Albedo = c.rgb; o.Alpha = c.a;
  o.Metallic = _Metallic; o.Smoothness = _Glossiness; o.Occlusion = 1; o.EnvI = _EnvI;
  half3 ec = _EmissionColor.rgb;
#if !defined(SH_NMAP)
  if (_PV > .5) { o.Metallic = IN.pvp.x; o.Smoothness = IN.pvp.y; o.EnvI = IN.pvp.z; ec = IN.pve; }
#endif
#if defined(SH_NMAP)
  float3 tn = tex2D(_BumpMap, IN.uv_MainTex).xyz * 2 - 1; tn.xy *= _BumpScale.xy;   // 絵は線形で取り込む(書き出しの srgb=false)。見本の normalScale を掛ける
  o.Normal = _BumpScale.z > .5 ? normalize(tn) : float3(0, 0, 1);
  if (IN.facing < 0) o.Normal = -o.Normal;   // 裏の面(Cull Off の時だけ来る): 見本は法線と接線の向きを両方裏返す = 接線空間の法線を裏返すのと同じ
  o.Smoothness = 1 - (1 - _Glossiness) * tex2D(_RoughTex, IN.uv_MainTex).g;           // 見本: roughness × 絵の緑
  o.Metallic = _Metallic * tex2D(_MetalTex, IN.uv_MainTex).b;                         // 見本: metalness × 絵の青
#endif
  o.Emission = ec * tex2D(_EmisTex, IN.uv_EmisTex).rgb;
  // v59: 見本の差し替え(onBeforeCompile、preview/script.js 710・712・1336・1338 行)をそのまま写す
  //   瓶・グラス: frs=pow(clamp(1-|N・V|),2.5)、不透明度 mix(.12,.6,frs)、発光 += (.1,.22,.42)+色×.3)×frs
  //   液体: 発光 += 色×.12。o.Normal を書かないので IN.worldNormal は世界の法線(Unity の Input の説明)
  if (_Frs > .5) {
#if defined(SH_NMAP)
    float3 wn = WorldNormalVector(IN, o.Normal);   // o.Normal を書く時は IN.worldNormal をそのまま使えない(Unity の Input の説明)
#else
    float3 wn = IN.worldNormal;
#endif
    float frs = pow(saturate(1 - abs(dot(normalize(wn), normalize(_WorldSpaceCameraPos - IN.worldPos)))), 2.5);
    o.Alpha = lerp(.12, .6, frs);
    o.Emission += (float3(.1, .22, .42) + c.rgb * .3) * frs;
  }
  o.Emission += c.rgb * _LiqE;
  o.WP = IN.worldPos;
}

// 霧(2026-12-14 指示 20261214070400060): 見本は FogExp2(script.js 26 行、密度 0)を、カメラの高さが 11 未満(1F)の時だけ密度 .016 にする(script.js 1687 行)。
// 2F〜7F のカメラでは 1F の物を見下ろしても霧は無い。cluster ではスクリプトで霧を切り替えられないので、シェーダーでカメラの高さを見る(_WorldSpaceCameraPos は各自のカメラ)。
// 霧の式は Unity の ExponentialSquared と同じ: unity_FogParams.x = 密度/√ln2、割合 = exp2(-(x·奥行き)²) = exp(-(密度·奥行き)²) = three の FogExp2
// (https://docs.unity.com/en-us/engine/6000.3/manual/materials-and-shaders/shaders/reference/sl-unity-shader-variables)
void SHFog(Input IN, SurfaceOutputSH o, inout fixed4 color) {
#if defined(FOG_EXP2)
  if (_WorldSpaceCameraPos.y < 11) {
    float z = -mul(UNITY_MATRIX_V, float4(IN.worldPos, 1)).z;
    float fx = unity_FogParams.x * z; float f = saturate(exp2(-fx * fx));
  #if defined(UNITY_PASS_FORWARDADD) || defined(SH_FOG_BLACK)
    color.rgb *= f;
  #else
    color.rgb = lerp(unity_FogColor.rgb, color.rgb, f);
  #endif
  }
#endif
}
