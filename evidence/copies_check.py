"""同一高对角行任意次复制。python3 -m evidence.copies_check。"""
from __future__ import annotations

from collections import Counter
from itertools import combinations_with_replacement
from random import Random

from experimental import copies as cp,cnf_upper as cnf
from experimental.diagonal import Point
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step,_prefix,_word


def step(y,v,r,m,n):
    c=cp.Prices(y,v,r,m)
    T=wy.rows(y)
    prec=cnf.word(v)
    for i,row in enumerate(T):
        ws=tuple(c.fee(i,h)for h,a in row)
        assert all(u<w for u,w in zip(ws,ws[1:])),(y,i,v,r,m,ws,row)
        assert not ws or ws[-1]<=prec
        assert all(all(not k%2 or p<i for k,p in w)for w in ws)
    a,head,z=wy.cut(y)
    b=wy.step(y,n)
    t=cp.Prices(b,v,r,m)
    if z<0 or not n:return b
    x=len(y)-1
    h=a[-1][z]
    W=c.fee(x,h)
    assert max((t.fee(x,g) for g in head[z:]),default=())<W
    for j in range(z):
        g=head[j]
        if g:assert t.fee(x,g)==c.fee(z,g)
    width=x-z
    for k in range(1,n+1):
        s=k*width
        for (p,q),old in c.hits.items():
            if z<=q<x:
                now=(p+(p>=z)*s,q+s)
                assert t.hits[now]==tuple(j+(j>=z)*s for j in old)
                assert t.runs.get(now)==c.runs.get((p,q))
        for i in range(z,x):
            for g,p in T[i]:
                u=wy.moved(g,z,s)
                assert t.fee(i+s,u)==cnf._shift(c.fee(i,g),z,s)
            for j in range(z,z+s):
                u=t.a[i+s][j]
                if not u or i==z:continue
                assert u<=t.a[z+s][j]
                f=t.fee(i+s,u)
                assert f<=t.fee(z+s,t.a[z+s][j])
                assert f<=cnf._shift(c.fee(i,a[i][z]),z,s)
    return b


def run(D=3,num=4,width=2,N=10,seed=74959,mode="both"):
    R=Random(seed)
    count=Counter()
    for length in range(1,width+1):
        for v in combinations_with_replacement(range(1,D+1),length):
            v=v[::-1]
            for r in range(1,num+1):
                q=Point(v,r)
                y,b=q.y(),q.bt()
                assert wy.standard(y)and bt_standard(b)
                assert Point.from_y(y)==q==Point.from_bt(b)
                count["points"]+=1
                for j in range(N):
                    m=1+j%4
                    if mode!="bt":
                        u=wy.step(y,m-1)
                        a=cp.Prices(u,v,r,m)
                        assert max(a.runs.values())==m
                        for _ in range(6):
                            if len(u)<2 or len(u)>20 or max(u)>40000:break
                            if R.random()<.45:
                                u=u[:-1]+(R.randint(max(1,u[-1]-R.choice((7,u[-1]))),u[-1]),)
                            u=step(u,v,r,m,R.choice([0,1,1,2]))
                            count["Y"]+=1
                    if mode=="y":continue
                    n=j%4
                    f=bt_step(b,n)
                    for i in range(14):
                        if not f:break
                        depth,paid=cp.guard(f,v,r,n)
                        if not i:assert depth==r-1
                        count["BT"]+=1
                        count["active"]+=paid
                        f=bt_step(f,R.choice([0,0,1,1,2,3]))
                        k=len(tuple(_word(f)))
                        if k>125 or k>2 and R.random()<.21:
                            f=_prefix(f,R.randint(1,min(k,120)))
    return count

if __name__=="__main__":
    import sys
    print(run(*(int(n)if n.isdigit()else n for n in sys.argv[1:])))

