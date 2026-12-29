from .priced import *
from low.native_bt import _prefix,_word,show_bt,bt_step
from full.embedding import bt_standard
from random import Random
from collections import Counter


def letters(N,seed=1289):
    rng=Random(seed)
    p=dc.decode(True,(op.FB,))
    old=[((),)*j for j in range(7)]+[((),bare(0)),((),bare(0),()),((),bare(0,0)),s.epsilon(True,1)]
    for _ in range(N):
        row=tuple((2,mount(v,3))for v in reversed(sorted(rng.choice(old)for _ in range(rng.randrange(1,6)))))
        t=p+(row,)
        if not bt_standard(t):continue
        for i in range(rng.randrange(1,9)):
            yield t
            n=len(tuple(_word(t)))
            if n>=52:t=_prefix(t,rng.randrange(14,50))
            t=bt_step(t,rng.randrange(1,4))
            if len(t)<4:break


def run(n=450,seed=4321):
    out=Counter()
    data={}
    for b in letters(n,seed):
        if not ep.fe.is_epsilon(b):continue
        for z in dc.encode(True,b,check=False):
            if z<op.FB or z>=B1:continue
            t=s.rename(True,z,{w:s.epsilon(True,i)for i,w in enumerate(s.leaves(True,z))})
            if t in data:continue
            try:
                y=translate(t,True)
                assert translate(y)==t
                data[t]=y
                out['n']+=1
                if s.stable(True,dc.tree(True,t).head):out['self']+=1
                if s.leaves(True,t):out['eps']+=1
            except Exception:
                print('failed',show_bt(b),flush=True)
                print('term',t,flush=True)
                raise
    order=sorted(data)
    for x,y in zip(order,order[1:]):
        assert data[x]<data[y],(x,data[x],y,data[y])
    return out


if __name__=='__main__':print(run())
