"""核验两向的直接树邻界、有限宽最优值、完整序中的极限配对。"""
from __future__ import annotations
from bisect import bisect_left,bisect_right
from collections import Counter
from random import Random
from .direct_bounds import *
from .direct_bounds import _candidates,_tree,_limit,_trial,_edges
from .direct_checks import probes
from low.native_bt import _word,_prefix,bt_step,show_bt
from full.embedding import LIMIT


def level(d,m):
    t=[((),Direct(()))]
    for _ in range(m):
        yield tuple(a for _,a in t)
        nxt=[]
        for edge,_ in t:
            for p in _candidates(edge):
                for k in range(d+1):
                    v=_trial(edge,p,k)
                    if v is not None:nxt.append((edge+((p,k),),v))
        t=nxt


def check_boundary(u,st):
    e=_edges(u)
    if not e or not e[-1][0]or e[-1][1]:return
    cut=_limit(u)
    assert wy.standard(cut.y) and bt_standard(cut.b),(u,cut.y,show_bt(cut.b))
    assert cut.y<u.y()and cut.b<u.bt()
    for t,bt in ((cut.y,False),(cut.b,True)):
        q=bounds(t,bt)
        assert q.cofinal and q.above==u,(t,u,q)
    roots=[read(wy.step(cut.y,i)).bt()for i in (0,1,2,3)]
    branches=[bt_step(cut.b,i)for i in (0,1,2,3)]
    assert all(read(b,True)is not None for b in branches)
    n=0
    while roots[-1]<branches[0]:
        n+=1
        roots.append(read(wy.step(cut.y,3+n)).bt())
    while branches[-1]<roots[-1]:
        n+=1
        branches.append(bt_step(cut.b,len(branches)))
    assert roots[-1] in branches,(u,cut,roots,branches)
    assert all(v==bt_step(cut.b,i)for i,v in enumerate(roots[cut.offset:])),(u,cut,branches,roots)
    st["transition"]+=int(roots[0]!=branches[0])
    st["limits"]+=1
    st["width"]=max(st["width"],len(cut.y))


def examples(d,limit,rng):
    for i in range(limit):
        b=LIMIT
        y=(1,d+2)
        for j in range(rng.randint(1,10)):
            if b:
                b=bt_step(b,rng.randint(0,2))
                size=len(tuple(_word(b)))
                if size>100 or size and rng.random()<.25:b=_prefix(b,rng.randint(0,min(size,38)))
            if y:
                y=wy.step(y,rng.randint(0,2))
                if len(y)>25:y=y[:25]
                if y and rng.random()<.24:y=y[:-1]+(rng.randint(1,y[-1]),)
        yield y,False
        yield b,True


def test(d=2,m=6,size=1000,seed=7731):
    rng=Random(seed)
    groups=list(level(d,m));st=Counter()
    seq=[]
    for g in groups:seq.extend(g)
    seq.sort(key=lambda a:a.rows)
    Y=[a.y()for a in seq];B=[a.bt()for a in seq]
    assert all(y<z for y,z in zip(Y,Y[1:])) and all(y<z for y,z in zip(B,B[1:]))
    st["trees"]=len(seq)
    for z in seq:
        check_boundary(z,st)
    for y in probes(rng,size,d):
        check_boundary(read(y),st)
    seen=set()
    for t,side in examples(d,size,rng):
        if (t,side)in seen:continue
        seen.add((t,side))
        q=bounds(t,side)
        assert q.above.at(side)>=t
        if q.greatest:assert q.greatest.at(side)<=t
        s=Y if not side else B
        a=bisect_left(s,t)
        if a<len(s):
            assert q.above.rows<=seq[a].rows,(q,seq[a])
            b=bisect_right(s,t)
            assert q.lower(m)==(seq[b-1]if b else None),(q,m,q.lower(m),seq[b-1]if b else None)
            st["brute"]+=1
        if q.cofinal:
            k=supremum(q)
            assert k.at(side)<=t,(q,k)
            assert bounds(k.b,True).above==q.above==bounds(k.y).above
            st["open"]+=1
        st["inputs"]+=1
    print(dict(st))


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
