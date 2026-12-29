"""核验内层同一真实父计价的首差、覆盖起点及所有栈位置上的后体界。"""
from __future__ import annotations
from collections import Counter
from random import Random

from experimental import m_open as op, stack_fee_cover as cover
from experimental.stack_fee import StackFee,D,fee
from full import grades as gr, weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step,reachable,_prefix,_word


def prices(f,d,k,maxi,score,offset=0,bank=None):
    bank={} if bank is None else bank
    for idx,c in enumerate(f):
        x=offset+idx
        end=idx+1
        while end<len(f) and f[end] and f[end][0][0]>=x:end+=1
        tail=f[idx+1:end]
        j=-1
        while j<=maxi and tail>(((x,D(x+1,x,d,k,j)),),):j+=1
        assert j<=maxi
        bank[x]=j
        U=()
        for i,(p,h)in enumerate(c):
            U=op.add(U,op.key(x,h))
            M=bank[p]
            limit=op.key(x,D(x,p,d,k,M))
            assert U<=(limit,),(x,p,j,M,U,limit)
            target=tuple(op.key(x,z)for _,z in fee(x,p,d,k))
            if U==target and i+1==len(c):
                score['hits']+=1
            score['slots']+=1
            if offset:score['inner']+=1
            if h[1]:prices(h[1],d,k,maxi,score,x+1,bank.copy())


def test(deg=3,nmax=4,reps=22):
    rng=Random(336)
    s=Counter()
    for d in range(deg+1):
        for k in range(d+1):
            a=StackFee(d,k)
            assert wy.standard(a.y())and bt_standard(a.bt())and normalize(a.raw())==a.y()
            for bt in (False,True):assert StackFee.read(bt,a.at(bt))==a
            for n in range(nmax+1):
                assert bt_step(a.bt(),n)==a.run(n)
                b=cover.make(d,k,n)
                assert reachable(a.bt(),gr.decode(b.B))
                s['heads']+=1
                for rep in range(reps):
                    t=a.run(n)
                    for _ in range(30):
                        if not t:break
                        prices(gr.encode(t,check=False),d,k,n-1,s)
                        t=bt_step(t,rng.choice((0,0,1,2)))
                        w=len(tuple(_word(t)))
                        if w>220:t=_prefix(t,rng.randint(1,150))
    print(s)
if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
