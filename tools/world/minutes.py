# GitHub Actions の分(ぶん)を見積もり、残りより多い push を止める(2026-12-15 [道具]: GitHub から「月 2,000 分のうち 1,809 分 使用」のメール。
#   ユーザーの指示(メイン経由)「今後の回は Actions の分も最小に」「残り分が足りない時は回さない」)。標準のライブラリと gh だけ。
# 分の数え方(見当): job ごとに分を切り上げて足す(GitHub の資料は切り上げを書いていない。多めに見る側)。runner は全部 ubuntu-latest。
#   python3 tools/world/minutes.py REPO --check ARGS…     push.sh が push の前に呼ぶ。ARGS は git push の引数(main に入る時だけ数える)
#   python3 tools/world/minutes.py REPO --files a,b --msg "…" --main   どの workflow が何分走るかを出す(自己テスト用)
#   python3 tools/world/minutes.py REPO --run RUN_ID      その回の job の分の合計(要約が使う)
#   python3 tools/world/minutes.py REPO --left            残りの見当
import json, math, os, re, subprocess, sys, datetime as D
REPO = sys.argv[1]; A = sys.argv[2:]
LEDGER = os.path.join(REPO, 'docs/actions-minutes.md')
MARGIN = 20   # 見積もりのずれと、ほかのリポジトリの分のための余り

def ledger():
    s = open(LEDGER, encoding='utf-8').read()
    m = re.findall(r'^基準: (\S+) 使用 (\d+) 分 / (\d+) 分', s, re.M)
    if not m: sys.exit('docs/actions-minutes.md に「基準: 時刻 使用 N 分 / M 分」の行が無い')
    t, used, total = m[-1]
    avg = {k: float(v) for k, v in re.findall(r'^\| (\S+) \| ([\d.]+) \|', s, re.M)}
    return D.datetime.fromisoformat(t.replace('Z', '+00:00')), int(used), int(total), avg

def gh(path):
    return json.loads(subprocess.check_output(['gh', 'api', path], stderr=subprocess.DEVNULL))

def run_minutes(rid):
    js = gh(f'repos/{SLUG}/actions/runs/{rid}/jobs?per_page=100')['jobs']; n = 0
    for j in js:
        if j.get('started_at') and j['conclusion'] != 'skipped':
            a = D.datetime.fromisoformat(j['started_at'].replace('Z', '+00:00'))
            b = D.datetime.fromisoformat(j['completed_at'].replace('Z', '+00:00')) if j.get('completed_at') else D.datetime.now(D.timezone.utc)
            n += math.ceil(max(1, (b - a).total_seconds()) / 60)
    return n

def slug():
    u = subprocess.run(['git', '-C', REPO, 'remote', 'get-url', 'origin'], capture_output=True, text=True).stdout.strip()
    m = re.search(r'github\.com[:/]([^/]+/[^/.]+)', u) or re.search(r'/git/([^/]+/[^/.]+)', u)
    return m.group(1) if m else 'toriyaki333/cluster-space-hotel'
SLUG = slug()

def left():
    base, used, total, _ = ledger(); since = 0; note = ''
    try:
        rs = gh(f'repos/{SLUG}/actions/runs?per_page=100&created=>={base.strftime("%Y-%m-%dT%H:%M:%SZ")}')['workflow_runs']
        since = sum(run_minutes(r['id']) for r in rs)
    except Exception as e:
        note = '(基準の後の分は読めず、基準の値だけ)'
    return total - used - since, f'残り {total - used - since} 分 = {total} - 基準 {used}({base:%m-%d %H:%M}Z) - その後このリポジトリ {since}{note}'

def glob_re(p):
    r = ''; i = 0
    while i < len(p):
        if p.startswith('**', i): r += '.*'; i += 2
        elif p[i] == '*': r += '[^/]*'; i += 1
        else: r += re.escape(p[i]); i += 1
    return re.compile(r + '$')

def triggers():
    # 各 workflow の on.push(branches・paths)。yaml が無い時は止める(見積もれないまま回さない)
    import yaml, glob
    out = []
    for f in sorted(glob.glob(os.path.join(REPO, '.github/workflows/*.yml'))):
        y = yaml.safe_load(open(f, encoding='utf-8')); on = y.get(True, y.get('on')) or {}
        if isinstance(on, list): on = {k: {} for k in on}
        if not isinstance(on, dict) or 'push' not in on: continue
        p = on['push'] or {}
        out.append((os.path.basename(f)[:-4], p.get('branches'), p.get('paths')))
    return out

def run_env_estimate(avg):
    t = open(os.path.join(REPO, 'tools/world/run.env'), encoding='utf-8').read()
    st = [s for s in (re.search(r'^STEPS=(.*)$', t, re.M).group(1)).split(',') if s]
    pl = [s for s in (re.search(r'^PLATFORMS=(.*)$', t, re.M).group(1)).split(',') if s]
    n = avg.get('world-pipeline', 3)
    for s in st: n += avg.get('段:' + s, 10) * (len(pl) if s == 'check' else 1)
    return n, f'world-pipeline 段 {",".join(st) or "なし"}・向け {len(pl)}'

def estimate(files, msg, main):
    _, _, _, avg = ledger()
    if re.search(r'\[(skip ci|ci skip|no ci|skip actions|actions skip)\]', msg): return 0, ['[skip ci] なので 0 分']
    if not main: return 0, ['main に入らないので 0 分']
    tot = 0; lines = []
    for name, br, paths in triggers():
        if br and 'main' not in br: continue
        if paths:
            pos = [glob_re(x) for x in paths if not x.startswith('!')]; neg = [glob_re(x[1:]) for x in paths if x.startswith('!')]
            hit = [f for f in files if any(r.match(f) for r in pos) and not any(r.match(f) for r in neg)]
            if not hit: continue
        if name == 'world-pipeline': n, why = run_env_estimate(avg)
        else: n, why = avg.get(name, 15), name
        tot += n; lines.append(f'{why}: {n:g} 分')
    return tot, lines

if A[:1] == ['--run']: print(run_minutes(A[1])); sys.exit(0)
if A[:1] == ['--left']: print(left()[1]); sys.exit(0)
if A[:1] == ['--files']:
    files = A[1].split(','); msg = A[A.index('--msg') + 1] if '--msg' in A else ''
    n, ls = estimate(files, msg, '--main' in A); print('\n'.join(ls)); print(f'見込み {n:g} 分'); sys.exit(0)
if A[:1] == ['--check']:
    args = A[1:]; main = any(re.search(r'(^|:)(refs/heads/)?main$', x) for x in args) or (not args and subprocess.run(['git', '-C', REPO, 'rev-parse', '--abbrev-ref', 'HEAD'], capture_output=True, text=True).stdout.strip() == 'main')
    rng = 'origin/main..HEAD'
    cs = subprocess.run(['git', '-C', REPO, 'rev-list', '--reverse', rng], capture_output=True, text=True).stdout.split()
    tot = 0; ls = []
    for c in cs:
        msg = subprocess.run(['git', '-C', REPO, 'log', '-1', '--format=%B', c], capture_output=True, text=True).stdout
        fs = subprocess.run(['git', '-C', REPO, 'diff-tree', '--no-commit-id', '--name-only', '-r', c], capture_output=True, text=True).stdout.split()
        n, l = estimate(fs, msg, main); tot += n; ls += [f'{c[:7]} {x}' for x in l]
    # GitHub は1回の push で最後のコミットの変更をまとめて見るので、コミットごとの合計は多めの見当
    if tot == 0: print('Actions の見込み: 0 分'); sys.exit(0)
    L, why = left()
    print('Actions の見込み:', f'{tot:g} 分', '/', why); [print('  ' + x) for x in ls]
    if os.environ.get('MINUTES_LEFT'): L = int(os.environ['MINUTES_LEFT'])
    if tot > L - MARGIN: print(f'止める: 見込み {tot:g} 分が 残り {L} - 余り {MARGIN} を超える。[skip ci] にするか、段・向けを減らすか、ユーザーに聞く'); sys.exit(1)
    sys.exit(0)
sys.exit('使い方: --check / --files / --run / --left')
