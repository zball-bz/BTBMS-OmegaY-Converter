"""在第一根及其普通首块以后分别查实价、旧号和整价恢复。"""
try:from .direct_shadow_mix import *
except ImportError:from direct_shadow_mix import *
from collections import Counter
from random import Random


def run_one(v,st):
    b=v.branch(12+v.D)
    p=len(v.prefix)
    a=raw.cap(b,p,plus((),p,v.D),1)
    p=len(b)-1
    H=plus((),p,v.D)
    q=p+1+2*(v.a+1)
    root=plus((),p,0)
    R=a[-1][q]
    assert R>=root
    Hs=a[-1][q+1:q+v.a+1]
    early=q-(v.a+1)
    m=max(R,Hs[-1])
    j=q if R>=Hs[-1]else q+v.a
    assert a[-1][j]==m
    prev=j-(v.a+1)
    h=a[-1][prev]
    assert h==m if w.root(m)<q else h<m
    assert a[q][prev]>=h and a[q+1][prev]>=h
    # 对第二根的早层完成位核价；窗低于 H 时只用已经给出的前缀。
    for r in (R,)+Hs:
        for i,(_,x,k)in enumerate(r[:-1]):
            if x>q:continue
            cost=r[:i]+((0,x,0),w.END)
            assert raw.Lookup(a).available(x,cost)and a[-1][x]>=cost
            st['slots']+=1
    for i in range(1,v.m+1) if not v.selfpaid else (v.a,):
        for move in [False,True]if R>Hs[-1]else [False]:
            g=q+i
            if move:
                A=raw.cap(a,q,R,1)
                u=len(a)-1
            else:A=a;u=q
            G=u+i
            target=A[-1][G]
            T=raw.cap(A,G,target,1)
            site=len(A)-1
            assert T[site][u]==plus((),u,v.t)and T[-1][site]
            B=raw.cap(T,u,plus((),u,v.t),4,site)
            delta=len(T)-1-u
            J=u+4*delta
            assert B[J][p]==H and B[J][prev]>=h
            assert all(B[J][l]>=min(a[-1][l],raw.Lookup(a).floor(l,R if move else Hs[i-1],True))for l in range(len(a)-1))
            for k in (0,1):
                v0=u+k*delta
                assert B[J][v0]==plus((),v0,v.t-1)
                assert B[J][v0+1]and B[v0+1][v0]==plus((),v0,v.t)
                for j in range(1,i):
                    assert B[J][v0+j]>=w.moved(Hs[j-1],q,v0-q)
            st['prior'if move else 'heat']+=1
    st['variable'if h<m else 'constant']+=1


def run(N=260,seed=772):
    rng=Random(seed);st=Counter()
    for i in range(N):
        v=sample(rng)
        try:run_one(v,st)
        except:print(v,v.y(),show_bt(v.bt()));raise
        st['rows']+=1
    return st

if __name__=='__main__':print(run())
