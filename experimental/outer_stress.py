from __future__ import annotations
from random import Random
from collections import Counter
from .outer import *
from .closed_front_checks import words
from low.native_bt import _word,_prefix,show_bt,bt_step
from full.embedding import bt_standard


def trials(n,seed=687):
    rng=Random(seed)
    root=dc.decode(True,(op.FB,))
    atoms=sorted({(4,),(4,6),(4,7),(4,8),(4,9),(4,9,14),(4,9,14,15,17),op.EY})
    forms=[(8,),(8,12),(8,13),(8,16),(8,17),(8,17,26),(8,17,26,27,29)]
    g=sorted({take_b(sf.ts.blocks(dc.decode(True,(translate(op.EY+y),)))[1])for y in forms},key=give_b)
    e=[translate(q)for q in atoms]
    keys=[]
    for _ in range(86):
        a=tuple(sorted(rng.choices(g,k=rng.randrange(3)),key=give_b,reverse=True))
        b=tuple(sorted(rng.choices(e,k=rng.randrange(3)),reverse=True))
        w=Zone(a,b,rng.choice(((),((),),s.epsilon(True,0))))
        if w==Zone():continue
        keys.append(install_b((tw.Weak(1,w),),(0,3),4))
    for j in range(n):
        row=tuple((2,h)for h in sorted(rng.choices(keys,k=rng.randrange(1,4)),reverse=True))
        t=root+(row,)
        if not bt_standard(t):continue
        for i in range(rng.randrange(1,5)):
            yield t
            t=bt_step(t,rng.randrange(1,3))
            if len(tuple(_word(t)))>95:t=_prefix(t,rng.randrange(16,83))


def trial(n=680,seed=687):
    c=Counter()
    data={}
    for b in trials(n,seed):
        if not ep.fe.is_epsilon(b):continue
        for t in dc.encode(True,b):
            if not op.FB<=t<=B1:continue
            a=s.rename(True,t,{u:s.epsilon(True,i)for i,u in enumerate(s.leaves(True,t))})
            if a in data:continue
            try:
                y=translate(a,True)
                assert translate(y)==a
            except Exception:
                print("FAIL",show_bt(((),)+a),flush=True);raise
            data[a]=y
            c['n']+=1
            if s.leaves(True,a):c['leaves']+=1
            if s.stable(True,dc.tree(True,a).head):c['self']+=1
    assert [data[v]for v in sorted(data)]==sorted(set(data.values()))
    return c


if __name__=='__main__':print(trial())
