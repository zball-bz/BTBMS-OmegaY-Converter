"""高叶只按实头编号的直接核对及跨层例。"""
from collections import Counter
from random import Random
from full.normal_y import normalize
from full.detached_checks import samples
from full import strong as st
from low import bridge
from experimental.fan_epsilon import is_epsilon
if __package__:
    from .template_charge import *
    from .template_rebase import encode
else:
    from template_charge import *
    from template_rebase import encode


def simple(n=9):
    c=Counter()
    for i in range(n):
        d=(4,9,14,16)+(17,)*i
        v=dc.decode(False,(d,))
        b=bridge.to_BT(normalize(v))
        w=dc.encode(True,b)
        assert len(w)==1
        t,old,hi=up("y",d)
        s,x,k=up("bt",w[0])
        assert bridge.to_BT(normalize(t))==s
        assert unpack("y",t,old,hi)==d
        assert unpack("bt",s,x,k)==w[0]
        c["ok"]+=1
    return c


def both():
    c=Counter()
    for d in sorted({d for t in samples(185) if is_epsilon(t) for d in encode(t)}):
        g=pb.promote(d)
        if len(g)<2 or any(isinstance(x,tw.Weak) and x.parent==0 for x in g):continue
        if not any(z.kids for z in tw.names(g)):continue
        t,lo,hi=up("bt",d)
        assert unpack("bt",t,lo,hi)==d
        c["bt"]+=1
    def series(t):
        if len(t)>=8:return
        for j in range(7,17):
            z=t+(j,)
            if py.internal(z):
                yield z
                yield from series(z)
    for t in series(py.P):
        d=t[2:]
        if not any(z.kids for z in yy.names(py.cut(d))):continue
        x,lo,hi=up("y",d)
        assert unpack("y",x,lo,hi)==d
        c["y"]+=1
        if c["y"]>=1200:break
    return c




def check_handles(reps=600):
    from itertools import product
    from full import template_y_weak as yy
    rng=Random(6755)
    counts=Counter()
    for side in ("y","bt"):
        data=[]
        if side=="bt":
            data=[t for t in samples(50) if is_epsilon(t)]
        else:
            data=[(1,2,4)+tail for tail in product(range(4,13),repeat=4) if st.standard((1,2,4)+tail)]
        data=rng.sample(data,min(reps,len(data)))
        prev=None
        for t in sorted(data):
            g=ep.code(t,side)
            supp=ep.support(g,side)
            slots=sorted(rng.sample(range(8+len(supp)),len(supp)))
            change={a:ep.epsilon(i,side)for a,i in zip(supp,slots)}
            s=ep.realize(g,side,change,check=False)
            pure=expand_pure(side,s)
            assert pure_indices(side,pure)==set(slots)
            assert contract_pure(side,pure)==s
            assert (py.admits if side=="y" else pb.admits)(pure)
            d=insert_handles(side,s)
            assert finite_handles(side,d)==tuple(slots)
            assert erase_handles(side,d)==s
            if side=="y":
                assert py.admits(d)
            else:
                assert pb.admits(d)
            if prev is not None:
                x,y=prev
                assert (s>x)==(d>y) and (s<x)==(d<y)
            prev=s,d
            counts[side]+=1
            if slots:counts[side+" high"]+=1
    return counts



def check_cross(n=3500):
    from full import graft_y as gy
    rng=Random(411)
    roots=[(4,), (4,7),(4,7,8),(4,8),(4,9),(4,9,14),(4,9,14,16)]
    seen=set()
    for k in range(n):
        depth=rng.randrange(1,6)
        m=rng.choice((7,8,14,9,13))
        if m==14:root=(4,9,14)
        elif m==13:root=(4,8,13)
        else:root=(4,m)
        e=rng.choice(roots)
        if e>=root:continue
        for j in range(depth):
            op=rng.randrange(3)
            z=rng.choice(roots)
            if op==0 and z<e:e=gy.star(e,z)
            elif op==1 and e<=z<root:e=gy.star(z,e)
        e=gy.weak(e,rng.choice([(),(1,),(1,1),(1,2),(1,2,4),(1,2,3),(1,2,4,1)]))
        if e>=root:continue
        h=root+tuple(k+m-2 for k in e)+(m+2,)*rng.randrange(3)+(m+1,)*rng.randrange(2)
        if h in seen or not py.internal(st.BASE+h):continue
        seen.add(h)
        raw=dc.decode(False,(h,))
        b=bridge.to_BT(normalize(raw))
        w=dc.encode(True,b)
        assert len(w)==1
        y,old,h1=up("y",h)
        t,early,h2=up("bt",w[0])
        assert len(old)==len(early) and len(h1)==len(h2)
        assert t==bridge.to_BT(normalize(y)), (h,w)
    return len(seen)


if __name__=="__main__":
    print(simple())
    print(both())
    print(check_handles())
    print("cross",check_cross())
