# 4項目(SpaceHotelFloors.cs の頭の式)で docs/debug/ci の回の A・a を見本(docs/ref)と比べる。使い方: python3 -I tools/postfit/four.py docs/debug/ci/<回> 04,r07,...
import sys,glob,numpy as np
from PIL import Image
import os; R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
def load(p,w,h): return np.asarray(Image.open(p).convert('RGB').resize((w,h),Image.BILINEAR),float)
def L(a): return a@[.2126,.7152,.0722]
def edges(p):
    g=np.log1p(L(load(p,160,90)))
    gx=np.zeros_like(g); gy=np.zeros_like(g)
    gx[1:-1,1:-1]=(g[:-2,2:]+2*g[1:-1,2:]+g[2:,2:])-(g[:-2,:-2]+2*g[1:-1,:-2]+g[2:,:-2])
    gy[1:-1,1:-1]=(g[2:,:-2]+2*g[2:,1:-1]+g[2:,2:])-(g[:-2,:-2]+2*g[:-2,1:-1]+g[:-2,2:])
    return np.hypot(gx,gy)
def corr(a,b):
    a=a-a.mean(); b=b-b.mean(); d=np.sqrt((a*a).sum()*(b*b).sum()); return (a*b).sum()/d if d else 0
def four(u,r):
    eu,er=edges(u),edges(r); shape=corr(eu,er)
    A=load(u,800,450); B=load(r,800,450)
    col=np.mean([np.abs(A[i*150:(i+1)*150,j*200:(j+1)*200].reshape(-1,3).mean(0)-B[i*150:(i+1)*150,j*200:(j+1)*200].reshape(-1,3).mean(0)).mean() for i in range(3) for j in range(4)])
    br=L(A).mean()-L(B).mean()
    best=(-2,0,0)
    for dy in range(-6,7):
        for dx in range(-6,7):
            c=corr(np.roll(np.roll(eu,dy,0),dx,1)[6:-6,6:-6],er[6:-6,6:-6]); best=max(best,(c,dx*5,dy*5))
    cu=np.array([[eu[i*22:(i+1)*22,j*20:(j+1)*20].mean() for j in range(8)] for i in range(4)]); cr=np.array([[er[i*22:(i+1)*22,j*20:(j+1)*20].mean() for j in range(8)] for i in range(4)])
    m=(cu.mean()+cr.mean())/2; mx=np.maximum(cu,cr); mn=np.minimum(cu,cr)
    obj=int(((mx>=2*mn)&(mx>=m)).sum())
    return shape,col,br,(best[1],best[2]),obj
D=R+sys.argv[1]; M={'04':'11','10':'10','12':'12'}
tot={'A':[], 'a':[]}
for u in sys.argv[2].split(','):
    no=M.get(u,u[1:]); r=(glob.glob(R+f'docs/ref/{no}_*.jpg') or glob.glob(R+f'docs/ref/extra/{no}_*.jpg'))[0]
    line=[]
    for k,s in (('A','そのまま'),('a','設定1')):
        f=glob.glob(D+f'/{u}_{k}_*.jpg')[0]; v=four(f,r); tot[k].append(v)
        line.append(f'{k} 形{v[0]:.2f} 色{v[1]:5.2f} 明るさ{v[2]:+6.2f} ずれ{v[3]} 物{v[4]}')
    print(f'{u}: '+' | '.join(line))
for k in tot:
    t=tot[k]; print(k,'平均: 形',round(np.mean([x[0] for x in t]),3),'色',round(np.mean([x[1] for x in t]),2),'明るさの差の絶対値',round(np.mean([abs(x[2]) for x in t]),2),'物',round(np.mean([x[4] for x in t]),2))
