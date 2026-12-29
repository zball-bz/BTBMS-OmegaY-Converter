"""M[d][j] 的逐槽价格界。所有实号按当前物理栈计算。"""
from __future__ import annotations
from random import Random
from collections import Counter
from low.native_bt import bt_step,_prefix,_word,show_bt
from experimental.strong_anchors import K


def _valid(d,j):
    if type(d)!=int or d<0 or type(j)!=int or j<0:raise ValueError("要求 d 和 j 都是自然数")


def cost(d,j,x,p):
    """递归价 E_j(x,p)，所有展开的支付父 p 不变。"""
    _valid(d,j)
    a=x+(d+1)*j
    u=K(a,a)*d
    for _ in range(j):
        a-=d+1
        u=K(a,a)*d+(((a,()),(p,u)),)
    return u


def bound(d):
    _valid(d,0)
    return ((),((0,K(1,1)*(d+1)),))


def branch(d,j):
    _valid(d,j)
    return ((),((0,cost(d,j,1,0)),))


def audit(f,d,j,res,start=0):
    for i,c in enumerate(f):
        x=start+i
        word=()
        for p,h in c:
            while word and word[-1]<h:word=word[:-1]
            word+=(h,)
            ceiling=cost(d,j,x,p)
            assert word<=(ceiling,),(d,j,x,p,word,ceiling)
            assert word<(K(x,x)*d+K(x,p+1),)
            if word==(ceiling,):res["full"]+=1
            if start:res["inside"]+=1
            res["slots"]+=1
            if h:audit(h,d,j,res,x+1)


def test(maxd=4,maxj=5,N=35,seed=511):
    q=Random(seed);r=Counter()
    for d in range(1,maxd+1):
        for j in range(maxj+1):
            G=branch(d,j)
            assert bt_step(bound(d),j)==G
            r["branches"]+=1
            for _ in range(N):
                f=G
                for t in range(50):
                    if not f:break
                    audit(f,d,j,r)
                    r["tables"]+=1
                    f=bt_step(f,q.choice((0,0,0,1,1,2,3,4)))
                    size=len(tuple(_word(f)))
                    if size>1250:break
                    if size>180 or size>8 and q.random()<.16:
                        f=_prefix(f,q.randint(2,size-1))
    return r


if __name__=='__main__':
    import sys
    print(test(*map(int,sys.argv[1:])))
