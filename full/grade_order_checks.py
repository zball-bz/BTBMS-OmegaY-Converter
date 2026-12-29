from full.detached_checks import samples
from low.native_bt import _word, _prefix, bt_step
from random import Random
from collections import Counter
if __package__:
    from .grade_order import *
else:
    from grade_order import *


def sample(count,rng):
    out=set(samples(20))
    for _ in range(count):
        b=bt_step(LIMIT,rng.randrange(1,12))
        for i in range(11):
            if not b:break
            out.add(b)
            b=bt_step(b,rng.choice([0,1,1,1,2,3]))
            n=len(tuple(_word(b)))
            if n>52 or rng.randrange(4)==1:b=_prefix(b,rng.randint(1,min(52,n))if n else 0)
    return sorted(out)


def check(n=350,seed=158003):
    rng=Random(seed)
    data=sample(n,rng)
    counts=Counter()
    prev=()
    for b in data:
        g=gr.encode(b,check=False)
        ns=set(marks(g))
        if not ns-{0}:continue
        f=contract_order(ns)
        c=assign(b,f,check=False)
        assert bt_standard(c)
        if c!=b:counts["shrunk"]+=1
        u=right(b,lambda d:3*d,check=False)
        assert bt_standard(u) and prev<u
        prev=u
        counts["positive"]+=1
        s=0
        for i in sorted(ns-{0}):
            s+=1+int((i-s)%2==0)+2*rng.randrange(4)
            f[i]=s
        a=assign(b,f,check=False)
        assert bt_standard(a)
        rev={v:k for k,v in f.items()}
        assert assign(a,rev,check=False)==b
        def tamper(h):
            return tuple(tuple((p,(d+rng.randrange(3) if d else d,tamper(t))) for p,(d,t) in c)for c in h)
        v=tamper(g)
        t=gr.decode(v)
        if gr.encode(t,check=False)!=v:continue
        p=bt_standard(t)
        assert p==bt_standard(compressed(t,check=False))
        assert p==bt_standard(right(t,lambda d:2*d,check=False))
        counts["again" if p else "negative"]+=1
    print(counts)


if __name__=="__main__":
    check()
