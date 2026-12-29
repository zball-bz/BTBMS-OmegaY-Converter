"""重复族反向估计的物理不变量。见 experimental/dormant_lower.md。"""
from __future__ import annotations
from collections import Counter
from random import Random
from experimental.dormant import _L,_J,pair,tip
from low.native_bt import bt_step,show_bt,_prefix,_word
from full.embedding import bt_standard


def head(f,x,i,d):
    """本层位置的 (m,k) 前缀。x 是可见栈的列号，i 是在 f 内的下标。"""
    j=i+1
    while j<len(f) and f[j]==((x,_J(x+j-i,d)),):
        j+=1
    m=j-i-1
    k=0
    if j<len(f):
        for p,h in f[j]:
            if p==x and h==_L(x+j-i,d):k+=1
            else:break
    return m,k


def audit(t,d,stats,maximum=None):
    if not t:return
    def go(f,st,inner):
        s=list(st)
        for i,c in enumerate(f):
            x=len(s)
            mk=head(f,x,i,d)
            if maximum is not None:assert mk<=maximum
            stats['positions']+=1
            closed=not c or len(c)==1 and not c[0][1]
            start=1 if c and not c[0][1] else 0
            oldest=mk if closed else s[c[start][0]][1]
            assert mk<=oldest,(show_bt(t),x,mk,oldest)
            s.append((mk,oldest))
            n=0
            for p,h in c:
                if h==_J(x,d):
                    assert c==((p,h),)
                    assert i+1>=len(f)or not f[i+1] or f[i+1][0][0]<x
                    assert s[p][0][0]>0
                    stats['marks']+=1
                else:
                    assert h<=_L(x,d)
                    if h==_L(x,d):n+=1
                    if n:
                        stats['charged']+=1
                        stats['inner']+=inner
                        assert n<=s[p][0][1],(show_bt(t),x,p,n,s[p],c)
                if h:go(h,s,True)
    go(t,[],False)


def test(degrees=4,cases=160,seed=52):
    rng=Random(seed)
    stats=Counter()
    for d in range(1,degrees+1):
        _,bt=tip(d)
        assert bt_standard(bt)
        for _ in range(cases):
            s=rng.randrange(1,7)
            b=pair(d,s)[1]
            assert b==bt_step(bt,s-1)
            n=rng.randrange(6)
            b=bt_step(b,n)
            upper=(s-1,n+1)
            assert head(b,0,0,d)==upper
            steps=[]
            for i in range(70):
                if not b:break
                try:audit(b,d,stats,upper)
                except Exception:
                    print(d,s,n,steps)
                    raise
                stats['tables']+=1
                j=rng.choice([0,0,0,1,1,1,2,2,3])
                b=bt_step(b,j)
                steps.append(j)
                ln=len(tuple(_word(b)))
                if ln>320 or ln>2 and rng.random()<.19:
                    m=rng.randrange(max(2,ln//2),ln)
                    b=_prefix(b,m)
                    steps.append(-m)
                if ln>1400:break
    return stats

if __name__=='__main__':
    import sys
    print(test(*map(int,sys.argv[1:])))

