"""直接树的反读、交叉排序、原生真支覆盖测试。"""
from random import Random
from collections import Counter
from .direct_cover import *


def inputs(rng,n,d,maximum):
    def make(h):
        if h==1:return ()
        first=rng.randint(1,h-1)
        children=make(first)
        other=make(h-first)
        e=rng.randint(0,d)
        return tuple(sorted(((e,children),)+other,reverse=True))
    def safe(s):return all(s>u and safe(u)for e,u in s)
    for i in range(n):
        h=rng.randint(2,maximum)
        t=make(h)
        if safe(t):yield t


def encoded(s):
    cols=[()]
    def fill(x,t):
        for e,u in t:
            z=child(cols,x,e)
            fill(z,u)
    fill(0,s)
    return wy.decode(tuple(cols))


def probes(rng,n,d):
    yield (1,3,2,5,4,8)
    yield (1,4,3,9,3,9)
    yield (1,4,3,9,9)
    for t in inputs(rng,n,d,12):
        y=encoded(t)
        yield y
    for _ in range(n//5):
        h=rng.randint(1,d)
        s=rng.randint(1,4)
        V=tuple(sorted((rng.randrange(h)for _ in range(s)),reverse=True))
        F=V+(rng.randint(0,V[-1]),)
        U=()
        for j in range(rng.randrange(1,4)):
            U=((F+(0,)*(j+1),()),)+U
        T=(((h,),()),)+((V,U),)*(1+rng.randrange(2))
        if valid(T):yield Direct(T).y()


def test(n=2000,d=2,k=10,seed=138):
    rng=Random(seed);s=Counter()
    known={}
    for y in probes(rng,n,d):
        if y in known:continue
        z=read(y)
        assert z is not None,y
        b=z.bt()
        assert bt_standard(b)and read(b,True)==z,(y,z,show_bt(b))
        known[y]=(z.rows,b)
        s["cases"]+=1
        active=any(f for w,f in z.rows)
        s["active"]+=int(active)
        t=State.start(z)
        plan=[]
        for step in range(k if active else 2):
            m=rng.randrange(3) if len(t.y)<22 else 0
            if step%3==0:m=rng.randrange(2)
            if len(t.y)>37 or len(t.b)>55 or max(t.y)>10**7:break
            plan.append(m)
            try:
                u=t.reveal()
                v=u.step(m)
            except Exception:
                print(y,z,plan,t,flush=True)
                raise
            assert v.b<t.b and v.y==wy.step(t.y,m)
            if u.alias()>0:
                s["alias"]+=1
                if v.alias()<u.alias():
                    s["release"]+=1
                    s["paid"]+=int(m>0)
            s["steps"]+=1
            if not v.y:break
            t=v
    keys=sorted(known)
    for x,y in zip(keys,keys[1:]):
        p,q=known[x];r,t=known[y]
        assert p<r and q<t,(x,p,show_bt(q),y,r,show_bt(t))
    print(dict(s))


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
