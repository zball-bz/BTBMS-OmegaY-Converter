"""右路幂加 Veblen 闭包的嵌套读数、异侧邻界与小域核验。"""
from __future__ import annotations
from collections import Counter
from random import Random
from .direct_closure import *
from .direct_bound_checks import examples
from .direct_interior_checks import nodes
from .direct_words import Direct
from low import bridge as low
from low.native_bt import _word, show_bt


def trim(t,m):
    return sum(1 for _ in _word(t.b))<=m and len(t.y)<=m


def gap(r):
    return r.lower,r.upper,r.exact


def verify(r,st):
    for t,bt in ((r.lower.b,True),(r.lower.y,False)):
        q=vicinity(t,bt)
        assert gap(r)==gap(q),(r,q,t)
        st['endpoints']+=1
    if not r.exact:
        for u,bt in ((r.upper.b,True),(r.upper.y,False)):
            q=vicinity(u,bt)
            assert q.exact and q.lower==r.upper,(r,q)
            st['endpoints']+=1


def test(d=4,count=500,seed=390):
    rng=Random(seed);seen=set();st=Counter()
    for t,bt in examples(d,count,rng):
        if (t,bt)in seen or len(t)>22:continue
        seen.add((t,bt))
        r=vicinity(t,bt)
        verify(r,st)
        st['inputs']+=1
        st['gaps']+=int(not r.exact)
    print(dict(st))


def shapes(d,m):
    for i in range(d+1):
        for k in range(1+int(i==0),m+1):
            a=(i,)*k
            H=((i+1,),())
            for high in (H,((i+2,),())):
                for f in ((),((a+(0,),()),)):
                    z=Direct((high,(a,f)))
                    b=z.bt()
                    for x in nodes(z.rows):
                        base=di.which(b+(((x,()),(0,())),),True)
                        if base:yield base


def nested(d=3,m=4,count=1000,n=52,seed=9512):
    rng=Random(seed);gates=list(shapes(d,m))
    st=Counter();items=[ZERO,ONE,ONE.phi(ZERO),ZERO.phi(ONE)]
    big=[ZERO.gamma()]
    for g in gates:
        items.extend((Pair(g.upper.y(),g.upper.bt()),endpoint(g),
                      Pair(g.cut.y,g.cut.b)))
    from .three import Three
    for gapword in ((1,3,8),(1,3,5),(1,4,6)):
        big.append(Pair(gapword,Three(*gapword[1:]).bt()))
    def check(z):
        a=vicinity(z.y);b=vicinity(z.b,True)
        assert gap(a)==gap(b),(z,a,b)
        if a.exact:assert z==a.lower,z
        else:verify(a,st)
        st['open']+=int(not a.exact)
        st['tested']+=1
    for _ in range(count):
        x,y=rng.choices(items,k=2)
        if rng.random()<.16:x=x.gamma()if x==ZERO or op.gamma_floor(True,x.b)==x.b else rng.choice(big)
        if rng.random()<.16:y=rng.choice(big)
        cmd=rng.choice(('add','lift','phi','lift'))
        try:
            if cmd=='add':z=x.add(y)
            elif cmd=='lift':
                gate=rng.choice(gates)
                if x.y<(1,2) or x.y>=gate.y():continue
                z=lift(gate,x)
            else:z=x.phi(y)
            if not trim(z,n):continue
            check(z)
            if trim(z,n//2):items.append(z)
            st[cmd]+=1
        except Exception:
            print(cmd,x.y,y.y,show_bt(x.b),show_bt(y.b),flush=True)
            raise
    print(dict(st))

def low_check(d=3,n=200):
    from .direct_bound_checks import level
    st=Counter()
    for z in level(d,6):
        for a in z:
            r=vicinity(a.y())
            assert r.exact and r.lower.b==a.bt()
            st['direct']+=1
            if a.y()<=low.Y_MAX and st['native']<n:
                assert low.to_BT(a.y())==r.lower.b
                st['native']+=1
    print(dict(st))


def series(n=7):
    from .three import Three,total
    sc=Counter()
    for a in range(3,n+1):
        anchors=tuple(Pair(z.y(),z.bt())for z in
                      (Three(a,k) for k in range(3,total(a)+1,4)))
        for k in range(3,total(a)+1):
            x=Three(a,k)
            for markers in ((),anchors):
                left=vicinity(x.y(),anchors=markers)
                right=vicinity(x.bt(),True,anchors=markers)
                assert gap(left)==gap(right),(x,left,right)
                if left.exact:
                    assert x.bt()==left.lower.b
                    sc["with"if markers else "plain"]+=1
                sc["pairs"]+=1
    print(dict(sc))


if __name__=='__main__':
    import sys
    globals()[sys.argv[1]](*map(int,sys.argv[2:]))
