"""比较跨父点、有限和参数的投影以及逐步真实上界。"""
from __future__ import annotations
from collections import Counter
from itertools import combinations_with_replacement
from random import Random
from low.bridge import from_BT
from low.native_bt import _word
from .direct_power_cover import *


def anchors(m=3,d=2,n=3):
    st=Counter()
    for size in range(1,m+1):
        for v in combinations_with_replacement(range(d+1),size):
            W=v[::-1]
            if not W[0]:continue
            s=seed(W)
            y,b=cross(W,normal=False)
            assert bt_standard(b)
            y0=normalize(y)
            assert which(y0)==which(b,True)==W
            assert y0==cn.y_diagonal(W)+(cn.y_diagonal(W)[-1]+1,)+s[1:]+(s[-1]+2,)
            for k in range(n):
                a=bt_step(b,k)
                u=wy.step(y,k,check=False)
                assert bt_step(b,k+1)==bpower(W,(a,))
                assert wy.step(y,k+1,check=False)==ypower(W,u)
                st['branches']+=1
            st['points']+=1
    print(dict(st),flush=True)


PARAM=((1,),(1,1),(1,2),(1,2,1),(1,2,2),(1,2,3),
       (1,2,4),(1,2,4,1),(1,2,4,2),(1,2,5),(1,2,5,1),
       (1,2,5,6),(1,2,2,1),(1,2,2,1,2,1))


def upper(n=250,d=2,depth=15,seed0=71):
    rng=Random(seed0);st=Counter()
    for _ in range(n):
        w=tuple(sorted([rng.randrange(d+1)for _ in range(rng.randint(1,4))],reverse=True))
        if not w[0]:w=(1,)
        u=rng.choice(PARAM)
        state=State.start(w,u)
        first=True;plan=[]
        for i in range(depth):
            if len(state.y)>30 or len(state.b)>90 or max(state.y)>5*10**6:break
            k=rng.choice([0,0,1,1,1,2])
            if len(state.y)>15:k=min(k,1)
            plan.append(k)
            t=state.units[-1].t
            kind='weight'if t and t[-1]>1 else 'terminal'if t else 'ordinary'
            try:v=state.step(k,initial=first)
            except Exception:
                print('failed',w,u,plan,state,flush=True);raise
            st[kind]+=1
            if v is None:break
            if first and kind!='weight':first=False
            state=v
        st['cases']+=1
    print(dict(st),flush=True)


def low(n=1200,seed0=775):
    rng=Random(seed0)
    W=(1,);st=Counter();seen=set()
    for i in range(n):
        u=tuple(z for _ in range(rng.randint(1,5))for z in rng.choice(PARAM))
        # 只取成单分量后的相对非增项。
        vals=tuple(sorted(exponents(u),reverse=True))
        b=bpower(W,vals)
        if b in seen:continue
        seen.add(b)
        assert powers_from_bt(b)==(W,vals)
        z=pair_given_exponents(b,from_BT)
        y=from_BT(b)
        if z!=y:
            print('mismatch',show_bt(b),z,y,flush=True)
            raise ArithmeticError
        st['distinct']+=1
    print(dict(st),flush=True)


if __name__=='__main__':
    import sys
    globals()[sys.argv[1]](*map(int,sys.argv[2:]))
