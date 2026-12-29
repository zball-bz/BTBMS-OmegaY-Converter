"""D 前后换算及有序重标检查。"""
from collections import Counter
from random import Random
from full import template_y_weak_epsilon as ep
from full.template_natural_checks import anchors
from .closed_front import *


def words(N,seed=1428):
    rng=Random(seed)
    for i in range(N):
        d=rng.choice(((4,9),(4,9,14),(4,9,13),(4,9,14,15,17)))
        for _ in range(rng.randrange(2,10)):
            q=rng.choice(d)
            if rng.randrange(4):
                k=min(2*d[-1]+2,37)
                u=d+(rng.randrange(5,k+1),)
            else:u=d+(q+1,)*rng.randrange(1,4)
            if u<border(False)and py.internal(st.BASE+u):d=u
        yield d


def trial(N=2000,seed=1428):
    rng=Random(seed)
    seen=Counter()
    tbl=anchors()
    tbl[dc.out(False,dc.decode(False,(star_border(False),)))]=dc.decode(True,(star_border(True),))
    ys=sorted(tbl)
    inv={z:y for y,z in tbl.items()}
    prev=()
    data=[]
    for d0 in sorted(set(words(N,seed))):
        a=s.leaves(False,d0)
        z=s.rename(False,d0,{v:s.epsilon(False,j)for j,v in enumerate(a)})
        t=translate(z)
        assert translate(t,True)==z,(z,t)
        names=s.leaves(False,z)
        assert tuple(s.epsilon(True,j) for j in range(len(names)))==s.leaves(True,t)
        for e in (False,True):
            if not e and not names:continue
            lab=set(yy.names(read_y(z)))
            if not e:
                t1=s.rename(False,z,{v:s.epsilon(False,j*3+1)for j,v in enumerate(names)})
                z1=s.rename(True,t,{v:s.epsilon(True,j*3+1)for j,v in enumerate(s.leaves(True,t))})
                assert forward(t1)==z1,(t1,z1)
                seen['leaves']+=1
            else:
                if not lab:continue
                m={v:k for v,k in zip(sorted(lab),sorted(rng.sample(ys,len(lab))))}
                t2=yy.build(read_y(z),m)[2:]
                h=gy.star(rows.Y_THETA,t2)
                b2=right(h,False,tbl.__getitem__)
                assert right(b2,True,inv.__getitem__)==h
                ok=dc.admissible(False,(h,))
                assert ok==dc.admissible(True,(b2,))
                seen['ok' if ok else 'blocked']+=1
        data.append((z,t))
        seen['total']+=1
    data=sorted(set(data))
    assert [b for _,b in data]==sorted({b for _,b in data})
    return seen


def read_y(d):return yy.code(st.BASE+d,check=False)


if __name__=='__main__':print(trial())
