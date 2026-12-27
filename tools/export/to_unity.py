# export.js の書き出し(scene.json)を、Unity の JsonUtility で読める形(決まった項目だけ)に直す
import json, sys, gzip, colorsys
# 2026-12-27 指示 20261227161100260(0 から完成まで): 新しいワールド(world.env の WORLD_ID が space-hotel でない)では宇宙ホテルの見本だけの決まりを見ない
import os as _os
_W = next((l.split("=", 1)[1].strip() for l in open("tools/world/world.env", encoding="utf-8") if l.startswith("WORLD_ID=")), "space-hotel") if _os.path.exists("tools/world/world.env") else "space-hotel"
d = json.load(gzip.open(sys.argv[1]) if sys.argv[1].endswith('.gz') else open(sys.argv[1])); out = sys.argv[2]
SRGB = lambda x: 12.92*x if x <= .0031308 else 1.055*x**(1/2.4)-.055
LIN = lambda x: x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4
mats = []
# v59: 見本の差し替え(瓶・グラスのふち frs、液体の発光 liq)が1つも写っていなければ止める(9a53304 で包み直しに気づかず 0 個のまま書き出した)
if _W == 'space-hotel' and (not any(m.get('frs') for m in d['mats']) or not any(m.get('liq') for m in d['mats'])): sys.exit('差し替えが写っていない: frs か liq の材質が 0 個(export.js の onBeforeCompile の読み方を見る)')
for m in d['mats']:
    t = m['type']; tr = bool(m.get('transparent')); bl = m.get('blending', 1)
    blend = 0 if not tr else (2 if bl == 2 else 1)
    e = dict(kind='', prog=-1, col=(m.get('color') or [1, 1, 1]) + [m.get('opacity', 1)], emi=[0, 0, 0], metal=0., smooth=.5, envI=1.,
             map=m.get('map', -1), emap=m.get('emap', -1), amap=m.get('amap', -1), nmap=m.get('nmap', -1), rmap=m.get('rmap', -1), mmap=m.get('mmap', -1), ns=m.get('ns') or [1, 1], alphaTest=m.get('alphaTest', 0) or 0, blend=blend,
             side=m.get('side', 0), zw=1 if m.get('depthWrite', True) else 0, zt=1 if m.get('depthTest', True) else 0,
             vcol=1 if m.get('vertexColors') else 0, size=m.get('size', 1) or 1, att=1 if m.get('att', True) else 0, rot=m.get('rot', 0) or 0, u=[], nofog=0 if m.get('fog', 1) else 1)
    if t in ('MeshStandardMaterial', 'MeshPhysicalMaterial'):
        e['kind'] = 'ext' if m.get('ext') else ('std' if blend == 0 else ('stdA' if blend == 2 else 'stdT'))
        e['emi'] = [c*m.get('ei', 1) for c in (m.get('emissive') or [0, 0, 0])]
        e['metal'] = m.get('rough') is not None and m['metal'] or 0.
        e['smooth'] = 1 - m.get('rough', .5); e['envI'] = m.get('envI', 1)
        e['frs'] = 1. if m.get('frs') else 0.; e['liq'] = float(m.get('liq', 0))   # v59: 瓶・グラスのふちと液体の発光(見本の差し替え)
        if m.get('ext') and e['map'] < 0:
            r, g, b = e['col'][:3]; l = (max(r, g, b)+min(r, g, b))/2   # 見本: 色の明るさ(HSL の L)が .55 を超えたら 0xf6f7fa に
            if l > .55: e['col'][:3] = [LIN(0xf6/255), LIN(0xf7/255), LIN(0xfa/255)]
    elif t in ('MeshBasicMaterial', 'LineBasicMaterial'): e['kind'] = 'basic'
    elif t == 'PointsMaterial': e['kind'] = 'points'
    elif t == 'SpriteMaterial': e['kind'] = 'sprite'
    elif t == 'ShaderMaterial':
        e['kind'] = 'gen'; e['prog'] = m['prog']
        for n, v in m['u'].items():
            if isinstance(v, (int, float)): e['u'].append(dict(n=n, v=[float(v)], tex=-1))
            elif isinstance(v, list): e['u'].append(dict(n=n, v=[float(x) for x in v], tex=-1))
    else: raise SystemExit('unknown ' + t)
    mats.append(e)
K = {'mesh': 0, 'lines': 1, 'points': 2, 'sprite': 3, 'mirror': 4}
draws = []
for x in d['draws']:
    draws.append(dict(k=K[x['k']], g=x['g'], m=x['m'], M=x['M'], s=x.get('s', 0), c=x.get('c', -1), ro=x.get('ro', 0), ic=x.get('ic', []), ext=1 if x.get('ext') else 0,
                      ctr=x.get('center', [.5, .5]), tint=x.get('col') or []))
geos = []
for g in d['geos']:
    A = g['attrs']; ex = A.get('seedA') or A.get('seed')
    geos.append(dict(pos=A['position']['o'], vn=A['position']['n'], nor=A['normal']['o'] if 'normal' in A else -1, uv=A['uv']['o'] if 'uv' in A else -1,
                     col=A['color']['o'] if 'color' in A else -1, colS=A['color']['s'] if 'color' in A else 0, ex=ex['o'] if ex else -1,
                     idx=g['idx']['o'] if 'idx' in g else -1, inum=g['idx']['n'] if 'idx' in g else 0))
# 同じ中身の画像は1枚にまとめる(Unity の読み込みが画像の枚数・大きさに比例して遅いため。v8 で 85枚→70枚、1.8億→0.8億画素)
import hashlib, os
TEXDIR = os.path.join(os.path.dirname(sys.argv[1]), 'tex'); _first = {}
def texfile(i):
    f = f"t{i}.png"; fp = os.path.join(TEXDIR, f)
    if not os.path.exists(fp): return f
    h = hashlib.md5(open(fp, 'rb').read()).hexdigest()
    if h in _first: os.remove(fp); return _first[h]
    _first[h] = f; return f
_old = None   # 画像の無い所(tools/export/raw の記録)から作り直す時は、前に作った scene.json.gz の画像の名前を使う(同じ画像をまとめた結果を保つ)
if not os.path.isdir(TEXDIR) and os.path.exists(out): _old = json.load(gzip.open(out))['texs']
texs = [dict(file=_old[t['id']]['file'] if _old else texfile(t['id']), wrapS=t['wrapS'], wrapT=t['wrapT'], rep=t['rep'], ofs=t['ofs'], srgb=1 if t['srgb'] else 0) for t in d['texs']]
lights = [dict(type=l['type'], col=l['color'], i=l['i'], p=l['p'], dist=l.get('dist', 0), decay=l.get('decay', 2), t=l.get('t', [0, 0, 0]), angle=l.get('angle', 0), pen=l.get('pen', 0), gnd=l.get('ground') or [0, 0, 0]) for l in d['lights']]
# ---- 2026-12-13 動く物: export.js の動きの記録(anim.json.gz)から、選んだ物(既定は天球儀 armi)だけ Unity の動きにする ----
# 使い方: to_unity.py scene.json 出力.gz [動かす物をカンマで。既定 armi]。記録は scene.json と同じ所の anim.json.gz
# Unity では、動く物ごとに「土台2つ(止まった行列を 回転・大きさ・回転 に分けた物)→ 動く物」を作り、その下に形を置く。
#   土台を2つにするのは、止まった行列に斜めのゆがみがあっても Unity の Transform で表せるようにするため(行列を回転×大きさ×回転に分ける)
import math, os
anims = []
AP = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), 'anim.json.gz')
# 2026-12-15 [色] 指示 20261215113800070「魚が動いてない」: 海の生き物(魚の群れ・水槽の小魚・クラゲ・クジラ・エイ)も動かす
# 2026-12-15 [2F〜7F] 指示 20261215121400071「看板の表示、動かなくなっている」: 入口の看板の輪の回転(sign、見本 script.js 826・1685 行)も動かす
#   指示 20261215121400075「カゴはアニメーションで動くはず」: エレベーター2台(カゴ・乗り場の扉・階の針、lift0・lift1、見本 1649・1677 行)も動かす
ON = set((sys.argv[3] if len(sys.argv) > 3 else 'armi,fish,aqf,drift,jelly,whale,manta,meteor,sign,lift0,lift1').split(','))
# 骨でまとめる群れ(Builder が群れと材質ごとに1つの SkinnedMeshRenderer にし、群れごとに Animator 1つで動かす。
#   1匹ずつ形と Animator を作ると、描く回数と Animator が千を超えて重いため)
SKIN = {'fish', 'aqf', 'jelly', 'whale', 'manta'}
# なめらかにつなぐ時に許す差(位置 m・四元数・大きさ)。小さい物ほど細かく
#   2026-12-15 1回目(魚 .01 m・向き .002・1本 32 刻みまで)はキーが 76 万個(魚 42 万・クラゲ 30 万)で多すぎた。Unity の読み込み時のキー減らしの既定
#   (回転 0.5 度・位置 0.5%、https://docs.unity3d.com/Manual/class-AnimationClip.html の Anim. Compression)にならい、四元数 .005(約 0.6 度)、
#   位置は魚 3 cm(長さ 20 cm ほど、窓の外を泳ぐ)・クラゲ 1 cm・水槽の小魚 5 mm(窓のすぐ向こう)にし、1本の長さの上限を外した
HTOL = {'fish': (.03, .005, .005), 'aqf': (.01, .01, .005), 'drift': (.005, .005, .005), 'jelly': (.01, .005, .005), 'whale': (.03, .005, .005), 'manta': (.03, .005, .005)}
import base64, array
def f32(b): a = array.array('f'); a.frombytes(base64.b64decode(b)); return a
def hreduce(ts, vs, tol):
    # 周期1回分(vs[-1] = vs[0])を、エルミート(Unity の曲線と同じ、傾きつき)でつないだ時の差が tol に収まるキーだけに減らす。返すのは (キーの番号, 傾き)
    #   次のキーは、合う所まで幅を倍々に広げ、合わなくなった所から二分で探す(1本が長いと 1 つずつ広げるのが遅いため)
    n = len(vs)
    if max(vs) - min(vs) < tol * .1: return [0, n - 1], [0.] * n
    sl = [0.] * n
    for i in range(1, n - 1): sl[i] = (vs[i+1] - vs[i-1]) / (ts[i+1] - ts[i-1])
    sl[0] = sl[n-1] = (vs[1] - vs[n-2]) / ((ts[1] - ts[0]) + (ts[n-1] - ts[n-2]))   # つなぎ目(周期の終わり = 始め)の傾き
    def fits(a, e):
        h = ts[e] - ts[a]
        for k in range(a + 1, e):
            u = (ts[k] - ts[a]) / h; u2 = u*u; u3 = u2*u
            y = (2*u3 - 3*u2 + 1)*vs[a] + (u3 - 2*u2 + u)*h*sl[a] + (-2*u3 + 3*u2)*vs[e] + (u3 - u2)*h*sl[e]
            if abs(y - vs[k]) > tol: return False
        return True
    keys = [0]; a = 0
    while a < n - 1:
        good, w = a + 1, 2
        while a + w < n and fits(a, a + w): good = a + w; w *= 2
        bad = min(a + w, n)   # good は合う、bad は合わない(か終わりの先)
        while bad - good > 1:
            m = (good + bad) // 2
            if fits(a, m): good = m
            else: bad = m
        keys.append(good); a = good
    return keys, sl
import collections as _co
ALT = _co.Counter()
def hchannels(rows, dt, grp):
    # rows: 時刻ごとの10個(位置 xyz・四元数 xyzw・大きさ xyz、見本の向き)。周期の終わり = 始めにそろえ、Unity の向き(z 反転)にしてキーを減らす
    n = len(rows); tp, tq, ts_ = HTOL.get(grp, (.005, .002, .002))
    for i in range(1, n):
        if sum(rows[i][3+k]*rows[i-1][3+k] for k in range(4)) < 0: rows[i] = rows[i][:3] + [-x for x in rows[i][3:7]] + rows[i][7:]
    qsg = 1 if sum(rows[-1][3+k]*rows[0][3+k] for k in range(4)) >= 0 else -1
    rows[-1] = [rows[0][c]*(qsg if 3 <= c <= 6 else 1) for c in range(10)]
    t = [i*dt for i in range(n)]; ch = []
    for c in range(10):
        sgn = -1 if c in (2, 3, 4) else 1
        v = [sgn*r[c] for r in rows]
        ks, sl = hreduce(t, v, tp if c < 3 else tq if c < 7 else ts_)
        ALT[grp] += len(hreduce(t, v, 2*tp if c < 3 else 2*tq if c < 7 else 2*ts_)[0])   # 見当: 許す差を倍にした時のキーの数(大きさが足りない時の次の手を決めるため)
        ch.append(dict(t=[t[k] for k in ks], v=[round(v[k], 6) for k in ks], s=[round(sl[k], 6) for k in ks]))
    return ch
def trs16(M):
    # 4x4(行ごと)→ 見本の向きの 位置・四元数・大きさ
    R = [row[:3] for row in M[:3]]; sc = [math.sqrt(sum(R[r][c]**2 for r in range(3))) for c in range(3)]
    if det3(R) < 0: sc[0] = -sc[0]
    Rn = [[R[r][c]/(sc[c] if abs(sc[c]) > 1e-12 else 1.) for c in range(3)] for r in range(3)]
    return [M[0][3], M[1][3], M[2][3]] + quat(Rn) + sc
def m4(e): return [[e[c*4+r] for c in range(4)] for r in range(4)]          # 見本の列の順16個 → 行ごと
def e16(m): return [m[r][c] for c in range(4) for r in range(4)]           # 行ごと → 列の順16個
def mm(a, b): return [[sum(a[r][k]*b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]
def inv(m):
    a = [row[:] + [1. if i == j else 0. for j in range(4)] for i, row in enumerate(m)]
    for c in range(4):
        p = max(range(c, 4), key=lambda r: abs(a[r][c])); a[c], a[p] = a[p], a[c]; d = a[c][c]
        a[c] = [v/d for v in a[c]]
        for r in range(4):
            if r != c: f = a[r][c]; a[r] = [x - f*y for x, y in zip(a[r], a[c])]
    return [row[4:] for row in a]
FZ = [[1,0,0,0],[0,1,0,0],[0,0,-1,0],[0,0,0,1]]
I4 = [[1. if i == j else 0. for j in range(4)] for i in range(4)]
def det3(a): return a[0][0]*(a[1][1]*a[2][2]-a[1][2]*a[2][1])-a[0][1]*(a[1][0]*a[2][2]-a[1][2]*a[2][0])+a[0][2]*(a[1][0]*a[2][1]-a[1][1]*a[2][0])
def svd3(A):
    # A = U diag(sg) V^T(U・V は回転)。A^T A の固有値をヤコビ法で
    B = [[sum(A[k][i]*A[k][j] for k in range(3)) for j in range(3)] for i in range(3)]; V = [[1. if i == j else 0. for j in range(3)] for i in range(3)]
    for _ in range(60):
        p, q = max(((0, 1), (0, 2), (1, 2)), key=lambda t: abs(B[t[0]][t[1]]))
        if abs(B[p][q]) < 1e-15: break
        th = .5*math.atan2(2*B[p][q], B[q][q]-B[p][p]); c, s_ = math.cos(th), math.sin(th)
        J = [[1. if i == j else 0. for j in range(3)] for i in range(3)]; J[p][p] = c; J[q][q] = c; J[p][q] = s_; J[q][p] = -s_
        B = [[sum(J[k][i]*B[k][l]*J[l][j] for k in range(3) for l in range(3)) for j in range(3)] for i in range(3)]
        V = [[sum(V[i][k]*J[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    sg = [math.sqrt(max(B[i][i], 0.)) for i in range(3)]
    if det3(V) < 0: V = [[-V[i][0], V[i][1], V[i][2]] for i in range(3)]
    U = [[sum(A[i][k]*V[k][j] for k in range(3))/(sg[j] if sg[j] > 1e-12 else 1.) for j in range(3)] for i in range(3)]
    if det3(U) < 0: U = [[-U[i][0], U[i][1], U[i][2]] for i in range(3)]; sg[0] = -sg[0]
    return U, sg, V
def quat(R):
    t = R[0][0]+R[1][1]+R[2][2]
    if t > 0: s_ = math.sqrt(t+1)*2; return [(R[2][1]-R[1][2])/s_, (R[0][2]-R[2][0])/s_, (R[1][0]-R[0][1])/s_, s_/4]
    i = max(range(3), key=lambda k: R[k][k]); j, k = (i+1) % 3, (i+2) % 3
    s_ = math.sqrt(1+R[i][i]-R[j][j]-R[k][k])*2; q = [0, 0, 0, 0]
    q[i] = s_/4; q[j] = (R[j][i]+R[i][j])/s_; q[k] = (R[k][i]+R[i][k])/s_; q[3] = (R[k][j]-R[j][k])/s_; return q
anchor = {}
if os.path.exists(AP):
    A = json.load(gzip.open(AP)); W = A['W']; D = A['D']
    act = {e['nid']: e for e in A['nodes'] if e['grp'] in ON}
    order = sorted(act.values(), key=lambda e: len(e['up']))
    idx = {}
    for e in order:
        par = next((u for u in e['up'] if u in act), None)
        Wp = m4(W[str(e['pa'])]) if str(e['pa']) in W else I4
        S = mm(inv(m4(W[str(par)])), Wp) if par is not None else Wp
        S = mm(mm(FZ, S), FZ)   # Unity の向き(z 反転)にした止まった行列
        Uq, sg, V = svd3([row[:3] for row in S[:3]])
        Vt = [[V[j][i] for j in range(3)] for i in range(3)]
        ch = []
        if e.get('full'):   # 周期の無い物: 記録の全部を1周に(export.js の FULL)
            y = f32(e['b64']); rows = [list(y[i*10:i*10+10]) for i in range(len(y)//10)]
            ch = hchannels(rows, e['step']*D, e['grp'])
        # 四元数は q と -q が同じ向き。周期の終わりが始めの -1 倍なら、終わりを「始め × -1」にそろえる(つなぎ目は Unity が 0 秒に戻すので跳ばない)
        qd = 1 if e.get('full') else sum(e['ch'][c]['v'][-1]*e['ch'][c]['v'][0] for c in range(3, 7)); qsg = 1 if qd >= 0 else -1
        for c, x in enumerate([] if e.get('full') else e['ch']):
            sgn = -1 if c in (2, 3, 4) else 1   # 位置の z、四元数の x・y を反転(z 反転した Unity の向き)
            v = [sgn*a for a in x['v']]
            if x['k'][-1] == e['p']: v[-1] = v[0]*(qsg if 3 <= c <= 6 else 1)   # 周期の終わり = 始め(つなぎ目で跳ばない)
            ch.append(dict(t=[k*D for k in x['k']], v=v))
        # 2026-12-14 [2F〜7F] r41: 記録は「動く物を探す」30 秒の後から始まるので、記録の始め(v[0])は見本の止めた形(書き出した瞬間)と違う。
        #   書き出した瞬間の行列 W から、親から見た位置・向き・大きさを出し、Unity の最初の形(p0)にする(見本は 10 秒で止め、天球儀は dt で回るので最初の形のまま)
        p0 = None
        if str(e['nid']) in W:
            M = mm(inv(Wp), m4(W[str(e['nid'])]))
            R = [row[:3] for row in M[:3]]; sc = [math.sqrt(sum(R[r][c]**2 for r in range(3))) for c in range(3)]
            if det3(R) < 0: sc[0] = -sc[0]
            Rn = [[R[r][c]/(sc[c] if abs(sc[c]) > 1e-12 else 1.) for c in range(3)] for r in range(3)]
            q = quat(Rn)
            if sum(q[i]*ch[3+i]['v'][0] for i in range(4)) < 0: q = [-x for x in q]   # 記録の四元数と同じ側にそろえる(q と -q は同じ向き)
            p0 = [M[0][3], M[1][3], -M[2][3], -q[0], -q[1], q[2], q[3], sc[0], sc[1], sc[2]]   # z 反転(位置の z、四元数の x・y)
        idx[e['nid']] = len(anims)
        anims.append(dict(par=idx[par] if par is not None else -1, bp=[S[0][3], S[1][3], S[2][3]], bq=quat(Uq), bs=sg, cq=quat(Vt), len=e['p']*D, grp=e['grp'], nid=e['nid'], ch=ch, sk=1 if e['grp'] in SKIN else 0, **({'p0': p0} if p0 else {})))
    for k, u in A['up'].items():
        a = next((x for x in u if x in act), None)
        if a is not None: anchor[int(k)] = a
    for i, x in enumerate(d['draws']):
        a = anchor.get(x.get('nd', -1))
        if a is None or x['k'] == 'mirror': continue
        draws[i]['an'] = idx[a]; draws[i]['M'] = e16(mm(inv(m4(W[str(a)])), m4(x['M'])))   # 動く物から見た置き場所
    # ---- 並べた形(InstancedMesh、魚の群れ・水槽の小魚): 1匹ずつ動く物にする。行列(上3行)の記録を 位置・向き・大きさ に分ける ----
    #   水槽の小魚は見本で名前の無い並べた形(grp other)なので、全部の匹に周期がある 64 匹以下の物を aqf とする(星・泡は周期の無い匹がある)
    byii = {}
    for i, x in enumerate(d['draws']):
        if x.get('ii') is not None: byii.setdefault((x.get('nd'), x['ii']), []).append(i)
    for e in A['inst']:
        g = e['grp']
        # 2026-12-27 [2F〜7F] 総点検 r10(docs/debug/inspect/2026-12-23-4c92657-r10/inspect_all.tsv#L596): ここで aqf と呼んでいた物は小魚でなく、6F の上で浮き沈みする飾りや星だった
        #   (生き物として数えられ「当たり判定の中の生き物」になる)。本当の小魚は export.js が window.__AQF に aqf と名を付けるので、こちらは生き物でない drift にする
        if g == 'other' and e['n'] <= 64 and all(x['p'] > 0 for x in e['per']): g = 'drift'
        if g not in ON: continue
        Wb = m4(W[str(e['nid'])]); S = mm(mm(FZ, Wb), FZ); Uq, sg, V = svd3([row[:3] for row in S[:3]]); Vt = [[V[j][i] for j in range(3)] for i in range(3)]
        y = f32(e['b64']); nm = 0
        for j, pp in enumerate(e['per']):
            if pp['p'] <= 0 or (e['nid'], j) not in byii: continue
            o = pp['o']; rows = []
            for r in range(pp['p'] + 1):
                a = y[o + r*12:o + r*12 + 12]
                rows.append(trs16([[a[0], a[3], a[6], a[9]], [a[1], a[4], a[7], a[10]], [a[2], a[5], a[8], a[11]], [0, 0, 0, 1]]))
            ch = hchannels(rows, e['dt'], g)
            di = byii[(e['nid'], j)]; Md = m4(d['draws'][di[0]]['M'])
            q0 = trs16(mm(inv(Wb), Md))
            if sum(q0[3+k]*ch[3+k]['v'][0]*(-1 if k < 2 else 1) for k in range(4)) < 0: q0 = q0[:3] + [-x for x in q0[3:7]] + q0[7:]
            p0 = [q0[0], q0[1], -q0[2], -q0[3], -q0[4], q0[5], q0[6], q0[7], q0[8], q0[9]]
            for i in di: draws[i]['an'] = len(anims); draws[i]['M'] = e16(I4)   # 形は動く物そのものの場所(並べた1匹の行列 = 動く物)
            anims.append(dict(par=-1, bp=[S[0][3], S[1][3], S[2][3]], bq=quat(Uq), bs=sg, cq=quat(Vt), len=pp['p']*e['dt'], grp=g, nid=-1, ch=ch, sk=1, p0=p0)); nm += 1
        print(f'並べた形を動かす: {g} {nm} 匹')
    # 2026-12-23 [2F〜7F] 指示 20261223070500223「死んだ魚」: 見本で動くのに名前が無く(grp other)、Unity で止めたまま置く並べた形があれば書き出しを止める
    #   (3F〜6F の丸い水槽の小魚 256 匹が other のまま止まって置かれていた。動く並べた形は export.js の lab で名前を付けるか、上の aqf の決まりに入れる)
    still = [f"{e['grp']}:{e['n']}個(周期あり {sum(1 for x in e['per'] if x['p'] > 0)})" for e in A['inst'] if (e['grp'] == 'other' and not (e['n'] <= 64 and all(x['p'] > 0 for x in e['per']))) or (e['grp'] in ON and any(x['p'] <= 0 for x in e['per']))]
    if still: sys.exit('動くのに Unity で止めたまま置く並べた形がある: ' + ' '.join(still) + '(export.js の lab で名前を付けて ON に入れる)')
    # ---- 2026-12-15 [色] 指示 20261215121400073「流れ星はどこ行った」: 流れ星(script.js 1266〜1279 行)。export.js ⑥ の記録(頂点4つ・濃さ、30 コマ/秒、120 秒)から、
    #   1×1 の板の 位置(真ん中)・向き(長さの向き x・幅の向き y)・大きさ(長さ・幅) と 濃さ にする。出ていない間は濃さ 0(位置・向きの間はつながっても見えない)
    MT = A.get('meteor')
    if MT and 'meteor' in ON:
        mdt = MT['dt']; LM = MT['len']; nm = nl = 0
        MTOL = [.05, .05, .05, .0005, .0005, .0005, .0005, .05, .005, 1e-6, .005]   # 位置 m(900 m 先)・四元数・大きさ(長さ・幅)・濃さ
        def met_pose(r):
            v = [r[0:3], r[3:6], r[6:9], r[9:12]]
            tl = [(v[0][i]+v[3][i])/2 for i in range(3)]; hd = [(v[1][i]+v[2][i])/2 for i in range(3)]; sv = [(v[2][i]-v[1][i])/2 for i in range(3)]
            X = [hd[i]-tl[i] for i in range(3)]; L_ = math.sqrt(sum(x*x for x in X)) or 1e-4; xh = [x/L_ for x in X]
            dp = sum(sv[i]*xh[i] for i in range(3)); sv = [sv[i]-dp*xh[i] for i in range(3)]; W_ = math.sqrt(sum(x*x for x in sv)) or 1e-4; yh = [x/W_ for x in sv]
            zh = [xh[1]*yh[2]-xh[2]*yh[1], xh[2]*yh[0]-xh[0]*yh[2], xh[0]*yh[1]-xh[1]*yh[0]]
            fz = (1, 1, -1); Rm = [[(xh, yh, zh)[c][r_]*fz[r_]*fz[c] for c in range(3)] for r_ in range(3)]   # 列 = x・y・z の向き、z 反転(F R F)
            c = [(tl[i]+hd[i])/2 for i in range(3)]
            return [c[0], c[1], -c[2]] + quat(Rm) + [max(L_, 1e-3), 2*W_, 1.] + [r[12]]
        def lreduce(T, V, tol):   # 直線でつないで tol 以内に収まる間のキーを外す
            keep = [0]; i = 0; n = len(T)
            while i < n-1:
                j = i+1
                while j+1 < n and all(abs(V[i]+(V[j+1]-V[i])*(T[m]-T[i])/(T[j+1]-T[i])-V[m]) <= tol for m in range(i+1, j+1)): j += 1
                keep.append(j); i = j
            return [T[k] for k in keep], [V[k] for k in keep]
        for k, nid in enumerate(MT['nid']):
            lives = MT['lives'][k]
            if not lives: continue
            T = []; R = []
            for lf in lives:
                rows = [met_pose(r) for r in lf['r']]; t0 = lf['f0']*mdt
                T.append(t0-mdt); R.append(rows[0][:10]+[0.])
                for j, r in enumerate(rows): T.append(t0+j*mdt); R.append(r)
                T.append(t0+len(rows)*mdt); R.append(rows[-1][:10]+[0.])
            T = [0.]+T+[LM]; R = [R[0][:10]+[0.]]+R+[R[0][:10]+[0.]]   # 0 秒と終わりは同じ形・濃さ 0(1周でつながる)
            for i in range(1, len(R)):
                if sum(R[i][3+c]*R[i-1][3+c] for c in range(4)) < 0: R[i][3:7] = [-x for x in R[i][3:7]]
            chs = [lreduce(T, [r[c] for r in R], MTOL[c]) for c in range(11)]
            for i, x in enumerate(d['draws']):
                if x.get('nd') == nid: draws[i]['an'] = len(anims); draws[i]['M'] = e16(I4)
            anims.append(dict(par=-1, bp=[0., 0., 0.], bq=[0., 0., 0., 1.], bs=[1., 1., 1.], cq=[0., 0., 0., 1.], len=LM, grp='meteor', nid=nid,
                              ch=[dict(t=a, v=b) for a, b in chs[:10]], sk=0, al=dict(t=chs[10][0], v=chs[10][1]), p0=R[0][:10]))
            nm += 1; nl += len(lives)
        print(f"流れ星: 板 {nm} 枚・{LM:.0f} 秒に {nl} 本・キー {sum(len(c['t']) for a in anims if a['grp'] == 'meteor' for c in a['ch'] + [a['al']])}")
        if nm != 4 or nl < 20: sys.exit(f'流れ星の記録が少ない: 板 {nm} 枚・{nl} 本(見本は 4 枚、3〜10 秒ごと)')
    # ---- 骨でまとめる群れは、周期の近い物(3% 以内)を同じ長さにそろえる(Animator の層を減らす。速さが 3% 以内で変わるだけ) ----
    for g in sorted({a['grp'] for a in anims if a.get('sk')}):
        L_ = sorted({a['len'] for a in anims if a['grp'] == g}); bk = []
        for x in L_:
            if bk and x <= bk[-1][0]*1.03: bk[-1].append(x)
            else: bk.append([x])
        mp = {x: sum(b)/len(b) for b in bk for x in b}
        for a in anims:
            if a['grp'] != g: continue
            f = mp[a['len']]/a['len']
            if abs(f - 1) > 1e-9:
                for c in a['ch']:
                    c['t'] = [t*f for t in c['t']]
                    if 's' in c: c['s'] = [v/f for v in c['s']]
                a['len'] = mp[a['len']]
        print(f"動きの層 {g}: {len(bk)} 種類の長さ {[round(sum(b)/len(b), 1) for b in bk][:12]}・キー {sum(len(c['t']) for a in anims if a['grp'] == g for c in a['ch'])}")
    print('許す差を倍にした時のキー:', dict(ALT))
    nk = sum(len(c['t']) for a in anims for c in a['ch'])
    print('動かす物:', ','.join(sorted(ON)), '→', len(anims), '個', '形', sum(1 for x in draws if x.get('an', -1) >= 0), '個', f'・キー全部 {nk}(見当 {nk*20/1e6:.1f} MB、1 キー 20 バイトで)')
    # 2026-12-27 [2F〜7F] 指示 20261223070500223 のミス: 小魚を動かす直し(r95)で、動きのキーが 56.8 万 → 143 万(見当 11.4 → 28.6 MB)に増えたのを見ずに予約表に積んだ
    #   (尾びれの速い揺れ 0.7〜1 秒を 0.25 秒ごとの記録で写せず、周期も 200π 秒まで伸びた)。キーの上限を超えたら書き出しを止める。上げる時は理由と本人の言葉を書く
    KEYMAX = 700000   # 2026-12-27 main 567,779 + 小魚の見当 約 8.5 万 + 余り
    if nk > KEYMAX: sys.exit(f'動きのキーが上限を超えた: {nk} > {KEYMAX}(見当 {nk*20/1e6:.1f} MB)。層ごとのキーの数(上の「動きの層」)を見て、多い物を減らす')
# ---- 2026-12-15 [色] 指示 20261215113800070「魚が動いてない」: どの動く物をどう Unity の動きにするか決めるための数(書き出しの記録に出すだけ。形は変えない) ----
if os.path.exists(AP):
    import base64, collections
    st = collections.defaultdict(lambda: dict(n=0, keys=0, per=collections.Counter(), stuck=0))
    for e in A['nodes']:
        g = st[e['grp']]; g['n'] += 1; g['keys'] += sum(len(c['k']) for c in e.get('ch', [])); g['per'][round(e['p']*D, 1)] += 1
    for e in A['stuck']: st[e['grp']]['stuck'] += 1
    for k, g in sorted(st.items()):
        print(f"動きの数 {k}: 周期あり {g['n']} 個・キー {g['keys']}・周期なし {g['stuck']}・周期(秒)の種類 {len(g['per'])} 多い順 {g['per'].most_common(6)}")
    for e in A['inst']:
        pp = [x['p'] for x in e['per']]; ok = [x for x in pp if x > 0]
        print(f"並べた形 {e['grp']} {e['n']}個: 周期あり {len(ok)}・周期(秒) 最小 {min(ok)*e['dt'] if ok else 0:.1f} 最大 {max(ok)*e['dt'] if ok else 0:.1f} 種類 {len(set(ok))} 記録の点 {sum(x+1 for x in ok)}")
    print('記録の長さ', round(A['L'], 1), '秒・刻み', round(D, 4), '秒')
for x in draws: x.setdefault('an', -1)
# 2026-12-15 [2F〜7F] 指示 20261215121400071: 見本の模様のずれ(看板の文字・矢印、ticker・売店の LED など。script.js 1685 行で毎こま offset を足す)を、
#   画像ごとの速さ(1秒あたりの uv のずれ)として渡す。Builder が材質の _MainTexScroll などに入れ、シェーダーが時間でずらす(Animator は使わない)
if os.path.exists(AP):
    nsc = 0
    for sc in A.get('scroll', []):
        if sc['lin'] and 0 <= sc['tex'] < len(texs) and (sc['sp'][0] or sc['sp'][1]):
            texs[sc['tex']]['scr'] = [sc['sp'][0], sc['sp'][1]]; nsc += 1
    kinds = _co.Counter(m['kind'] for m in mats for k in ('map', 'emap', 'amap') if m[k] >= 0 and 'scr' in texs[m[k]])
    print(f'模様のずれ: 画像 {nsc} 枚・材質の種類 {dict(kinds)}(直線でない物 {sum(1 for sc in A.get("scroll", []) if not sc["lin"])} 枚は動かさない)')
print(f"凹凸・粗さ・金属の絵: 材質 {sum(1 for m in mats if max(m['nmap'], m['rmap'], m['mmap']) >= 0)} 個(指示 20261220185500154)")
# 霧の濃さ .016 は宇宙ホテルの見本の 1F の霧(script.js 1687 行)。新しいワールドは見本の霧のまま(無ければ 0)
FOGD = .016 if _W == "space-hotel" else float(d['fog'].get('density') or 0)
U = dict(geos=geos, mats=mats, draws=draws, texs=texs, lights=lights, fogCol=d['fog']['color'], fogD=FOGD, anim=anims)
with gzip.open(out, 'wt') as f: json.dump(U, f, separators=(',', ':'))
print('ok', len(geos), len(mats), len(draws))
