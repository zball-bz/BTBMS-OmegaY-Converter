"""早指标价格的两次插入和同名链真支。见 ledge_ordinal.md, ledge_chain.md。"""
from full import weak_y as w
from full.embedding import bt_standard,LIMIT
from low.native_bt import _word,_prefix,_copy,bt_step,show_bt
from .ledge import pair
from .ridge_port import _fire,_one
from .ledge_port import H,F
from .chain_guard import _rel,_rows
from .strong_anchors import K,I
from random import Random


def price(x,p,d,n):
    return K(x,x)*d+(K(x,p)if n else ())+sum((K(x+d+j,p)for j in range(1,n)),())


def chain(d,n):
    if d<1 or n<0:raise ValueError("次数应至少为 1，链长需为非负整数")
    return ((),((0,price(1,0,d,n)),))


def bound(d):
    return ((),((0,price(1,0,d,1)+K(d+2,d+2)),))


def lift(x,p,d,n,V):
    u=x+d+n-1 if n>1 else x
    b=x+d+n
    return price(x,p,d,n-1)+tuple(c or I(u)[0]for c in _copy(V,0,b))


def _test_pair(d,k):
    g=bound(d)
    assert bt_standard(g)
    assert chain(d,k)==bt_step(g,k-1)
    assert chain(d,k-1)==bt_step(chain(d,k),0)
    for n in range(5):
        V=bt_step(chain(d,k),n)
        h=lift(1,0,d,k,V)
        assert bt_step(chain(d,k),n+1)==((),((0,h),))


def _test_branch(d,k,n,rng):
    V=bt_step(chain(d,k),n)
    g=bt_step(chain(d,k),n+1)
    slots=steps=0
    for _ in range(14):
        if not g or len(repr(g))>1800:break
        for t in _rows(g):
            for (p,h),W in zip(t.col,t.steps):
                cap=_rel(lift(t.x,p,d,k,V),t.x)
                assert W<=(cap,), (show_bt(g),d,k,n,p,t.x,h,W,cap)
                slots+=1
        g=bt_step(g,rng.choice((0,0,1,1,1,2,2,3)))
        if g and rng.random()<.3:g=_prefix(g,rng.randint(1,len(tuple(_word(g)))))
        steps+=1
    return steps,slots


def check_interval(d,m):
    # A_d[m] 中 q=5+2i；取两个早指标及 q,g,t,g_t,z,U。
    A=w._unpack(_one(pair(d)[0],10),False)[0]
    p=4
    a0,a=5,7
    q,t,z,U=9,11,13,15
    h0,h=F(p,a0,d),F(p,a,d)
    assert h0<h<F(p,q,d)
    for _ in range(m):
        T=_fire(A,t,z,h)
        width=z-t
        assert T[t+width][t]>=h0
        assert T[t+1][t]==H(p,d)
        assert T[t][q]==F(p,q,d)
        z+=width
        U+=width
        B=_fire(T,q,z,F(p,q,d))
        q0=q
        q+=z-q0
        assert B[q][q0]>=w.extend(H(p,d),q0,0)
        assert B[t+width][t]>=h0
        assert B[t+width][q0]==F(p,q0,d)
        assert B[t+1][t]==H(p,d)
        t+=width+z-q0
        U+=z-q0
        z+=z-q0
        assert B[z][t]>=h and B[U][q]>=F(p,q,d)
        A=B
    return len(A)


def test(degrees=3,kmax=6,count=10):
    rng=Random(26645)
    steps=slots=0
    for d in range(1,degrees+1):
        print("次数",d,show_bt(bound(d)),flush=True)
        for k in range(1,kmax+1):
            _test_pair(d,k)
            for _ in range(count):
                a,b=_test_branch(d,k,rng.randrange(4),rng)
                steps+=a
                slots+=b
        if d<=3:print("两次操作后总列数",check_interval(d,2),flush=True)
    print("真实下降中核查了",steps,"张表，",slots,"个槽")


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
