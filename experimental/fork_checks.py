"""用每个真实末键检查能否穿过较早父号的饱和边。"""
from __future__ import annotations
from collections import Counter
from random import Random
from full import grades as gr,weak_y as w
from low.native_bt import bt_step,_prefix,_word
from . import m_open as op
from .fork_band import Fork,F,G,V,bare
from .low_fork_lower import insert
from .m_packets import zero


def pair(d,k,p):return G(d,p),F(d,k,p+1,p)


def fee(d,k,p):
    return (op.named(p,d),)+(((k,()),) if k else ())


def physical(d,k,f,limit,out,stack=()):
    start=len(stack)
    stack=list(stack)
    for off,col in enumerate(f):
        x=start+off
        end=next((i for i in range(off+1,len(f))if not f[i]or f[i][0][0]<x),len(f))
        body=f[off+1:end]
        j=0
        while body[2*j:2*j+2]==pair(d,k,x+2*j):j+=1
        assert body<=tuple(c for i in range(limit)for c in pair(d,k,x+2*i))+(G(d,x+2*limit),)
        assert j<=limit
        key=gr._move(body,lambda a:(0,a)if a<x else(1,a-x))
        stack.append([None,j,key])
        U=()
        out['positions']+=1
        for r,(p,h) in enumerate(col):
            U=op.add(U,gr.key(h,x))
            out['slots']+=1
            assert U<=fee(d,d,p)+(bare,)
            gp=stack[p][0]
            if gp is not None:
                left=(op.named(gp,d),)
                assert U<=left
                if U==left:
                    if r:out['from_inside']+=1
                    charge=U
                    for t,a in col[r+1:]:
                        assert t==gp
                        charge=op.add(charge,gr.key(a,x))
                    assert charge<=fee(d,k,gp),(x,p,gp,col)
                    out['return']+=1
                    if charge==fee(d,k,gp):
                        assert j<stack[gp][1]
                        out['advance']+=1
            if U==fee(d,d,p)+(bare,):
                assert r+1==len(col)
                stack[-1][0]=p
                out['saturated']+=1
            if (op.named(p,d),)<=U<=fee(d,d,p) and r+1==len(col):
                assert key<stack[p][2]
                out['early']+=1
            if h[1]:physical(d,k,h[1],limit,out,stack)


def history(deg=3,count=20,seed=26):
    out=Counter()
    rng=Random(seed)
    for d in range(deg+1):
        for k in range(d+1):
            v=Fork(d,k)
            for n in range(6):
                b0=bt_step(v.bt(),n)
                assert b0==v.run(n)
                for _ in range(count):
                    b=b0
                    for _ in range(44):
                        if not b:break
                        physical(d,k,gr.encode(b,check=False),n,out)
                        out['tables']+=1
                        b=bt_step(b,rng.choice([0,0,1,1,2,3]))
                        size=len(tuple(_word(b)))
                        if size>1000:break
                        if size>180 or (size>6 and rng.random()<.06):b=_prefix(b,rng.randint(1,size-1))
    return out


def transport(deg=2):
    out=Counter()
    def h(p,d=0):return w.extend((),p,d)
    for d in range(deg+1):
        for k in range(d+1):
            for p in (2,4,6):
                y=w.step(Fork(d,k).y(),10)[:-1]
                right=tuple(range(p+4,len(y),2))
                g=p+1
                a=w.encode(y,check=False)
                assert all(a[s][g]==h(p)and a[s][p]==h(p,k)for s in right)
                y1,r1,f=insert(y,right,g,h(p))
                y2,r2,j=insert(y1,r1,p,h(p,d+1),f(g))
                H=j(f(p))
                G=j(f(g))
                b=w.encode(y2,check=False)
                assert b[H][p]==h(p,d)and b[H][g]
                for s in r2:
                    assert b[s][g]and b[s][p]>=h(p,d)
                    assert b[s][G]>=h(H)and b[s][H]>=h(H,k)
                y3,r3,u=insert(y2,r2,p,h(p,d+1),g)
                a3=w.encode(y3,check=False)
                assert all(a3[s][u(p)]>=h(u(p),d)for s in r3)
                out['visits']+=1
                out['longest']=max(out['longest'],len(y3))
    return out

if __name__=='__main__':
    import sys
    print(transport())
    print(history(*map(int,sys.argv[1:])))
