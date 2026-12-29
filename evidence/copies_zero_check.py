"""复算全额深度及倒数第二笔的连续链。"""
from __future__ import annotations
from random import Random
from collections import Counter
from itertools import combinations_with_replacement
from experimental import copies_zero as cf
from experimental import cnf_upper as cnf
from experimental.diagonal import Point
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step,_word,_prefix


def run(D=3,w=2,M=3,R=4,num=12,seed=120823):
    rng=Random(seed)
    result=Counter()
    for h in range(1,w+1):
        for a in combinations_with_replacement(range(1,D+1),h):
            p=a[::-1]
            for r in range(1,R+1):
                for n in (1,2,3):
                    cf.cover(p,r,n)
                    result["positive"]+=1
                for m in range(1,M+1):
                    v=p+(0,)*m
                    q=Point(v,r)
                    y,b=q.y(),q.bt()
                    assert wy.standard(y) and bt_standard(b)
                    assert Point.from_y(y)==q==Point.from_bt(b)
                    result["points"]+=1
                    for i in range(num):
                        n=i%5
                        if i<5:
                            c,s=cf.cover(v,r,n)
                            z=wy.step(y,n)
                            assert len(c)==len(z)+s
                            word=wy.encode(z)
                            j=len(v)-1
                            prof=cnf.profiles(z)
                            for x in range(1,len(word)):
                                for t,h1 in enumerate(word[x]):
                                    g=cnf.price(h1,prof,v)
                                    assert g<=cnf.word(v if j<=t<j+r else v[:-1])
                            result["covered"]+=1
                        u=bt_step(b,n)
                        for k in range(18):
                            if not u:break
                            a0,a1=cf.guard(u,v,r,n)
                            if k==0:assert a0==n and a1==n+1
                            result["descendants"]+=1
                            result["full"]+=a1
                            u=bt_step(u,rng.choice((0,0,1,1,2,2,3)))
                            N=len(tuple(_word(u)))
                            if N>135 or (N>2 and rng.random()<.2):
                                u=_prefix(u,rng.randint(1,min(134,N)))
    return result

if __name__=="__main__":
    import sys
    print(run(*map(int,sys.argv[1:])))

