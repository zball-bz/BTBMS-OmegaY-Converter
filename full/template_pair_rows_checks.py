"""用已标定的低段和独立的整词合法性反查两行字母。"""
from collections import Counter
from random import Random

from low import bridge
from low.native_bt import show_bt
from experimental.fan_epsilon import is_epsilon
if __package__:
    from .template_pair_rows import *
    from .template_natural_checks import anchors
else:
    from template_pair_rows import *
    from template_natural_checks import anchors


def source_terms(n=8,cap=19):
    def visit(t):
        yield t
        if len(t)>=n:return
        for j in range(4,cap+1):
            z=t+(j,)
            if z>=st.BASE+Y_LIMIT or not st.standard(z):break
            yield from visit(z)
    yield from visit(st.BASE+(4,))


def low_check(n=8):
    c=Counter()
    for z in source_terms(n):
        d=dc.encode(False,z)
        w=tuple(translate_letter(e,"y",bridge.to_BT) for e in d)
        actual=bridge.to_BT(st.normalize(z))
        assert dc.encode(True,actual)==w,(z,show_bt(actual),w)
        assert tuple(translate_letter(e,"bt",bridge.from_BT) for e in w)==d
        c["words"]+=1
        if len(d)==1:c["letters"]+=1
    return c


def mix_check(trials=1000):
    rng=Random(3169)
    names=anchors()
    rev={b:y for y,b in names.items()}
    ss=sorted(names)
    data=[t for t in source_terms(7) if len(st.pieces(t))==1 and t[2:]>=(4,7,8)]
    c=Counter()
    for i in range(trials):
        t=rng.choice(data)
        g=yy.code(t)
        ks=sorted(set(yy.names(g)))
        if ks:
            remap=dict(zip(ks,sorted(rng.sample(ss,len(ks)))))
            t=yy.build(g,remap)
        d=t[2:]
        theta=bool(i%2)
        if theta:
            d=gy.star(Y_THETA,d)
        f=transfer(d,"y",names.__getitem__,theta=theta)
        assert transfer(f,"bt",rev.__getitem__,theta=theta)==d
        a,b=(d,),(f,)
        if i%3==0:
            a=(bound("y",theta),d)
            b=(bound("bt",theta),f)
        good=dc.admissible(False,a)
        assert good==dc.admissible(True,b),(d,show_bt(ts.ROOT+f))
        if good:
            left=dc.decode(False,a)
            right=dc.decode(True,b)
            assert is_epsilon(right)
            assert {names[v] for v in ep.support(ep.code(left,"y"),"y")}==set(ep.support(ep.code(right,"bt"),"bt"))
        c["valid" if good else "rejected"]+=1
        if ks:c["relabeled"]+=1
        if theta:c["theta"]+=1
    return c


if __name__=="__main__":
    print(low_check())
    print(mix_check())
