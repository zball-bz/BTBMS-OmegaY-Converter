"""高标位给出低于其实际费用的观察以后，重开前一枚标的原生试验。"""
from __future__ import annotations

from collections import Counter
from random import Random
from full import raw_steps as raw,weak_y as w
from full.lower_row import Batch,Bundle
from .bundle_cover import sample,one

def check(v,st,rng,N=6,M=4):
    z=v.unit
    r=v.copies-1
    width=r*(z.m+1)
    T=w.encode(Batch(z.a,z.items,v.copies).y())
    for size in range(1,z.m+1):
        q=z.labels[size-1]
        u=T[:2+width+size]
        f=raw.step(u,N)
        hot=q.phase=='+'
        if hot:
            c=width+size+1
            p=c
            g=p+width+1
            end=N*c
            old=f[:end+1]
            price=q.price(p,g)
            assert old[-1][g]==price
            S=raw.Lookup(old)
            limits=tuple(min(S.floor(i,price,True),h)for i,h in enumerate(old[-1]))
            F=raw.cap(old,g,price,1)
            assert F[end][p]==one(p,z.d+1)
            assert all(F[end][i]>=h for i,h in enumerate(limits))
            st['early']+=1
        else:
            p=0
            g=width+1
            end=g+(N-2)*size
            F=f
            assert f[end][p]==one(p,z.d+1)
            limits=F[end]
            for j in range(N-2):
                x=g+j*size
                assert F[end][x]==q.price(p,x)
            st['full']+=1
        for j in range(size-1):
            t=z.labels[j]
            goal=end+j+1
            assert F[goal][end]>=q.price(p,g)
            assert F[goal][p]==one(p,t.i)
            st[q.phase+t.phase]+=1
            K=p if t.phase=='+' else end
            assert w.bad_root(F[goal])==K
            a=raw.step(F[:goal+1],M)
            du=goal-K
            right=K+M*du
            for x in range(M):
                h=p+x*du if K==p else p
                u0=end+x*du
                assert a[right][u0]==t.price(h,u0)
                if K==p:
                    assert a[right][h]==one(h,t.i-1)
                    for y in range(width+1):
                        assert a[h+y][:h]==a[h],(p,h,y)
                else:assert a[right][h]==one(h,z.d+1)
                for k in range(1,j+1):
                    assert a[u0+k][u0]==w.moved(F[end+k][end],K,x*du)
                    st['saved']+=1
            for i,h in enumerate(limits):
                if i==p:continue
                assert a[right][i]>=h,(i,h,a[right][i])
                st['kept']+=1
        if r:
            # 在工作界以后退回到最初尚未打开的完整组。
            if hot:newp=N*(width+size+1)
            else:
                newp=end
                f=raw.cap(f[:end+1],p,one(p,z.d+1),2)
            assert f[newp+1][newp]==one(newp,z.d+1)
            for i in range(r):
                x=newp+1+i*(z.m+1)
                assert f[x][newp]==one(newp,z.d+1)
                for j,t in enumerate(z.labels,1):
                    assert f[x+j][newp]==one(newp,t.i)
                    assert f[x+j][x]==w.moved(T[j+1][1],0,newp) if not i else w.degree(f[x+j][x])==t.k
                    st['previous']+=1
    st['terms']+=1

def test(D=8,N=53,seed=1001):
    rng=Random(seed)
    st=Counter()
    for a in range(3,D+1):
        for z in sample(a,6,N,rng):
            b=Batch(a,z.items,rng.randint(1,3))
            try:check(b,st,rng)
            except:
                print('bad',b,flush=True);raise
    print(st)
if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))

