"""留父真支的实位置链和前面各个定义址。"""
from collections import Counter
from random import Random
from functools import lru_cache
from experimental.m_open import add, named
from experimental.low_fork_lower import insert
from full import weak_y as w, grades as gr
from low.native_bt import bt_step,_prefix,_word
try:
    from experimental.alias_branches import AliasBranch, bare
except ModuleNotFoundError:
    from alias_branches import AliasBranch, bare


def fee(d,h,p):
    return (named(p,d),)+(((h,()),) if h else ())


@lru_cache(maxsize=2048)
def segment(v,p):
    f=v.pair(p)
    return f[:-1]+(f[-1][:-1],)


@lru_cache(maxsize=2048)
def bound(v,n,p):
    return tuple(c for i in range(n) for c in segment(v,p+i*(v.m+1)))+v.pair(p+n*(v.m+1))[:-1]


def check(v,n,f,count,stack=()):
    d,h,m=v.d,v.h,v.m
    start=len(stack)
    stack=list(stack)
    for pos,c in enumerate(f):
        x=start+pos
        end=next((s for s in range(pos+1,len(f)) if not f[s] or f[s][0][0]<x),len(f))
        body=f[pos+1:end]
        assert body<=bound(v,n,x)
        level=0
        while body[level*(m+1):(level+1)*(m+1)]==segment(v,x+level*(m+1)):
            level+=1
        assert level<=n
        node=[None,level]
        stack.append(node)
        count['positions']+=1
        U=()
        depth=1
        last=gr.strength(c,x)
        for i,(p,t) in enumerate(c):
            count['slots']+=1
            if start:count['inner']+=1
            U=add(U,gr.key(t,x))
            full=fee(d,d,p)+(bare,)
            assert U<=full
            if U==full:
                assert i+1==len(c) and depth<=m
                node[0]=p,depth
                count['full']+=1
                count['depth']=max(depth,count['depth'])
            if stack[p][0] is not None:
                q,r=stack[p][0]
                E=fee(d,h,q)
                assert U<=E
                if U==E:
                    assert all(k==q for k,_ in c[i+1:])
                    assert last<=fee(d,d,q)+(bare,)
                    count['target']+=1
                    if p!=c[0][0]:count['switched']+=1
                    if last==fee(d,d,q)+(bare,):
                        depth=r+1
                        assert r<m
                    if r==m:
                        count['last']+=1
                        assert last<=fee(d,d,q)
                        if last==fee(d,d,q):
                            assert level<stack[q][1]
                            count['drop']+=1
            if t[1]:
                check(v,n,t[1],count,stack)


def history(D=2,M=4,runs=3,seed=9921):
    rng=Random(seed)
    count=Counter()
    for d in range(D+1):
        for h in range(d+1):
            for m in range(1,M+1):
                v=AliasBranch(d,h,m)
                for n in range(5):
                    for _ in range(runs):
                        b=gr.decode(v.code(n))
                        for step in range(45):
                            if not b:break
                            check(v,n,gr.encode(b,check=False),count)
                            b=bt_step(b,rng.choice([0,0,1,1,2,3]))
                            count['terms']+=1
                            size=len(tuple(_word(b)))
                            if size>1100:break
                            if size>=180 or size>8 and rng.random()<.08:b=_prefix(b,rng.randint(1,size-1))
    return dict(count)


def transport(D=2,M=4):
    out=Counter()
    A=lambda p,d:w.extend((),p,d)
    def verify_pairs(y,p,group,right):
        t=w.encode(y,check=False)
        for n,b in enumerate(group):
            assert t[b][p]==A(p,d+1)
            for q in group[:n]:
                assert t[b][q]==A(p,h)
            assert all(t[u][b]>=A(p,h) for u in right)
        assert all(t[u][p]>=A(p,d) for u in right)
        out['width']=max(out['width'],len(y))
        return t
    for d in range(D+1):
        for h in range(d+1):
            for m in range(1,M+1):
                v=AliasBranch(d,h,m)
                p=m+1
                group=tuple(range(p+1,p+m+1))
                y=w.step(v.y(),7)[:7*p+1]
                assert len(y)==7*p+1
                right=tuple(range(2*p,len(y),p))
                verify_pairs(y,p,group,right)
                for s,g in enumerate(group):
                    first,rs,f=insert(y,right,g,A(p,h))
                    assert f(p)==p
                    second,rt,j=insert(first,rs,p,A(p,d+1),f(g))
                    H=j(f(p))
                    moved=tuple(j(f(a))for a in group)
                    t=verify_pairs(second,H,moved,rt)
                    for x in (H,)+rt:
                        assert t[x][p]>=A(p,d)
                        assert t[x][g]
                        for old in group[:s]:
                            assert t[x][old]==A(p,h)
                            out['earlier']=1+out['earlier']
                    out['two_steps']+=1
                    if s:
                        third,ru,r=insert(second,rt,group[0],A(p,h))
                        t=verify_pairs(third,r(H),tuple(r(a)for a in moved),ru)
                        for x in (r(H),)+ru:
                            assert t[x][r(g)]
                            for old in group[:s]:
                                assert t[x][r(old)]==A(p,h)
                                out['rechecked']+=1
    return dict(out)


if __name__=='__main__':
    import sys
    print(transport(1,4))
    print(history(*map(int,sys.argv[1:])))
