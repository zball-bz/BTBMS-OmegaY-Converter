"""在不同主组后用接上、吸收后的末次数检查局部查询上界。"""
from __future__ import annotations
from functools import lru_cache
from collections import Counter
from random import Random
from full import grades as gr,weak_y as w,raw_steps as raw
from low.native_bt import bt_step,_word,_prefix
from experimental.fork_tail_cover import samples,fee
from experimental.fork_tail import Tail,level,lead,word
from experimental.fork_rows_cover import o
from experimental.fork_neighbor_checks import val
from experimental.fork_series import G
from experimental.fork_prefix import peel_bt,peel_y
from full.embedding import bt_standard

def repeat(v,n,p,z):
    return tuple(tuple((t,o.unkey(t+1,h))for h in total(v,p))for t in range(z,z+n))

def total(v,p):
    z=fee(v,p)
    for t in v.degrees[:-1]:z=o.add(z,(t,()))
    return z

@lru_cache(maxsize=32768)
def menu(v,n,p):
    d=v.d
    pieces=v.source.blocks
    out=[()]
    for length in range(1,len(pieces)+1):
        t=[]
        for q in pieces[-length:]:
            x=len(t)+p
            for c in q.fees(d,x):t.append(tuple((c[0][0],(k,()))for k in v.head)+c)
        out.append(tuple(t)+repeat(v,n,x,p+len(t)))
    assert all(a<b for a,b in zip(out,out[1:]))
    return tuple(out)

def scan(v,n,f,stats,stack=()):
    d=v.d
    r=v.source.blocks
    start=len(stack)
    stack=list(stack)
    R=word(v.head)
    for k,c in enumerate(f):
        x=start+k
        j=k+1
        while j<len(f) and f[j] and f[j][0][0]>=x:j+=1
        body=f[k+1:j]
        caps=menu(v,n,x)
        assert body<=caps[-1]
        if body[:1]<(tuple((x,h)for h in R)+G(d,x),):m=0
        else:m=next(l for l,y in enumerate(caps) if body<=y)
        # 同一早号 p 的所有尾部从 0 起取可能的最窄界
        tail={}
        if not m:
            for p in range(x):
                if body<=repeat(v,n,p,x):
                    tail[p]=next(b for b in range(n+1)if body<=repeat(v,b,p,x))
        stack.append([m,None,tail])
        stats['positions']+=1
        A=()
        def win(p,u):
            assert m<u
            if u==1:
                assert body<=repeat(v,n,p,x)
                assert p in tail
                stats['end']+=1
            else:assert body<=caps[u-1]
            stats['full_steps']+=1
        for a,(p,h) in enumerate(c):
            A=o.add(A,gr.key(h,x))
            stats['fees']+=1
            T,b,t=stack[p]
            for q,count in t.items():
                assert A<=total(v,q)
                if A==total(v,q):
                    assert a+1==len(c)
                    assert tail[q]<count
                    stats['tail_drop']+=1
            if T:
                for u in range(T,len(r)+1):
                    block=r[-u]
                    C=R+val(d,d,p)+(word(block.tail) if block.high(d)else (gr.BARE,))
                    assert A<=C
                    if A==C:
                        assert a+1==len(c)
                        if block.high(d):win(p,u)
                        else:stack[x][1]=p
            if b is not None:
                for u in range(stack[b][0],len(r)+1):
                    block=r[-u]
                    if block.high(d):continue
                    E=R+val(d,block.h,b)+word(block.tail)
                    assert A<=E
                    if A==E:
                        rest=c[a+1:]
                        assert all(s==b for s,_ in rest)
                        D=A
                        for _,h1 in rest:D=o.add(D,gr.key(h1,x))
                        cap=max(E,R+val(d,block.r,b))
                        assert D<=cap
                        if D==cap:win(b,u)
            if h[1]:scan(v,n,h[1],stats,stack)
def run(d,N=25,seed=925):
    rng=Random(seed)
    s=Counter()
    for v in samples(d,N,seed):
        b=v.bt()
        assert bt_standard(b)
        c=Tail(v.source,v.degrees)
        assert Tail.read_form(peel_bt(v.form(),v.head))==c
        assert Tail.read_table(peel_y(v.table(),v.head),v.d)==c
        for n in range(4):
            f=gr.step(v.form(),n)
            assert f==((),)+menu(v,n,0)[-1]
            t=gr.decode(f)
            for i in range(40):
                if not t:break
                try:scan(v,n,gr.encode(t,check=False),s)
                except:print(v,n,o.disp(gr.encode(t,check=False))[:310],flush=True);raise
                s['tables']+=1
                t=bt_step(t,rng.choice((0,0,1,1,2,3)))
                k=len(tuple(_word(t)))
                if k>720:break
                if k>110 or k>4 and rng.random()<.12:t=_prefix(t,rng.randint(1,k-1))
    return s
if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
