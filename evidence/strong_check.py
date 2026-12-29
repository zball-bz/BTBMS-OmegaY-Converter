"""有限核对。整词扫描不调用单块的逆投影。"""
from itertools import product
from collections import Counter
from argparse import ArgumentParser
from random import Random
from full import strong as s
from full import weak_y as wy


def all_blocks(length,cap):
    for v in range(4,cap+1):
        for n in range(length):
            for w in product(range(v+1,cap+1),repeat=n):
                yield (v,)+w


def check(length,maximum,pairs,seed):
    rng=Random(seed)
    C=Counter()
    targets=[]
    choices=[s.BASE]
    for d in all_blocks(length,maximum):
        a=s.least(d)
        C['tried']+=1
        if rng.randrange(C['tried'])<pairs:
            targets.append(d)
        if a is None:continue
        C['admitted']+=1
        if a!=s.BASE:
            C['nonempty']+=1
            assert s.pieces(a)[-1]>=d
            assert not s.accepts(a[:-1],d)
        assert len(a)<len(d)+2
        assert s.standard(a+d) and s.accepts(a,d),(a,d)
        if rng.randrange(C['tried'])<pairs:
            choices.append(a+d)
    for _ in range(pairs):
        a=rng.choice(choices)
        d=rng.choice(targets)
        root=a==s.BASE or d[0]<=s.pieces(a)[-1][0]
        incoming=s.accepts(a,d)
        assert incoming==(root and s.standard(a+d)),(a,d)
        b=s.least(d)
        assert incoming==(b is not None and a>=b and (a==s.BASE or s.permits(a,d)))
        C['join' if incoming else 'reject']+=1
    for t in choices[:64]:
        if t==s.BASE:continue
        y=s.normalize(t)
        assert wy.standard(y) and s.form(y)==t
        C['form']+=1
    return dict(C)

if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--length',type=int,default=5)
    p.add_argument('--maximum',type=int,default=10)
    p.add_argument('--pairs',type=int,default=2500)
    p.add_argument('--seed',type=int,default=994)
    print(check(**vars(p.parse_args())))
