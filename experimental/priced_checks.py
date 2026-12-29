"""检验交替组的候选资格、末位类型、换侧与高参数。"""
from collections import Counter
from random import Random
from full import weak_y as wy, template_y_weak as yy
from full.template_natural_checks import anchors
from .priced import *
from . import wider as short
from . import terminal_type as t
HIGH=short.Y1
from .wider_checks import samples as earlier


def samples(N,seed=8843):
    rng=Random(seed)
    yield Y1
    for _ in range(N):
        h=HIGH+((27,29)if rng.randrange(2)else ())
        if rng.randrange(2):h+=(26,)*rng.randrange(4)
        if rng.randrange(2):h+=rng.choice(((25,),(25,42),(25,42,58),(25,41),(25,17),(25,17,26),(25,17,26,27,29),(25,17,26,25),(25,17,26,25,17),(25,16,33)))
        for i in range(rng.randrange(2,11)):
            if rng.randrange(4):
                k=min(180,2*h[-1]+3)
                z=h+(rng.choice(h[4:])+rng.choice((0,1,3,4,5,6,7,8)),)if rng.randrange(3) else h+(rng.randrange(5,k+1),)
            else:z=h+(rng.choice(h)+1,)*rng.randrange(1,3)
            if z<Y1 and s.py.internal(s.st.BASE+z):h=z
        if h<Y1 and s.py.internal(s.st.BASE+h):yield h


def inspect(bt,d,seen):
    for z in s.walk(dc.tree(bt,d)):
        x=t.letter(bt,z)
        y=t.via_lift(bt,z)
        assert x==y,(bt,z,x,y)
        seen['type']+=1


def trial(N=3600,seed=8843):
    rng=Random(seed)
    seen=Counter()
    tbl=anchors()
    tbl[dc.out(False,dc.decode(False,(Y1,)))]=dc.decode(True,(B1,))
    ys=sorted(tbl)
    inv={z:y for y,z in tbl.items()}
    data=[]
    for d in sorted(set(samples(N,seed))|set(earlier(N//2,seed))):
        src=s.leaves(False,d)
        z=s.rename(False,d,{v:s.epsilon(False,i)for i,v in enumerate(src)})
        try:b=translate(z)
        except Exception:print("FAIL",z,flush=True);raise
        try:assert translate(b,True)==z,(z,b)
        except Exception:print("FAILBT",z,b,flush=True);raise
        x=t.letter(False,z)
        if x not in (None,'*'):x=s.epsilon(True,s.index(False,x))
        assert t.letter(True,b)==x,(z,b,t.letter(False,z),t.letter(True,b))
        inspect(False,z,seen)
        inspect(True,b,seen)
        if z<=HIGH:seen['early']+=1
        elif s.stable(False,dc.tree(False,z).head):seen['stable']+=1
        else:seen['new']+=1
        g=yy.code(s.st.BASE+z,check=False)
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
