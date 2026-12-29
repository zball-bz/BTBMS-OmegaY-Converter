"""完整 [D,D⋆t) 的四行字母切口、相邻弱名合并及两侧互校。"""
from __future__ import annotations
from collections import Counter
from random import Random
from full.template_three_rows_checks import fragments
from full import weak_y as wy
from full.embedding import bt_standard
from .enrich_rows import *
from .enrich_tree_checks import ground
from .self_front_checks import fragments as four
from .direct_closure_checks import gap


def test(n=650,m=5,seed=8971):
    rng=Random(seed)
    basic=[z for z in fragments(n=m) if any(yw.names(island(False,z)))]
    basic.extend(z for z in four(n=m+2,cap=24)if any(yw.names(island(False,z))))
    q=Counter()
    labels=[ground(5),ground(6),ground(7),ground(8),ground(9),ground(10),
            dt.START,advance(ZERO),dt.advance(ZERO),
            Pair((1,),((),)),Pair((1,2),((),((0,()),)))]
    vals={p.y:p for p in labels}
    H=Pair((1,4),dt.db.read((1,4)).bt())
    high=unpack(H)
    for _ in range(n):
        slots=[rng.choice(basic)for _ in range(rng.randrange(1,4))]
        d=rows.Y_THETA
        for e in sorted(slots,reverse=True):d=rows.gy.star(d,e)
        g=island(False,d)
        mkey=sorted(set(yw.names(g)))
        temp=dict(zip(mkey,sorted(rng.sample(labels,len(mkey)),key=lambda u:u.y)))
        u=yw.build(g,{a:v.y for a,v in temp.items()})[2:]
        def oracle(x):return vals[x].b
        try:
            b=front.right(u,False,oracle)
            z=pack(append(high,u,b))
        except ValueError:
            q["rejected"]+=1
            continue
        try:
            l=vicinity(z.y);r=vicinity(z.b,True)
            assert gap(l)==gap(r),(z,l,r)
            if r.exact:assert z==r.lower
            else:
                for t in {r.lower,r.upper}:
                    assert wy.standard(t.y)and bt_standard(t.b),t
                q["gaps"]+=1
                word=list(yw.names(island(False,u)))
                j=next(i for i,v in enumerate(word)if v in ((1,3,5),(1,3,6),(1,3,7),(1,3,8),advance(ZERO).y))
                k=vicinity(word[j])
                if k.upper.y in word[:j]:q["ties"]+=1
                q['inside']+=int(j+1<len(word))
            q["pairs"]+=1
        except Exception:
            print('error',z,u,b,flush=True)
            raise
    print(dict(q))


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
