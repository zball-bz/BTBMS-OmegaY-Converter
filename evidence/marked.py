"""标记对角点下真实覆盖与同色付款上界。"""
from __future__ import annotations
from random import Random
from collections import Counter
from itertools import combinations_with_replacement
from experimental import dormant as m,cnf_upper as cn
from experimental.marked_cover import State
from experimental.dormant_diagonal import Tag,add,locate
from full.embedding import bt_standard
from full import weak_y as wy
from low.native_bt import bt_step,_word,_prefix
from .dormant_price import head


def upper(count=280,maximum=3,seed=229):
    rng=Random(seed)
    tally=Counter()
    for rep in range(count):
        d=rep%(maximum+1)
        k=rep%3+1
        v=tuple(sorted([rng.randrange(d+1)for _ in range(k)],reverse=True))
        r=rng.randint(1,3)
        tag=Tag(d,r,v)
        for bt in [False,True]:
            assert locate(bt,tag.at(bt),verify=True)==(tag,True)
        n=rng.choice([0,1,1,2,3])
        t=State.start(tag,n)
        parts=[]
        for j in range(28):
            if len(t.y)>26 or not t.y or len(tuple(_word(t.b)))>180:break
            top=t.lanes[-1] is None
            g=rng.choice([0,0,0,1,1,2,3])
            if g>1 and len(t.y)>10:g=1
            if g>0:
                if top:tally["H"]+=1
                elif t.y[-1]>1:tally["ordinary"]+=1
                else:tally["one"]+=1
            parts.append(g)
            before=t
            try:t=t.step(g)
            except Exception:
                print(tag,n,parts,before,flush=True)
                raise
            tally["steps"]+=1
            if t.y and rng.random()<.25:
                z=rng.randrange(1,len(t.y)+1)
                t=State(t.y[:z],t.b[:z],d,t.lanes[:z]).check()
                parts.append(-z)
    return tally


def audit(b,d,r,cap,length,stats):
    """cap 是纯价格次数串，length 是双端同色全额路径的界。"""
    if not b:return
    def go(f,st,inner):
        stack=list(st)
        for i,c in enumerate(f):
            x=len(stack)
            m0,k=head(f,x,i,d)
            assert m0<=r
            stats['positions']+=1
            key=()
            depth=0
            for p,h in c:
                if h==m._J(x,d):
                    assert c==((p,h),)
                    a=(d,1)
                    assert i+1==len(f) or not f[i+1] or f[i+1][0][0]<x
                else:
                    j=0
                    while j<len(h)and h[j]==((x,()),(x,())):j+=1
                    a=(j,int(j<len(h)))
                    assert a<=(d,0)
                while key and key[-1]<a:key=key[:-1]
                key+=(a,)
                if stack[p][0]==r and a!=(d,1):
                    assert key<=cap,(b,x,p,key,cap)
                    stats['incoming']+=1
            if m0==r:
                assert key<=cap,(b,x,c,key,cap)
                if key==cap and stack[c[-1][0]][0]==r:
                    depth=stack[c[-1][0]][1]+1
                    assert depth<=length
                    stats['full']+=1
            stack.append((m0,depth))
            for p,h in c:
                if h:go(h,stack,True)
    go(b,[],False)


def lower(count=450,maximum=4,seed=113):
    rng=Random(seed)
    stats=Counter()
    for j in range(count):
        d=1+j%maximum
        v=tuple(sorted([rng.randint(0,d)for _ in range(rng.randrange(1,5))],reverse=True))
        r=rng.randrange(1,5)
        n=rng.randrange(5)
        tag=Tag(d,r,v)
        b=bt_step(tag.bt(),n)
        u=v[:-1]+((v[-1]-1,)*(n+int(len(v)==1)) if v[-1] else ())
        cap=tuple((e,0)for e in u)
        if not v[-1]:
            expect=add(cn.bt_diagonal(u,n+1),d,r,last=True)
            assert b==expect,(tag,n,b,expect)
        assert bt_standard(b)
        length=1 if v[-1] else n
        steps=[]
        for _ in range(45):
            if not b:break
            if cap:
                try:audit(b,d,r,cap,length,stats)
                except Exception:print(tag,n,steps);raise
            stats["tables"]+=1
            locate(True,b,verify=True)
            m0=rng.choice([0,0,0,1,1,1,2,3,3])
            b=bt_step(b,m0)
            steps.append(m0)
            size=len(tuple(_word(b)))
            if size>950:break
            if size>240 or (size>4 and rng.random()<.15):
                i=rng.randrange(size//3,size)
                b=_prefix(b,i)
                steps.append(-i)
    return stats


if __name__=='__main__':
    import sys
    method=globals()[sys.argv[1]]
    print(method(*map(int,sys.argv[2:])))

