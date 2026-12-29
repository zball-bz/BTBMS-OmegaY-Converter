"""核对 direct_back_profile 中的全列后体界和末槽严格改进。"""
from __future__ import annotations
from .direct_back import *
from .direct_words import dm
from .direct_profile import rel,prices
from low.native_bt import _word,_key,_prefix
from random import Random
from collections import Counter
from functools import lru_cache


def issued(v,p,x):
    return tuple((p,dm._L(x,u))for u in v)


def stop(t,k,p):
    return next((j for j in range(k,len(t))if not t[j]or t[j][0][0]<p),len(t))


@lru_cache(maxsize=8192)
def view(v,y,t):
    # 签名用可见栈自身列号。
    q=v+(0,)
    x=y+1
    upper=(issued(q,y,x),((x,()),(y,())))
    if not t<upper:return None
    high=[]
    i=0
    while i<len(t):
        x=y+i+1
        if t[i]!=issued(q,y,x):break
        k=stop(t,i+1,x)
        u=t[i+1:k]
        for c in u:
            if c[0][0]!=x:continue
            assert not c[0][1] and (len(c)==1 or c[1][0]<y),(v,y,x,t)
        high.append(_key(u,x))
        i=k
    assert all(a>=b for a,b in zip(high,high[1:]))
    e=tuple(high)
    value=0
    if i<len(t):
        x=y+i+1
        col=issued(v,y,x)
        assert t[i]<=col,(v,y,t,i)
        if t[i]==col:
            u=t[i+1:stop(t,i+1,x)]
            assert _key(u,x)<_key(t,y)
            code=view(v,x,u)
            assert code and code[0]<=e
            if code[0]==e:value=code[1]+1
    return e,value,i


def walk(top,b,r):
    h=top.core.tree.bt()[1:-2]
    v=top.core.tree.rows[-1][0]
    C=tuple((k,False)for k in v)
    def scan(f,seen):
        a=list(seen);start=len(a)
        for i,c in enumerate(f):
            y=len(a)
            t=f[i+1:stop(f,i+1,y)]
            old=_key(t,y)
            fees=tuple(prices(c,y))
            own=fees[-1][1]if fees else ()
            body=view(v,y,t)if own<=C else None
            q=rel(t,y)>=h and own<=C
            for j,(p,fee)in enumerate(fees):
                ref,high,plain,earlier=a[p]
                r['fees']+=1
                if plain and (p<start or y-p>len(h)):
                    assert fee<=C
                    if fee==C:
                        assert j+1==len(c)and body
                        r['first']+=1
                if not ref:continue
                if p>=start and y-p<=ref[2]:
                    assert c==issued(v+(0,),p,y)
                    r['exception']+=1
                    continue
                assert fee<=C,(p,y,c,t,fee,C)
                if fee==C:
                    assert j+1==len(c)and body
                    assert old<earlier
                    assert body[:2]<ref[:2]
                    r['strict']+=1
                    r['paying_root']+=int(p==c[0][0])
                    r['lower_primary']+=int(body[0]<ref[0])
            a.append((body,own,q,old))
            r['positions']+=1
            if body and body[0]:
                r['readable_marks']+=1
                r['payloads']+=sum(1 for u in body[0]if u)
            for _,u in c:
                if u:scan(u,a)
    scan(b,())
    r['charts']+=1


def test(count=1400,d=3,m=4,steps=28,seed=345):
    rng=Random(seed)
    r=Counter()
    for _ in range(count):
        k=rng.randint(0,d)
        w=tuple(sorted([k]+[rng.randint(0,k)for _ in range(rng.randint(int(k==0),m))],reverse=True))
        a=(k+1,)
        direct=Direct(((a,()),(w,((w+(0,),()),))))
        top=bracket(direct.bt()+(((3,()),(2,())),),True)
        if not top:continue
        plan=[rng.randint(1,3)]
        b=bt_step(top.bt(),plan[-1])
        for j in range(steps):
            if not b:break
            try:walk(top,b,r)
            except Exception:
                print(top,plan,show_bt(b)[:1400],flush=True)
                raise
            n=rng.choice([0,0,1,1,1,2,2,3])
            plan.append(n)
            b=bt_step(b,n)
            size=sum(1 for _ in _word(b))
            if size>750:break
            if size>180 or size>12 and rng.random()<.08:
                end=rng.randrange(size//2,size)
                b=_prefix(b,end)
                plan.append(-end)
        r['cases']+=1
    print(dict(r))


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
