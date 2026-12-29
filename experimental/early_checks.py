from __future__ import annotations
from random import Random
from collections import Counter
from functools import lru_cache
from experimental.early_prices import Edge,Early,pure,terms
from experimental.fork_series_cover import Cover,word,write,raw,Block,one,gr,o
from experimental.fork_neighbor_checks import val
from full.embedding import bt_standard
from low.native_bt import _word,_prefix,bt_step


def start(v,n,cert):
    a=raw.step(v.table(),n)
    f=v.groups(n+1)
    width=(v.m+1)
    x=width*(n+1)
    f=f[:x+1]
    m=len(v.head)
    f=write(f,0,word(v.head),m,cert)
    p0=len(v.head)
    roles={p0+i*width:Block(0,(),v.r)for i in range(n+1)}
    return Cover(v.d,a,f,tuple(j*x for j in range(p0))+tuple(x*m+j for j in range(x)),roles,v.head)

def upper(D=2,m=3,N=4,seed=692):
    rng=Random(seed)
    stats=Counter()
    for v in terms(D,m):
        for n in [0,1,2]:
            t=start(v,n,True)
            t.check()
            stats["starts"]+=1
            for i in range(N):
                s=t
                trace=[]
                try:
                    for _ in range(35):
                        if not s.a:break
                        k=0 if len(s.a)>24 else rng.choice((0,0,1,1,2))
                        trace.append(k)
                        s=s.move(k,cert=not stats['steps']%40)
                        stats["steps"]+=1
                except:
                    print(v,n,trace,flush=True)
                    raise
    return dict(stats)


def check_y(D=2,m=3):
    from full.fork_cuts import w
    stats=Counter()
    for v in terms(D,m):
        a=v.table()
        y=v.y()
        f=v.form()
        assert w.standard(y) and bt_standard(v.bt())
        assert w.encode(y)==a
        assert v==Early.read(True,v.bt(),v.levels)==Early.read(False,y,v.levels)
        assert gr.encode(bt_step(v.bt(),2))==v.groups(2)
        n=len(v.head)
        T=raw.step(a,3)
        assert len(T)==n+4*(v.m+1)
        for i in range(4):
            u=n+i*(v.m+1)
            for s in range(u+1,len(T)):
                assert T[s][u]==one(u,v.d+1 if s<=u+v.m else v.r)
            for j in range(1,v.m+1):
                for s in range(u+j+1,len(T)):assert T[s][u+j]==v.price
        stats['entries']+=1
        if v.cut==n and v.r==v.d:
            z=Edge(v.levels)
            assert w.step(z.y(),v.m)==v.y()
            assert gr.step(z.form(),v.m)==f
            stats["tips"]+=1
    return dict(stats)
if __name__=='__main__':
    import sys
    print(check_y())
    print(upper(*map(int,sys.argv[1:])))

@lru_cache(maxsize=16384)
def bound(v,n,p):
    f=[]
    for i in range(n+1):
        c=v.rows(p+i*(v.m+1))
        f.extend(c[:-1])
        if i<n:f.append(c[-1][:-1])
    return tuple(f)

def physical(v,f,n,stats,stack=()):
    start=len(stack)
    stack=list(stack)
    C=word(v.head)
    E=word(v.fee)
    for q,c in enumerate(f):
        x=start+q
        e=q+1
        while e<len(f)and f[e]and f[e][0][0]>=x:e+=1
        body=f[q+1:e]
        assert body<=bound(v,n,x)
        j=next(t for t in range(n+1)if body<=bound(v,t,x))
        stack.append([j,0,None])
        next_level=1
        stats['positions']+=1
        z=()
        for a,(p,r)in enumerate(c):
            z=o.add(z,gr.key(r,x))
            U=C+val(v.d,v.d,p)
            assert z<=U+(gr.BARE,)
            stats['charges']+=1
            if z==U+(gr.BARE,):
                assert a+1==len(c)
                stack[x][1:]=[next_level,p]
                stats['full']+=1
            if stack[p][1]:
                _,s,g=stack[p]
                assert z<=E
                if z==E:
                    rem=c[a+1:]
                    full=s<v.m
                    needed=v.rows(g)[s][len(E):]
                    if not full:needed=needed[:-1]
                    # 余串内纯高不动，K 按新的实际宿主重读。
                    expected=gr._move((needed,),lambda i:i if i<=g else x)[0]
                    assert rem<=expected,(v,rem,expected)
                    if rem==expected:
                        stats["tight"]+=1
                        if full:
                            next_level=s+1
                            stats['repeat']+=1
                        else:
                            assert j<stack[g][0]
                            stats['drop']+=1
                    else:
                        stats["short"]+=1
                        if rem and rem[0][0]<g:stats['earlier']+=1
            if r[1]:physical(v,r[1],n,stats,stack)
def lower(D=2,m=3,N=3,seed=935):
    rng=Random(seed)
    stat=Counter()
    for v in terms(D,m):
        for n in range(4):
            root=bt_step(v.bt(),n)
            for _ in range(N):
                b=root
                for i in range(38):
                    if not b:break
                    physical(v,gr.encode(b,check=False),n,stat)
                    stat['states']+=1
                    b=bt_step(b,rng.choice((0,0,1,1,2,3)))
                    s=len(tuple(_word(b)))
                    if s>900:break
                    if s>130 or s>6 and rng.random()<.08:b=_prefix(b,rng.randint(1,s-1))
    return dict(stat)
