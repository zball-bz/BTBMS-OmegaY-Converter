"""用原生 BT 后裔逐个价格核对 kept_path.md §1 的两路。"""
from collections import Counter
from random import Random
from full import grades as gr
from low.native_bt import bt_step,_prefix,_word,show_bt
from experimental.m_open import add
try:from .direct_shadow_mix import Compact, plus
except ImportError:from direct_shadow_mix import Compact, plus


def test_one(b,st):
    f=gr.encode(b,check=False)
    def walk(f,stack):
        a=list(stack)
        for u,c in enumerate(f):
            x=len(a)
            y=next((j for j in range(u+1,len(f))if not f[j]or f[j][0][0]<x),len(f))
            row=[];W=()
            for p,h in c:
                W=add(W,gr.key(h,x)); row.append((p,W))
            key=gr.key((0,f[u:y]),x)[1]
            a.append((tuple(row),key))
            chain=[x]
            while chain[-1]>=0:
                z=chain[-1]
                chain.append(next((p for p,t in a[z][0]if t>(gr.BARE,)),-1))
            qs=sorted({t for z in chain[:-1]for p,t in a[z][0]if t>(gr.BARE,)})
            for Q in qs:
                def path(r,strict):
                    p=[r]
                    while p[-1]>=0:
                        p.append(next((s for s,t in a[p[-1]][0] if t>Q or strict and t==Q),-1))
                    return p
                def frozen(u):
                    k=sum(t<=Q for b,t in a[u][0])
                    U=a[u][1]
                    return (U[0][k:],)+U[1:]
                P=path(x,True);R=path(x,False)
                st['queries']+=1
                for z in P:
                    if z in R:continue
                    j=next(i for i,t in enumerate(R)if t<z)
                    d=R[j];s=R[j-1]
                    U=path(z,False)
                    assert d in U
                    h=U[U.index(d)-1]
                    assert s>z>=h and frozen(s)<frozen(h)
                    st['omits']+=1
                    if h!=z:st['earlier']+=1
                    if P.index(z)>1 and P[P.index(z)-1]not in R:st['joint']+=1
            for p,(k,T) in c:
                if T:walk(T,a)
    walk(f,[])


def run(N=120,seed=827):
    st=Counter();rng=Random(seed)
    for _ in range(N):
        D=rng.randint(1,3);t=rng.randint(1,D)
        v=Compact(D,t,plus((),0,0),plus((),1,rng.randint(0,t)),rng.randint(1,3))
        b=bt_step(v.bt(),rng.randint(1,4))
        for j in range(18):
            if not b:break
            try:test_one(b,st)
            except:print(show_bt(b)[:500]);raise
            st['tables']+=1
            b=bt_step(b,rng.choice((0,0,1,1,2,3)))
            l=len(tuple(_word(b)))
            if l>650:break
            if l>140:b=_prefix(b,rng.randrange(1,l))
    return st

if __name__=='__main__':print(run())
