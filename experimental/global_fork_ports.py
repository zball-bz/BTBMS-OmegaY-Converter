"""在已复制层上核查低控制付费、静态价和两份移动。"""
from collections import Counter
from random import Random
from experimental.fan_checks import schedule
try:from .global_fork import *
except ImportError:from global_fork import *


def regular(obj,out):
    t=obj.local;v=t.v
    if t.case!='plus'or v.top and v.m==1:return
    phases=schedule(v)
    W=v.width+1
    n=8+v.d
    a=raw.step(obj.table(),n)
    q=obj.q+W
    R=tuple(q+i*W for i in range(1,n))
    a=a[:R[-1]+1]
    E=plus(obj.H,q,v.d)
    source=plus(obj.H,q,t.i-1)
    assert a[-1][q]==source
    for s,report in enumerate(phases,1):
        x=q+v.ends[s]
        cap=a[-1][x]
        assert cap==obj.branch_fee(v.data[2][v.ends[s]-1],q)
        for ph in report:
            if not ph.owner:continue
            J=obj.branch_fee(ph.price,q)
            direct=[]
            for i in range(w.degree(J)):
                address=plus(direct[-1][1]if direct else J,R[i],w.degree(J)-i-1)
                assert raw.Lookup(a).available(R[i],address)
                direct.append((R[i],address))
            if ph.initial:direct.append((R[0],obj.branch_fee(ph.initial,q)))
            if ph.owner>0:
                owner=q+v.ends[ph.owner]
                b,R1,f=raw.insert(a,R,owner,a[-1][owner])
                tip=f(x)
                assert all(b[f(owner)][i]>=h and b[tip][i]>=h for i,h in direct)
                out['field']+=1
            else:
                assert all(h<cap and a[-1][i]>=h for i,h in direct)
                b,R1,tip=a,R,x
                if s==1 and v.top and v.m>1:
                    b,R1,f=raw.insert(a,R,x,cap)
                    tip=f(x+1)
                    assert b[tip][f(x)]>cap,(b[tip][f(x)],cap,f(x),tip)
                    assert all(b[tip][i]>=h for i,h in direct)
                    out['bridge']+=1
            c,R2,h=raw.insert(b,R1,tip,b[-1][tip])
            y,R3,z=raw.insert(c,R2,q,obj.H,h(tip))
            for target in (z(q),)+R3:
                assert y[target][q]>=E
                assert all(y[target][i]>=obj.H for i in range(obj.p,obj.q))
                assert all(y[target][i]>=h0 for i,h0 in direct)
                assert all(y[target][i]>=b[tip][i]for i in range(q+1,tip)if b[tip][i]<obj.H)
                out['low']+=len(direct)
            out['size']=max(len(y),out['size'])
            out['outer']+=1


def body(obj,out):
    t=obj.local;v=t.v
    if t.case!='body':return
    n=8+v.d
    q=obj.q
    W=v.width-t.yroot+1
    # 先写较多低轮，再多取一层主点；各组内的控制号和低额原样保留。
    base=raw.step(obj.table(),n+1)
    M=len(base)-q-1
    first=raw.step(base,2)
    assert first[q+M][q]==plus(obj.H,q,v.d)
    assert all(first[q+M][i]==base[-1][i] for i in range(q+1,q+M))
    R=tuple(q+t.yroot+j*W for j in range(2,n+1))
    a=base[:R[-1]+1]
    x=q+t.yroot+W
    mu=a[x+1][x];theta=a[-1][x]
    assert mu>theta==raw.Lookup(a).floor(x,mu,True)>()
    if t.k:
        first=[]
        for i in range(t.k-1):
            h=plus(first[-1][1] if first else theta,R[i],t.k-2-i)
            assert a[-1][R[i]]>=h and raw.Lookup(a).available(R[i],h)
            first.append((R[i],h))
        b,R1,f=raw.insert(a,R,x,theta)
        assert all(b[f(x)][i]>=p for i,p in first)
        out['dynamic']+=1
    else:
        assert theta==a[-1][q+t.yroot]
        out['static']+=1
    for s in range(t.c+1,v.m+1):
        tip=x+v.ends[s]-t.yroot
        cost=a[-1][tip]
        assert cost and cost<mu and a[tip][x]==mu
        b,R1,f=raw.insert(a,R,tip,cost)
        c,R2,z=raw.insert(b,R1,q,obj.H,f(tip))
        assert c[-1][x]==mu and c[-1][q]==plus(obj.H,q,v.d)
        assert all(c[-1][i]>=a[tip][i]for i in range(q+1,tip))
        assert all(c[-1][i]>=obj.H for i in range(obj.p,obj.q))
        out['restore']+=1
        out['size']=max(out['size'],len(c))


def test(D=2,L=2,M=3,N=300,seed=815):
    out=Counter();rng=Random(seed)
    source=list(entries(D,L,M))
    rng.shuffle(source)
    for obj in source[:N]:
        try:
            regular(obj,out)
            body(obj,out)
        except:print(obj.local.label(),obj);raise
    return out


if __name__=='__main__':print(test())
