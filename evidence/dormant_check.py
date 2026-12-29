"""按真正的 Y 支号和 BT 展开，检查带孤立标记的整段。"""
from __future__ import annotations

from collections import Counter
from random import Random
from experimental import dormant as dm
from full import weak_y as wy
from low.native_bt import bt_step,_word
from low import bridge


def test(degrees=4, count=48, seed=32659):
    rng=Random(seed)
    C=Counter()
    for d in range(degrees):
        u,v=dm.tip(d)
        for t in range(count):
            s=t%5+1
            y,b=dm.pair(d,s)
            assert y==wy.step(u,s-1) and b==bt_step(v,s-1)
            if d==0:assert bridge.to_BT(y)==b
            for _ in range(12):
                if not y or len(y)>19 or len(tuple(_word(b)))>100 or max(y)>10**15:break
                F=dm.Chart.read(y,d)
                if y[-1]==1:C["successor"]+=1
                elif len(y)-1 in F.marks:C["high"]+=1
                else:C["ordinary"]+=1
                n=rng.choice((0,0,1,1,2,2,3))
                if n and len(y)>7:n=min(n,1)
                y,b=dm.descend(y,b,d,n)
                if rng.random()<.24 and len(y)>2:
                    j=rng.randint(2,len(y))
                    y,b=y[:j],b[:j]
                C["steps"]+=1
    return C

if __name__=="__main__":
    import sys
    print(test(*map(int,sys.argv[1:])))

