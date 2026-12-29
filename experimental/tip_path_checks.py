"""较低的旧地址穿过更高的子表。"""
from __future__ import annotations
from collections import Counter
from random import Random
from experimental.tip_again_cover import Tip,Run,Block,w,gr,B,word,raw,one,o
from experimental.tip_again import TipPath
from experimental.early_checks import physical,bound
from low.native_bt import _word,bt_step,_prefix
from full.embedding import bt_standard
from itertools import combinations_with_replacement

def start(q,t):
    d=q.d
    head=q.fee
    n=len(head)
    m=q.m
    assert m
    R=word(head)
    f=gr.step(q.form(),t+2*n)
    dx=m+1
    pos=tuple(dx*2*i for i in range(n))+tuple(range(dx*2*n,len(f)))
    marks={i:(dx*2*i+1,dx*2*i+2)for i in range(n)}
    dsha=tuple(tuple(one(i,k)for i,k in enumerate(head[:j]))for j in range(n+1))
    x=dsha[-1]
    mu=one(n-1,head[-1])
    tmp=dsha+tuple(x+(one(n,d+1),)+(mu,)*i for i in range(m))+(x+(one(n,q.r+1),)+(mu,)*m,)
    a=raw.step(tmp,t)
    types={n+i*dx:Block(0,(),q.r)for i in range(t+1)}
    return Run(d,a,f,pos,types,marks,tuple(head[:i+1]for i in range(n))+(None,)*(len(a)-n),R)

def options(d,k=2,M=3):
    for s in range(1,k+1):
        for l in combinations_with_replacement(range(d,-1,-1),s):
            yield TipPath(d,l)
            for m in range(1,M+1):
                for r in range(d+1):
                    yield TipPath(d,l,m,r)

def cases(d,N,seed):
    rng=Random(seed)
    for j in range(N):
        t=tuple(sorted(rng.choices(range(d+1),k=rng.randint(1,4)),reverse=True))
        yield TipPath(d,t,rng.randint(1,4),rng.randint(0,d))

def check(d,k=2,M=3):
    found={}
    st=Counter()
    for q in options(d,k,M):
        t=q.y()
        b=q.bt()
        assert w.standard(t) and bt_standard(b),(t,q)
        assert TipPath.read_table(q.table())==TipPath.read_form(q.form())==TipPath.parse(q.label())==q

        p=TipPath(d,q.fee)
        if q.m and q.r==q.d:
            assert q.table()==raw.step(p.table(),q.m)
            assert q.form()==gr.step(p.form(),q.m)
        if not q.m and q.fee[0]==q.fee[-1]:
            assert q.table()==raw.step(Tip(d,q.fee[0]+1).table(),len(q.fee))
        st['positive head' if q.positive else 'terminal zero']+=1
        assert t not in found
        found[t]=b
    seq=sorted(found)
    for t,s in zip(seq,seq[1:]):assert found[t]<found[s],(t,s)
    print(d,st)

def test(d,N=30,seed=188):
    from experimental.tip_again_cover import full
    rng=Random(seed+2)
    st=Counter()
    stat=Counter()
    for q in cases(d,N,seed):
        for n in range(3):
            trace=[]
            try:
                a=start(q,n)
                assert raw.step(q.table(),n)==full(a)
                assert gr.step(q.form(),n)==((),)+bound(q,n,0)
                for j in range(40):
                    if not a.a:break
                    a.verify(st)
                    y=full(a)
                    r=rng.choice((0,0,0,0,0,1,1,1,2,2,3))if len(y)<24 and len(a.f)<=240 else 0
                    trace.append(r)
                    if len(a.a)-1 in a.marks:st['tip']+=1
                    z=a.advance(r,not st['moves']%125 and len(a.f)<50)
                    assert raw.step(y,r)==full(z)
                    assert z.f<a.f
                    st['moves']+=1
                    a=z
                a.verify(st)
                t=bt_step(q.bt(),n)
                for j in range(40):
                    if not t:break
                    physical(q,gr.encode(t,check=False),n,stat)
                    stat['tables']+=1
                    t=bt_step(t,rng.choice((0,0,1,1,2,3)))
                    m=len(tuple(_word(t)))
                    if m>700:break
                    if m>100 or m>8 and rng.random()<.05:t=_prefix(t,rng.randint(1,m-1))
            except Exception:
                print('FAIL',d,q,n,trace,st,stat,flush=True)
                raise
    print(d,st,stat)
if __name__=='__main__':
    import sys
    check(int(sys.argv[1]))
    test(*map(int,sys.argv[1:]))

