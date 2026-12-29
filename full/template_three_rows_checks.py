from collections import Counter
from random import Random
from low import bridge
from low.native_bt import show_bt
if __package__:
    from .template_pair_rows import *
    from .template_natural_checks import anchors
else:
    from template_pair_rows import *
    from template_natural_checks import anchors


def fragments(d=(4,),n=6,cap=26):
    yield d
    if len(d)>=n:return
    for j in range(5,min(cap,3*d[-1])+1):
        h=d+(j,)
        if h>=Y_THREE:break
        if len(d)>1 and d[-1]==next(v for v in reversed(d[:-1]) if v<d[-1])+1 and j>d[-1]:
            continue
        if st._internal(st.BASE+h,*wy._unpack(st.BASE+h,False)):
            yield from fragments(h,n,cap)


def check():
    counts=Counter();mixed=[]
    for d in fragments():
        b=transfer(d,"y",bridge.to_BT,three=True)
        x=dc.decode(False,(d,))
        actual=bridge.to_BT(st.normalize(x))
        assert dc.encode(True,actual)==(b,), (d,show_bt(actual),show_bt(ts.ROOT+b))
        assert transfer(b,"bt",bridge.from_BT,three=True)==d
        counts["letters"]+=1
        if any(len(c)==3 for c in b):
            counts["three"]+=1
            if any(yy.names(yy.code(st.BASE+d,check=False))):mixed.append(d)
    rng=Random(14360)
    names=anchors()
    rev={v:k for k,v in names.items()}
    for i in range(1200):
        d=rng.choice(mixed)
        g=yy.code(st.BASE+d,check=False)
        xs=sorted(set(yy.names(g)))
        h=yy.build(g,dict(zip(xs,sorted(rng.sample(sorted(names),len(xs))))))[2:]
        theta=bool(i%2)
        if theta:h=gy.star(Y_THETA,h)
        v=transfer(h,"y",names.__getitem__,theta=theta,three=True)
        assert transfer(v,"bt",rev.__getitem__,theta=theta,three=True)==h
        a,b=(h,),(v,)
        if i%3==0:
            a=(bound("y",theta,three=True),)+a
            b=(bound("bt",theta,three=True),)+b
        ok=dc.admissible(False,a)
        assert ok==dc.admissible(True,b),(a,b)
        counts["yes" if ok else "no"]+=1
        if ok:
            t,z=dc.decode(False,a),dc.decode(True,b)
            assert {names[x]for x in ep.support(ep.code(t,"y"),"y")}==set(ep.support(ep.code(z,"bt"),"bt"))
    return counts


if __name__=="__main__":
    print(check())
