"""新字母带的最佳邻界、有限 ε 指标及不命中参数。"""
from collections import Counter
from random import Random
from full import weak_y as wy
from full.embedding import bt_standard
from .enrich_closed import *
from .enrich_tree_checks import ground
from .direct_closure_checks import gap
from .open_front_checks import samples
from .repeated_front_checks import samples as taller
from .frame_checks import samples as framed
from .mobile_checks import samples as growing
from .a138_checks import samples as current


def trial(n=1400,seed=34871):
    rng=Random(seed)
    basic=[z for z in samples(400,seed)if z<border(False) and any(yy.names(yy.code((1,2)+z,check=False)))]
    basic.extend(z for z in taller(550,seed+1) if z<border(False) and any(yy.names(yy.code((1,2)+z,check=False))))
    basic.extend(z for z in framed(500,seed+2) if z<border(False) and any(yy.names(yy.code((1,2)+z,check=False))))
    basic.extend(z for z in growing(500,seed+3) if z<border(False) and any(yy.names(yy.code((1,2)+z,check=False))))
    basic.extend(z for z in current(750,seed+4) if z<border(False) and any(yy.names(yy.code((1,2)+z,check=False))))
    q=Counter()
    labels=[ground(i)for i in range(5,11)]+[
            dt.START,advance(ZERO),dt.advance(ZERO),
            Pair((1,),((),)),Pair((1,2),((),((0,()),)))]
    # 端点 advance(ZERO) 已与三位词 (1,3,6) 相同。抽样须取互异的序数。
    labels=list(dict.fromkeys(labels))
    assert len({z.y for z in labels})==len(labels)==len({z.b for z in labels})
    H=Pair((1,4),dt.db.read((1,4)).bt())
    high=unpack(H)
    for _ in range(n):
        d=rng.choice(basic)
        g=yy.code((1,2)+d,check=False)
        mkey=sorted(set(yy.names(g)))
        temp=dict(zip(mkey,sorted(rng.sample(labels,len(mkey)),key=lambda u:u.y)))
        z=pack(extend(high,g,temp))
        l=vicinity(z.y)
        r=vicinity(z.b,True)
        assert gap(l)==gap(r),(z,l,r)
        if r.exact:assert z==r.lower
        else:
            for t in {r.lower,r.upper}:
                assert wy.standard(t.y)and bt_standard(t.b),t
            q["gaps"]+=1
            word=[temp[v].y for v in yy.names(g)]
            j=next(i for i,v in enumerate(word)if not vicinity(v).exact)
            k=vicinity(word[j])
            if k.upper.y in word[:j]:q["ties"]+=1
            q['inside']+=int(j+1<len(word))
        q["pairs"]+=1
    return q


if __name__=='__main__':print(trial())
