"""重算无标记字母段的普通弱名、支撑及实际值。"""
from collections import Counter
from low import bridge
from random import Random
from full import weak_y as wy, strong as st
from full.template_natural_checks import anchors
from .pure_front import *


def fragments(n,seed):
    rng=Random(seed)
    for i in range(n):
        y=(1,2,4)
        for j in range(rng.randrange(1,5)):
            u=y+(y[-1]*2,)
            if not st.standard(u):break
            y=u
        for j in range(rng.randrange(1,8)):
            p=rng.choice(y[2:])
            if rng.randrange(3):
                v=rng.randrange(5, min(2*y[-1],75)+1)
                u=y+(v,)
            else:u=y+(p+1,)*rng.randrange(1,5)
            if st.standard(u):y=u
        if not tuple(yy.names(yy.code(y,check=False))):
            y+=((y[-1]+1),)*rng.randrange(1,4)
        if st.standard(y):yield y[2:]


def trial(n=1800,seed=414):
    rng=Random(seed)
    c=Counter()
    names=anchors()
    rev={b:y for y,b in names.items()}
    for d in sorted(set(fragments(n,seed))):
        g=read(False,d)
        labels=sorted(set(yy.names(g)))
        z=write(False,g,{v:unit(False,i+1)for i,v in enumerate(labels)})
        p=translate(z)
        y=(1,2)+z
        b=dc.decode(True,(p,))
        assert b==bridge.to_BT(y)==static_norm.normalize(bare_table(y)),(z,p)
        assert translate(p,True)==z
        c['finite']+=1
        c['width ≥ 5']+=any(len(r)>4 for r in b)
        B={unit(False,i+1):unit(True,i+1)for i in range(len(labels))}
        tags=dict(zip(B,sorted(rng.sample(sorted(names),len(labels)))))
        x=write(False,read(False,z),tags)
        t=bool(rng.randrange(2))
        if t:x=gy.star(rows.Y_THETA,x)
        a=shift(x,False,names.__getitem__,theta=t)
        assert shift(a,True,rev.__getitem__,theta=t)==x
        k=(x,)
        q=(a,)
        if t and rng.randrange(2):
            k=(star_border(False),)+k
            q=(star_border(True),)+q
        ok=dc.admissible(False,k)
        assert ok==dc.admissible(True,q),(x,a)
        c['ok'if ok else'blocked']+=1
        if ok and not t:
            assert dc.decode(True,q)==bridge.to_BT(dc.out(False,dc.decode(False,k)))
            c['actual']+=1
    return c


if __name__=='__main__':print(trial())
