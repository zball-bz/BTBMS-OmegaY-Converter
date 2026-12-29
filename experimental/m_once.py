"""纯双列的单次试验。核验原生支、紧前级入边和一次性丢掉后段。"""
from __future__ import annotations

from collections import Counter
from full import weak_y as w
from full.normal_y import normalize
from .m_packets import A,cap,head,zero


def raw(d):
    base,v=head(d)
    u=base[-1]
    return base+(v,u-2,u-1)


def standard(d):
    y=raw(d)
    h=y[3]-y[2]
    return (1,d+3,h,h+1)+y[1:]


def C(p,d=0):
    return w.extend((),p,d)


def check(d,n,kind):
    u=raw(d)
    assert normalize(u,shortcuts=False)==standard(d)
    p,q,g,t,v=1,2,3,4,5
    a=w.encode(u,check=False)
    assert a[-2]==(zero,C(p,d),A(p,q,d,0),zero,(),())
    assert a[v]==(zero,C(p),C(p),zero,zero)
    y=w.step(u,n,check=False)
    assert y==u[:-2]+(u[-2],)*(n+1)
    rest=tuple(range(6,len(y)))
    positions=[]

    def verify():
        a=w.encode(y,check=False)
        assert a[q][p]==a[g][q]==C(p,d+1)
        assert a[t][q]==A(p,q,d,1) and a[t][g]==zero
        assert a[v][q]>=C(p) and a[v][t] and a[v][g]
        for i in rest:
            assert a[i][q]>=A(p,q,d,0) and a[i][g] and a[i][p]>=C(p,d)
            for z in positions:assert a[i][z]>=A(p,z,d,d)
        return a

    def move(c,h,via=None,*,end=None):
        nonlocal p,q,g,t,v,rest,y
        shift=len(y)-1-c
        f=lambda x:x+shift*(x>=c)
        y=cap(y,c,h,1,via)
        p,q,g,t,v=map(f,(p,q,g,t,v))
        rest=tuple(map(f,rest[:-1]))
        y=y[:(rest[-1] if end is None else f(end))+1]
        if end is None:verify()

    verify()
    move(p,C(p,d+1),q)
    move(g,zero)
    positions.append(q)
    move(q,C(p,d+1),g)
    move(g,zero)
    positions.append(q)
    move(q,C(p,d+1),g)
    move(g,zero,end=v)
    # 一对见证，切掉四点组以后的全部储备。
    S,T=v,v+v-q
    y=cap(y,q,C(p),2)[:T+1]
    a=w.encode(y,check=False)
    for i in (S,T):
        assert a[i][:q]==a[q] and a[i][t] and a[i][g]
        for z in positions:assert a[i][z]>=A(p,z,d,d)
    if kind=="cut":y=y[:S+1]
    elif kind=="last":
        y=cap(y,t,zero,1)[:S+T-t+1]
        t=T
    else:raise ValueError(kind)
    x=len(y)-1
    y=cap(y,t,zero,1)[:x+1]
    a=w.encode(y,check=False)
    assert a[x][q]>=A(p,q,d,1) and a[x][g]
    gap=x-q
    count=n+2
    end=q+count*gap
    y=cap(y,q,A(p,q,d,1),count)[:end+1]
    a=w.encode(y,check=False)
    for i in range(count):
        qi=q+i*gap
        gi=g+i*gap
        assert a[gi][qi]>=C(p,d+1)
        for j in range(i+1,count+1):
            qj=q+j*gap
            assert a[qj][p]>=C(p,d) and a[qj][qi]>=A(p,qi,d,0) and a[qj][gi]
    # 接回普通调度，恢复再加一块。
    ng=g+gap
    nxt=end-ng
    y=cap(y,ng,zero,1)[:end-gap+nxt+1]
    frozen=len(y)-1
    newend=frozen-gap+frozen-x
    y=cap(y,x,C(p,d+1),1,end)[:newend+1]
    a=w.encode(y,check=False)
    assert a[-1][q]>=A(p,q,d,0) and a[-1][g]
    assert a[-1][x]>=A(p,x,d,d) and a[-1][frozen]>=A(p,frozen,d,0)
    return len(y)


def test(D=3,N=7):
    c=Counter()
    for d in range(1,D+1):
        for kind in ("cut","last"):
            size=check(d,N,kind)
            c["max"]=max(c["max"],size)
            c["paths"]+=1
        print(d,c,flush=True)
    return c


if __name__=="__main__":
    import sys
    test(*map(int,sys.argv[1:]))
