"""第一自返分界的高叶、双向回算和真实低段比较。"""
from collections import Counter
from random import Random
from full import weak_y as wy, template_y_weak as yy
from full.template_natural_checks import anchors
from low import bridge
from .open_front import *


def samples(N,seed=4321):
    rng=Random(seed)
    yield FY
    for _ in range(N):
        h=rng.choice((DZ,DZ+(6,),DZ+(7,),DZ+(17,),EY+(7,),EY))
        for i in range(rng.randrange(1,9)):
            if rng.randrange(5):
                k=min(48,2*h[-1]+3)
                z=h+(rng.randrange(5,k+1),)
            else:z=h+(rng.choice(h)+1,)*rng.randrange(1,3)
            if z<FY and s.py.internal(st.BASE+z):
                h=z
        yield h


def trial(N=1800,seed=4321):
    rng=Random(seed)
    seen=Counter()
    tbl=anchors()
    tbl[dc.out(False,dc.decode(False,(FY,)))]=dc.decode(True,(FB,))
    ys=sorted(tbl)
    inv={z:y for y,z in tbl.items()}
    data=[]
    for d in sorted(set(samples(N,seed))):
        src=s.leaves(False,d)
        z=s.rename(False,d,{v:s.epsilon(False,i)for i,v in enumerate(src)})
        b=translate(z)
        assert translate(b,True)==z,(z,b)
        x=dc.out(False,dc.decode(False,(z,)))
        t=dc.decode(True,(b,))
        if x<=bridge.Y_MAX:
            assert t==bridge.to_BT(x)
            seen['low']+=1
        else:seen['new']+=1
        if rng.randrange(5)==0:
            assert get(False).value(x)==t
            assert get(True).value(t)==x
            seen['whole']+=1
        g=yy.code(st.BASE+z,check=False)
        lab=set(yy.names(g))
        if lab:
            m={v:k for v,k in zip(sorted(lab),sorted(rng.sample(ys,len(lab))))}
            t2=yy.build(g,m)[2:]
            b2=translate(t2,False,tbl.__getitem__)
            assert translate(b2,True,inv.__getitem__)==t2
            ok=dc.admissible(False,(t2,))
            assert ok==dc.admissible(True,(b2,))
            seen['ok' if ok else 'blocked']+=1
        data.append((z,b))
        seen['total']+=1
    data=sorted(set(data))
    assert [b for _,b in data]==sorted({b for _,b in data})
    return seen


if __name__=='__main__':print(trial())
