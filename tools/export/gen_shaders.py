# 見本の GLSL シェーダー(progs.json)を Unity の .shader へ機械的に写す。
# 座標: 見本(three.js)の座標で計算するため、頂点に見本のローカル座標(TEXCOORD2)・法線(TEXCOORD3)を持たせ、
# modelMatrix は材質の _MR0〜_MR3(行)から作る。Unity の世界 = 見本の世界の z を反転した物。
import json, re, sys
P = json.load(open(sys.argv[1])); OUT = sys.argv[2]

def balanced(s, i):
    # s[i]=='(' のとき、対応する ')' の位置
    d = 0
    for k in range(i, len(s)):
        if s[k] == '(': d += 1
        elif s[k] == ')':
            d -= 1
            if d == 0: return k
    raise ValueError('paren')

def operand(s, i):
    # s[i:] の先頭の式(識別子.添字 か 関数呼び出し)の終わり
    m = re.match(r'[A-Za-z_]\w*', s[i:])
    k = i + m.end()
    if k < len(s) and s[k] == '(': k = balanced(s, k) + 1
    m2 = re.match(r'(\.\w+)*', s[k:]); k += m2.end()
    return k

def mat_mul(s, name, repl):
    # "name*X" を repl(X) に置き換える
    out = ''; i = 0
    while True:
        j = s.find(name + '*', i)
        if j < 0 or (j > 0 and (s[j-1].isalnum() or s[j-1] == '_')):
            if j < 0: out += s[i:]; return out
            out += s[i:j+1]; i = j + 1; continue
        k = operand(s, j + len(name) + 1)
        out += s[i:j] + repl(s[j+len(name)+1:k]); i = k

def args_count(s, i):
    k = balanced(s, i); inner = s[i+1:k]; d = 0; n = 1
    for ch in inner:
        if ch in '([': d += 1
        elif ch in ')]': d -= 1
        elif ch == ',' and d == 0: n += 1
    return n

def conv(s):
    # 行列の掛け算(見本の書き方の範囲)
    s = mat_mul(s, 'modelViewMatrix', lambda x: f'mul(MV_(),{x})')
    s = mat_mul(s, 'viewMatrix', lambda x: f'mul(VIEW3_(),{x})')
    s = mat_mul(s, 'modelMatrix', lambda x: f'mul(M3_(),{x})')
    s = mat_mul(s, 'normalMatrix', lambda x: f'mul((float3x3)MV_(),{x})')
    s = mat_mul(s, 'projectionMatrix', lambda x: f'mul(UNITY_MATRIX_P,{x})')
    s = s.replace('q.xz=R*q.xz', 'q.xz=mul(q.xz,R)')   # 見本 12 の mat2(列の順)。HLSL の行の順で mul(v,M) が同じ結果
    # pow(x,2.) は 2 乗(負の数でも NaN にしない)
    while True:
        m = re.search(r'\bpow\(', s)
        found = False
        for m in re.finditer(r'\bpow\(', s):
            k = balanced(s, m.end() - 1); inner = s[m.end():k]
            d = 0; cut = -1
            for idx, ch in enumerate(inner):
                if ch == '(': d += 1
                elif ch == ')': d -= 1
                elif ch == ',' and d == 0: cut = idx
            if inner[cut+1:].strip() in ('2.', '2.0'):
                s = s[:m.start()] + 'sq_(' + inner[:cut] + ')' + s[k+1:]; found = True; break
        if not found: break
    # atan(y,x) → atan2
    out = ''; i = 0
    for m in re.finditer(r'\batan\(', s):
        out += s[i:m.start()] + ('atan2(' if args_count(s, m.end()-1) == 2 else 'atan('); i = m.end()
    s = out + s[i:]
    s = re.sub(r'\bvec([234])\s*\(', r'V\1_(', s)
    s = re.sub(r'\bvec([234])\b', r'float\1', s)
    s = re.sub(r'\bmat2\s*\(', 'float2x2(', s); s = re.sub(r'\bmat2\b', 'float2x2', s)
    s = re.sub(r'\bmat3\b', 'float3x3', s)
    s = re.sub(r'\bfract\(', 'frac(', s); s = re.sub(r'\bmix\(', 'lerp(', s); s = re.sub(r'\bmod\(', 'mod_(', s)
    s = re.sub(r'\btexture2D\(', 'tex2D(', s)
    s = s.replace('gl_PointCoord', 'PC_')
    s = re.sub(r'(^|;|\n)\s*const\s', r'\1static const ', s)
    return s

def split_main(src):
    j = src.find('void main()')
    b = src.find('{', j); e = balanced(src.replace('{', '(').replace('}', ')'), b)
    return src[:j], src[b+1:e]

def decls(src):
    d = {}
    def f(m):
        for n in m.group(3).split(','): d[n.strip()] = (m.group(1), m.group(2))
        return ''
    src = re.sub(r'\b(uniform|varying|attribute)\s+(\w+)\s+([^;]+);', f, src)
    return src, d

HELP = r'''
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
'''
TY = {'float': 'float', 'vec2': 'float2', 'vec3': 'float3', 'vec4': 'float4'}
summary = []
for idx, p in enumerate(P):
    vs, vd = decls(p['vs']); fs, fd = decls(p['fs'])
    vg, vb = split_main(vs); fg, fb = split_main(fs)
    var = [(n, t) for n, (k, t) in vd.items() if k == 'varying']
    uni = {}
    for dct in (vd, fd):
        for n, (k, t) in dct.items():
            if k == 'uniform' and n != 'time': uni[n] = t
    points = 'gl_PointSize' in vb
    # 2026-12-22 指示 20261222120100199(軽量化 V): vert だけで使う数1つの値(G18 の泡の高さ H など)を、頂点の ex.y からも読めるようにする。
    #   値だけ違う同じシェーダーの材質を Builder が1つにまとめ(_UPV_名前=1)、材質の切り替え(SetPass)を減らす。ex.y は今どのシェーダーも読んでいない
    upv = next((n for n, t in uni.items() if t == 'float' and not re.search(r'\b%s\b' % n, fg + fb)), None)
    props = ''.join(f'  {n}_ ("{n}", {"Float" if t=="float" else "Vector"}) = {"0" if t=="float" else "(0,0,0,0)"}\n' for n, t in uni.items())
    unidecl = ''.join(f'{TY[t]} {n}_;\n#define {n} {n}_{"" if t=="float" else (".xyz" if t=="vec3" else ".xy")}\n' for n, t in uni.items() if n != upv)
    if upv:
        props += f'  _UPV_{upv} ("{upv} per vertex (ex.y)", Float) = 0\n'
        unidecl += f'float {upv}_; float _UPV_{upv}; static float UPV1_=0;\n#define {upv} (_UPV_{upv}>.5?UPV1_:{upv}_)\n'
    v2f = '  float4 pos:SV_POSITION;\n' + ''.join(f'  {TY[t]} {n}:TEXCOORD{i};\n' for i, (n, t) in enumerate(var))
    if points: v2f += f'  float2 pc_:TEXCOORD{len(var)};\n'
    vloc = ''.join(f'  {TY[t]} {n}=({TY[t]})0;\n' for n, t in var)
    vout = ''.join(f'  OUT_.{n}={n};\n' for n, t in var)
    floc = ''.join(f'  {TY[t]} {n}=IN_.{n};\n' for n, t in var)
    pexp = '  gl_Position.xy+=v.ex.zw*gl_PointSize/_ScreenParams.xy*gl_Position.w;\n  OUT_.pc_=float2(.5+.5*v.ex.z,.5-.5*v.ex.w);\n' if points else ''
    src = f'''// 見本 script.js のシェーダー {idx} を tools/export/gen_shaders.py で写した物(手で直さない)
Shader "SpaceHotel/G{idx}" {{
 Properties {{
{props}  _MR0 ("m0", Vector) = (1,0,0,0)
  _MR1 ("m1", Vector) = (0,1,0,0)
  _MR2 ("m2", Vector) = (0,0,1,0)
  _MR3 ("m3", Vector) = (0,0,0,1)
  _MOV ("moving", Float) = 0
  _MRV ("matrix per vertex", Float) = 0
  [Enum(UnityEngine.Rendering.BlendMode)] _Src ("src", Float) = 1
  [Enum(UnityEngine.Rendering.BlendMode)] _Dst ("dst", Float) = 0
  [Enum(UnityEngine.Rendering.CullMode)] _Cull ("cull", Float) = 2
  _ZW ("zwrite", Float) = 1
 }}
 SubShader {{
  Tags {{ "RenderType"="Opaque" "IgnoreProjector"="True" }}
  Pass {{
   Blend [_Src] [_Dst]
   ZWrite [_ZW]
   Cull [_Cull]
   CGPROGRAM
   #pragma vertex vert
   #pragma fragment frag
   #pragma target 3.5
   #include "UnityCG.cginc"
{HELP}
{unidecl}
struct appdata {{ float4 vertex:POSITION; float2 uv:TEXCOORD0; float4 lp:TEXCOORD2; float4 ln:TEXCOORD3; float4 ex:TEXCOORD4; float4 mr0:TEXCOORD5; float4 mr1:TEXCOORD6; float4 mr2:TEXCOORD7; }};
struct v2f {{
{v2f}}};
{conv(vg)}
v2f vert(appdata v) {{
  if(_MRV>.5) MRV_=float4x4(v.mr0,v.mr1,v.mr2,float4(0,0,0,1));
{f"  if(_UPV_{upv}>.5) UPV1_=v.ex.y;" + chr(10) if upv else ""}  v2f OUT_; float3 position=v.lp.xyz; float3 normal=v.ln.xyz; float2 uv=v.uv; float seedA=v.ex.x; float seed=v.ex.x;
  float4 gl_Position=0; float gl_PointSize=1;
{vloc}{conv(vb)}
{pexp}  OUT_.pos=gl_Position;
{vout}  return OUT_;
}}
{conv(fg)}
float4 frag(v2f IN_) : SV_Target {{
{floc}  float2 PC_={'IN_.pc_' if points else 'float2(0,0)'};
  float4 gl_FragColor=float4(0,0,0,1);
{conv(fb)}
  gl_FragColor.rgb=clamp(gl_FragColor.rgb,0,60);
  if(any(isnan(gl_FragColor))) gl_FragColor=float4(0,0,0,1);
  return gl_FragColor;
}}
   ENDCG
  }}
 }}
}}
'''
    assert not re.search(r'\b(modelMatrix|modelViewMatrix|normalMatrix)\b', fb + fg), f'G{idx}: frag が modelMatrix を使う(_MRV の頂点の行列が届かない)'
    open(f'{OUT}/G{idx}.shader', 'w').write(src)
    # 2026-12-15 指示 20261215120000086(ユーザー「そうして欲しい」「描けるならよし」): 向きだけで色が決まる空(頂点が vd=normalize(position) だけ)は、
    #   スカイボックス用も作る(G{n}Sky)。Unity のスカイボックスの形の頂点(物の座標 = 見る向き)を見本の向き(z を反転)にし、位置は無限遠に置く。
    #   Builder(SkyToSkybox)が、遠すぎる空の形をこれに置き換えて RenderSettings.skybox にする(cluster のカメラの描く範囲の外に物を置かない)。
    if re.sub(r'\s', '', vb) == 'vd=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);':
        sky = src.replace(f'Shader "SpaceHotel/G{idx}"', f'Shader "SpaceHotel/G{idx}Sky"', 1)
        sky = sky.replace('Tags { "RenderType"="Opaque" "IgnoreProjector"="True" }', 'Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox" "IgnoreProjector"="True" }', 1)
        sky = sky.replace('   Blend [_Src] [_Dst]\n   ZWrite [_ZW]\n   Cull [_Cull]\n', '   ZWrite Off\n   Cull Off\n', 1)
        sky = sky.replace('float3 position=v.lp.xyz;', 'float3 position=v.vertex.xyz*float3(1,1,-1);', 1)
        sky = sky.replace('  OUT_.pos=gl_Position;', '  gl_Position=UnityObjectToClipPos(v.vertex);\n  OUT_.pos=gl_Position;', 1)
        # 見本の空の球は原点に止まっていて(script.js 56 行、カメラに付いて動かない)、色はカメラから見た向きでなく球の中心から当たった所への向きで決まる。
        #   回4(2026-12-15、e2a9ccf)でカメラからの向きのまま描き、星の軌跡の輪(向きの 1/360 ごと)がずれて 13 窓の外のホテル棟の形が .908→.833 に下がった。
        #   Builder が _SkyC(見本の座標の球の中心・半径)を入れ、画素ごとにカメラの位置からの光線と球の当たる所を出して見本と同じ向きにする。
        sky = sky.replace(' Properties {\n', ' Properties {\n  _SkyC ("sky sphere center (ref) + radius", Vector) = (0,0,0,0)\n', 1)
        sky = sky.replace('float _SHFixT;', 'float4 _SkyC;\nfloat _SHFixT;', 1)
        sky = sky.replace('  float3 vd=IN_.vd;\n', '  float3 vd=IN_.vd;\n  if (_SkyC.w > 0) { float3 o_=_WorldSpaceCameraPos*float3(1,1,-1)-_SkyC.xyz; float3 r_=normalize(vd); float b_=dot(o_,r_); vd=o_+(-b_+sqrt(max(b_*b_-dot(o_,o_)+_SkyC.w*_SkyC.w,0)))*r_; }\n', 1)
        assert sky.count('_SkyC') == 6, sky.count('_SkyC')
        assert sky.count('G%dSky' % idx) == 1 and 'ZWrite Off' in sky and 'UnityObjectToClipPos' in sky and 'v.vertex.xyz*float3(1,1,-1)' in sky
        open(f'{OUT}/G{idx}Sky.shader', 'w').write(sky)
    summary.append({'id': idx, 'uniforms': uni, 'points': points, 'upv': upv})
json.dump(summary, open(f'{OUT}/../progs_summary.json', 'w'))
print('ok', len(P))
