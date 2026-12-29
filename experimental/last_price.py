"""检查每张实际可见栈的全额付款链，见 last_price.md。"""
from __future__ import annotations

from collections import Counter
from itertools import combinations_with_replacement
from random import Random

from full import grades
from low.native_bt import bt_step
from .cnf_upper import bt_diagonal


def _check(exponents):
    if not exponents or not exponents[0] or any(a < b for a,b in zip(exponents,exponents[1:])):
        raise ValueError("需要非空递降串且首项为正")


def stack_depths(bt, exponents):
    """按深度优先次序返回每个真实物理位置的 (全额深度, 位置序号)。
    读入未压缩标准 BT。包含双宿主的内部位置。"""
    _check(exponents)
    cap = tuple((d, ()) for d in exponents)
    def walk(forest, stack):
        stack = list(stack)
        for col in forest:
            x = len(stack)
            w = ()
            for p,h in col:
                if not (0 <= p < x):raise ValueError("不可见父号")
                j=0
                while j<len(h) and h[j]==((x,()),(x,())):j+=1
                k=(j,h[j:])
                while w and w[-1]<k:w=w[:-1]
                w=w+(k,)
                if w>cap:raise ValueError("出现超过上限的列前缀")
            v = 1 + stack[col[-1][0]] if w==cap else 0
            yield v,x
            stack.append(v)
            for _,h in col:
                if h:yield from walk(h, stack)
    return tuple(walk(bt, []))


def audit(bt, exponents, r):
    result=stack_depths(bt,exponents)
    top=max((v for v,x in result),default=0)
    if top>r:raise ValueError((exponents,r,top))
    return top


def test(cases=60, seed=1667):
    rng=Random(seed)
    counts=Counter()
    seen=set()
    for length in range(1,5):
        for seq in combinations_with_replacement(range(4),length):
            if seq[-1]==0:continue
            seq=seq[::-1]
            for rep in range(cases):
                r=1+rep%6
                b=bt_diagonal(seq,r+1)
                before=audit(b,seq,r)
                assert before==r
                for t in range(20):
                    if not b or len(repr(b))>7000:break
                    seen.add(b)
                    n=rng.choices(range(4),weights=(5,6,3,1))[0]
                    a=grades.encode(b,check=False)
                    b=bt_step(b,n)
                    assert grades.decode(grades.step(a,n))==b
                    after=audit(b,seq,r)
                    assert after<=before,(seq,r,before,after)
                    counts[n]+=1
                    before=after
    print("标准生成词",len(seen),"取支",sum(counts.values()),"分布",dict(sorted(counts.items())))


if __name__=="__main__":
    test()
