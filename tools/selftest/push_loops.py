# 7t. workflow の「取り込んで push」の繰り返しは、食い違ったら rebase を戻し、push できなければ失敗にする。追記だけの記録は union で取り込む
# (2026-12-15 [色] r59: runs.log の食い違いで rebase が途中で止まり、残りの回も止まって結果が消えたのに、unity-diag は成功になった)
import sys,glob,os,re
root=sys.argv[1]; bad=[]
for p in sorted(glob.glob(os.path.join(root,'.github/workflows/*.yml'))):
    s=open(p,encoding='utf-8').read()
    for m in re.finditer(r'^[^\n#]*for i in [^\n]*git pull[^\n]*$',s,re.M):
        l=m.group(0)
        if 'rebase --abort' not in l: bad.append(f'{os.path.basename(p)}: 食い違った時に rebase --abort が無い')
        if not re.search(r'ok=1',l) or not re.search(r'\[ "\$ok" = 1 \] \|\| \{[^\n]*exit 1',s[m.end():m.end()+300]): bad.append(f'{os.path.basename(p)}: push できなかった時に失敗にしていない')
ga=os.path.join(root,'.gitattributes'); g=open(ga,encoding='utf-8').read() if os.path.exists(ga) else ''
for f in ['docs/debug/ci/runs.log','docs/worklog.md']:
    if not re.search(r'^'+re.escape(f)+r'\s+merge=union',g,re.M): bad.append(f'.gitattributes: {f} が merge=union でない')
print('取り込んで push する繰り返し:', '・'.join(bad) if bad else 'みな食い違いを戻し、push できなければ失敗にする・記録は union')
sys.exit(1 if bad else 0)
