# 「入れた」「入った」と書くのは、確かめた結果が出てから(2026-12-15 [色]、コーディネーターから)。
# 起きたこと: Builder に BGM を足しただけで status に「✓ 曲を Unity に入れた」と書き、回4 の 26.0 MB を見たメインが「曲入り」と伝えた。
#   実は GitHub の Unity に Audio フォルダが写っておらず、回5 の報告「音: なし」で入っていないと分かった。
# 決まり: docs/worklog.md の 2026-12-15 09:20 からの行で「入れた・入った・入っている・置いた」と書くなら、同じ行に
#   「確かめ:」と、結果の場所(docs/debug/…)か数(N 個・N 行・N MB・N 秒)を書く。まだ確かめていないなら「未確かめ」と書く。
# 使い方: python3 -I tools/selftest/claim_check.py <リポジトリ>
import sys, os, re
root = sys.argv[1]; p = os.path.join(root, 'docs/worklog.md'); FROM = '2026-12-15 09:20'
bad = []; n = 0
for i, l in enumerate(open(p, encoding='utf-8').read().splitlines(), 1):
    m = re.match(r'^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2})', l)
    if not m or m.group(1) < FROM: continue
    if not re.search(r'入れた|入った|入っている|置いた', l): continue
    n += 1
    if '未確かめ' in l: continue
    c = l.split('確かめ:', 1)
    if len(c) < 2 or not re.search(r'docs/debug/|\d+(\.\d+)?\s*(個|行|MB|KB|秒)', c[1]):
        bad.append(f'docs/worklog.md {i}行: 「入れた・入った・置いた」と書いたのに「確かめ:」と結果(docs/debug/… か数)が無い')
for b in bad: print(b)
print(f'「入れた」の行 {n} 個・確かめが無い物 {len(bad)} 個')
sys.exit(1 if bad else 0)
