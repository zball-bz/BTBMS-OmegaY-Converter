"""低阶标签的实列复制，内支撑及弱区端点。见 ledge_words.md。"""
from __future__ import annotations

from random import Random
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step, _copy, show_bt
from .cnf_upper import K,I
from .ledge import pair as shorter
from .ledge_port import H,F
from .ridge import pair as first
from .ridge_port import _fire
from .chain_guard import _rel,_rows


def inside(d):
    return ((),((0,K(1,1)*d+I(1)),))


def plug(d,V):
    p=d+2
    weak=tuple(c if c else ((1,()),)for c in _copy(V,0,p))
    return ((),((0,K(1,1)*d+K(1,0)),(0,K(1,1)*d+weak)))


def pair(d):
    if type(d)is not int or d<1:raise ValueError("次数偏移须为正")
    return shorter(d)[0],plug(d,inside(d))


def _marked(h,t,d,p):
    z=H(p,d)
    for i,e in wy.pairs(h):
        z=wy.extend(z,t[i],e)
    return z


def _valid(A,t,y,p,q,d):
    assert len(t)==len(y)
    for j,col in enumerate(wy.encode(y)):
        b=t[j]
        assert A[b][p]>=H(p,d) and A[b][q]>=F(p,q,d)
        for k,a in enumerate(col):
            if a:assert A[b][t[k]]>=_marked(a,t,d,p)


def branch(y,d,n):
    y=tuple(y)
    assert y and y<(1,d+3)
    upper=shorter(d)[0]
    seq=wy.step(upper,len(y)+1)
    A=wy.encode(seq)
    p,q=4,5
    t=tuple(7+2*i for i in range(len(y)))
    _valid(A,t,y,p,q,d)
    old,_,a=wy.cut(y)
    z=wy.step(y,n)
    new=t[:-1]
    last=t[-1]
    if a>=0:
        h=_marked(old[-1][a],t,d,p)
        stride=last-t[a]
        for j in range(n):
            u=t[a]+j*stride
            A=_fire(A,u,last,h)
            h=wy.moved(h,u,stride)
            new+=tuple(i+(j+1)*stride for i in t[a:-1])
            last+=stride
    _valid(A,new,z,p,q,d)
    assert A[last][q]>=F(p,q,d)
    assert all(i<last for i in new)
    A=_fire(A,q,last,F(p,q,d))
    _valid(A,new,z,p,q,d)
    assert A[last][q]>=wy.extend(H(p,d),q,d-1)
    assert A[q+1][q]==H(p,d)
    return z


def check(d,n,rng):
    y,b=pair(d)
    assert wy.standard(y) and bt_standard(b)
    V=bt_step(inside(d),n)
    B=bt_step(b,n)
    assert B==plug(d,V)
    for _ in range(9):
        u=B
        for j in range(13):
            if not u or len(repr(u))>1300:break
            for a in _rows(u):
                x=a.x
                w=tuple(c if c else ((x,()),)for c in _copy(V,0,x+d+1))
                L=K(x,x)*d
                cap=_rel(L+w,x)
                for (p,_),g in zip(a.col,a.steps):
                    assert g<=(_rel(L+K(x,p),x),cap)
            u=bt_step(u,rng.choice((0,0,1,1,2)))
    return y,b


def test(degrees=3,samples=10,seed=329773):
    rng=Random(seed)
    done=0
    for d in range(1,degrees+1):
        for n in range(4):y,b=check(d,n,rng)
        print(y,show_bt(b),flush=True)
        for _ in range(samples):
            y=wy.step((1,d+3),rng.randint(1,3))
            for j in range(3):
                if len(y)>8 or not y:break
                if len(y)>1 and rng.random()<.6:
                    y=y[:-1]+(rng.randint(1,y[-1]),)
                y=branch(y,d,rng.randint(1,2))
                done+=1
    print("已核对",done,"次内部 Y 标签取支")


if __name__=="__main__":
    import sys
    test(*map(int,sys.argv[1:]))
