from __future__ import annotations
from collections import Counter
from random import Random
from functools import cmp_to_key
from low.native_bt import show_bt
if __package__:
    from .template_active import *
    from .template_self import stable,leaves
else:
    from template_active import *
    from template_self import stable,leaves


def draw(rng,d,depth=3):
    if not depth or rng.randrange(2):
        k=rng.randrange(6)
        if k==0:return old(rng.randrange(4))
        if k==1:return ()
        if k<=3:return high(Key(0,rng.choice([2,2,3,4,5])))
        t=rng.randint(1,d)
        return high(Key(t,rng.randrange(1+int(t<d))))
    s=[draw(rng,d,depth-1) for _ in range(rng.randint(1,3))]
    return num(tuple(sorted(s,key=cmp_to_key(ep.compare_cnf),reverse=True)))


def inputs(n=500,D=8):
    rng=Random(56789)
    data=set()
    for i in range(n):
        d=rng.randint(1,D)
        t=draw(rng,d)
        if not t:t=((),)*rng.randint(1,6)
        data.add((d,t))
    def cmp(x,y):
        return x[0]-y[0] if x[0]!=y[0] else ep.compare_cnf(x[1],y[1])
    return sorted(data,key=cmp_to_key(cmp))


def go(n=500,D=8):
    count=Counter()
    prev=[(),()]
    for d,u in inputs(n,D):
        f=rightmost(u)!=(1,Key(0,2))
        su={i for t,i in ep.leaves(u) if not t}
        for bt in [False,True]:
            h=install(bt,d,u)
            def msg():return (bt,d,u,show_bt(((),)+h)if bt else h)
            if not (pb.admits if bt else py.admits)(h):
                print("rejected",msg())
                return count
            if stable(bt,h)!=f:
                print("terminal",msg())
                return count
            if h<=prev[bt]:
                print("order",msg(),prev[bt])
                return count
            prev[bt]=h
            w=project(bt,h)
            assert w==(d,u),(msg(),w)
            assert leaves(bt,h)==tuple(ep.epsilon(i,side(bt))for i in sorted(su)),msg()
            dc.least(bt,h)
        count["both"]+=1
        if f:count["stable"]+=1
        if su:count["low mark"]+=1
        if any(t and i.index==1 for t,i in ep.leaves(u)):count["pure anchor"]+=1
    return count



def large(m=6,n=3):
    from itertools import product
    from low.native_bt import show_bt
    c=Counter()
    for d in range(2,m+1):
        prev=[Key(d,1).head(bt) for bt in [False,True]]
        for y in sorted((1,)+s for j in range(1,n+1)
                        for s in product(range(2,m+1),repeat=j)
                        if emb.dimension((1,)+s)<=d-2 and wy.standard((1,)+s)):
            q=Key(d,2,y)
            for bt in [False,True]:
                a=q.head(bt)
                h=anchor(bt,q)
                assert prev[bt]<a<Key(d+1).head(bt),(bt,y,d,a,prev[bt])
                assert stable(bt,h) and not leaves(bt,h),(bt,y,d,h)
                dc.least(bt,h)
                assert is_anchor(bt,h,embedded=True)==q
                prev[bt]=a
            c[d]+=1
    return c


def actual(n=350):
    if __package__:
        from .template_self import Translator, crown
    else:
        from template_self import Translator, crown
    c=Counter()
    ts=[Translator(bt,large_atom)for bt in [False,True]]
    rows=inputs(n,6)
    for k in range(3,7):
        m=high(Key(k-1,2,(1,k-1)))
        a=high(Key(0,2))
        rows.extend((k,v) for v in [m,(m,m),(m,old(0)),(m,a),((m,a),)])
    prev=[(),()]
    for d,gamma in rows:
        hs=[install(bt,d,gamma)for bt in [False,True]]
        for bt in [False,True]:
            u=ts[bt].head(hs[bt])
            assert u==hs[not bt],(d,gamma,bt,hs,u)
            if not stable(bt,hs[bt]):c["terminal"]+=1
        c["pairs"]+=1
        if c["pairs"]%6 and d<5:continue
        b=dc.decode(True,(hs[1],))
        y=crown(dc.decode(False,(hs[0],)))
        assert ts[0].value(y)==b and ts[1].value(b)==y,(d,gamma)
        c["whole"]+=1
    return c


def tall():
    c=Counter()
    for d in [8,10,14,20,31,47,75,106]:
        a=high(Key(d))
        u=(a,high(Key(2,1)),high(Key(1)),high(Key(0,4)),old(2))
        for bt in [False,True]:
            h=install(bt,d,u)
            assert stable(bt,h)
            assert project(bt,h)==(d,u)
            assert convert(bt,h)==install(not bt,d,u)
            assert (pb.admits if bt else py.admits)(h)
        c[d]+=1
    return c


if __name__=="__main__":
    print("open",go(1500))
    print("large",large())
    print("actual",actual())
    print("tall",tall())
