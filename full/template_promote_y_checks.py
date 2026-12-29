"""Y 升层、双裸及直接反读的局部检验。"""
from collections import Counter
from itertools import product
from random import Random
if __package__:
    from .template_promote_y import *
else:
    from template_promote_y import *


def heads(last=4,bound=17):
    c=Counter()
    for n in range(last+1):
        for tail in product(range(7,bound+1),repeat=n):
            h=(4,)+tail
            a=internal(st.BASE+h)
            assert a==admits(h),h
            c["ok" if a else "no"]+=1
            if not a:continue
            g=cut(h)
            if any(w.kids for w in yy.names(g)):c["mixed"]+=1
            w,old,high=higher_solid(h)
            assert dc.admissible(False,w), (h,w)
            assert unroll(w,old,high)==h,(h,w)
    return c


def words(n=7,m=13):
    def go(t):
        yield t
        if len(t)<n:
            for x in range(4,m+1):
                z=t+(x,)
                if not st.standard(z):break
                yield from go(z)
    return go(st.BASE)


def check(n=7,m=13):
    c=Counter()
    prev=()
    for t in words(n,m):
        w=dc.encode(False,t,check=False)
        x=decode(w,check=False)
        assert prev<x and level_word(x) and encode(x,check=False)==w,(t,w,x,encode(x,check=False))
        if x[3:] and x[3]>7 and 7 in x:
            c["both"]+=1
            if hat(x[:x.index(7)])<w[0]: c["erased"]+=1
        prev=x
        c["all"]+=1
    return c


if __name__=="__main__":
    print(heads())
    print(check())
