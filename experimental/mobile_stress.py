from __future__ import annotations
from random import Random
from itertools import product
from collections import Counter
from .mobile import *
from low.native_bt import show_bt

def trees_small(seed=7123,N=100):
    rng=Random(seed)
    first=(1,2,4)
    data=[(8,9),(9,10),(9,10,10),(9,14,15),(7,8),(8,13,17,18),(8,16,19,20),(9,14,15,14,15),(9,14,15,15,9,10)]
    terms=[yy.code(first+t,check=False)for t in data if s.py.internal(first+t)]
    def sat(j,first=(0,),hi=(),low=EMPTY):
        return Tree(Tip(2*j+1,(first,hi)),low)
    def edge(j,t=(1,2,4),tail=EMPTY):
        return Tree(Tip(2*j,t),tail)
    def thick(j,d):
        if rng.randrange(2):return sat(j,(j,)*(d))
        return edge(j,(1,2,4,7))
    def low(j):
        a=rng.randrange(j)
        t=thick(a,rng.randrange(1,a+2))
        if rng.randrange(4)==0:
            t=Tree(t.tip,Packet((),(1,)))
        return Packet((t,),rng.choice(((),(1,),s.epsilon(False,0))))
    for i in range(N):
        k=rng.randrange(2,7)
        j=rng.randrange(1,k+2)
        core=rng.choice(terms)
        old=set(yy.names(core))
        labels={v:low(j)for v in old}
        t=edge(j,yy.relabel(core,labels),EMPTY if rng.randrange(2)else low(j))
        for m in reversed(range(k+1)):
            w=Packet((),rng.choice(((),(1,))))if rng.randrange(4)==0 else EMPTY
            # 子根含有次行 m+1 的位置；其它列收入末低片。
            if t.tip.k>=2*(m+1):t=sat(m,(m,)*(m+1),(t,),w)
            else:t=sat(m,(m,)*(m+1),(),Packet((t,),w.v))
        yield (t,)


def trial(N=1000,seed=7123):
    c=Counter()
    for tree in trees_small(seed,N):
        try:y=build(False,tree)
        except ValueError:continue
        if not s.stable(False,y):continue
        if unpack(False,y)!=tree:raise ValueError((y,tree,unpack(False,y)))
        try:
            b=translate(y)
            if translate(b,True)!=y:raise ValueError((y,b))
        except Exception:print('fail',y,tree,flush=True);raise
        c['n']+=1
        if any(h for c1 in b[2:]for _,h in c1):c['private']+=1
    return c


if __name__=='__main__':print(trial(3000))
