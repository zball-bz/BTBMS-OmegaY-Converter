"""带多级费用的饱和表，在真实下降中从右端多次展开。"""
from __future__ import annotations
from random import Random
from collections import Counter
from low.native_bt import _word,_prefix,_copy,bt_step,show_bt
from full.embedding import bt_standard
from .priced import *


def trees(n,seed=622):
    root=dc.decode(True,(op.FB,))
    rng=Random(seed)
    prices=[((),)*i for i in range(6)]+[((),bare(0)),s.epsilon(True,0)]
    for _ in range(n):
        starts=sorted(rng.choices(prices[1:],k=rng.randrange(2,6)),reverse=True)
        c=tuple((2,mount(v,3))for v in starts)
        t=root+(c+bare(*([2]*rng.randrange(3))),)
        if not bt_standard(t):continue
        for i in range(16):
            t=bt_step(t,rng.randrange(1,4))
            k=len(tuple(_word(t)))
            if k>=64:t=_prefix(t,rng.randrange(14,51))
            if len(t)<4:break
            yield t


def trial(n=180,seed=622):
    cnt=Counter()
    result={}
    for t in trees(n,seed):
        if not ep.fe.is_epsilon(t):continue
        for b in dc.encode(True,t):
            if b>=B1 or b<op.FB or b in result:continue
            if s.leaves(True,b):
                b=s.rename(True,b,{v:s.epsilon(True,i)for i,v in enumerate(s.leaves(True,b))})
                cnt['leaves']+=1
            try:
                y=translate(b,True)
                assert translate(y)==b
            except Exception:
                print('ERROR',show_bt(t),flush=True)
                print(b,flush=True);raise
            result[b]=y
            cnt['n']+=1
    assert [result[b]for b in sorted(result)]==sorted(set(result.values()))
    return cnt


if __name__=='__main__':print(trial())
