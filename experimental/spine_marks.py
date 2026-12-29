"""记录前面各段的所有高点。检查每层入价的精确最大值和跨缝保持。"""
from __future__ import annotations
from collections import Counter
from random import Random
from experimental.spine_cover import samples,start,w,one

def init(y):
    full={}
    for o in y.owners:
        if o not in full:
            full[o]=tuple(tuple(range(p,p+y.types[p].m+1))for p in o)
    return tuple(full[o]for o in y.owners)

def image(y,n,M):
    x=len(y.a)-1
    c=w.bad_root(y.a[x])
    if c<0 or n==0:return M[:-1]
    return M[:-1]+tuple(tuple(tuple(p+i*(x-c)if p>=c else p for p in old)for old in v)for i in range(1,n+1)for v in M[c:-1])

def maximum(y,q,group):
    p,*marks=group
    out=[one(p,q.r)]
    if q.tail:
        out.extend(w.extend(one(p,q.j),g,k)for g,k in zip(marks,q.tail))
    else:out.append(one(p,q.h))
    return tuple(out)

def check(y,M,st):
    assert len(y.a)==len(M)
    targets={}
    for x,c in enumerate(y.a):
        here=M[x]
        assert tuple(t[0]for t in here)==y.owners[x]
        a=[()for _ in here]
        for k,h in enumerate(c):
            if not h:continue
            t=h[0][1]
            assert here[:len(M[t])]==M[t],(x,t,c,M)
            st['marks']+=1
            if len(M[t])<len(here):
                j=len(M[t])
                a[j]=max(a[j],h)
        for j,b in enumerate(here):
            if b not in targets:targets[b]=maximum(y,y.types[b[0]],b)
            goal=targets[b]
            assert tuple(c[p]for p in b)==goal,(x,c,b,goal)
            assert a[j]==max(goal),(j,x,b,c,goal,a[j])
            st['maxima']+=1

def run(d,N=160,seed=6600):
    rng=Random(seed+765)
    st=Counter()
    for s in samples(d,N,seed):
        for b in (0,1,2):
            script=[]
            try:
                y=start(s,b)
                m=init(y)
                for k in range(45):
                    if not y.a:break
                    check(y,m,st)
                    n=rng.choice((0,0,0,1,1,1,2,2,3))if len(y.a)<=24 and len(y.f)<390 else 0
                    script.append(n)
                    m=image(y,n,m)
                    y.features()
                    y=y.move(n)
                    st['steps']+=1
                check(y,m,st)
            except Exception:
                print('FAIL',s.label(),b,script,flush=True)
                raise
    print(d,st)
if __name__=='__main__':
    import sys
    run(*map(int,sys.argv[1:]))
