"""带固定早号的释放。每次截在活动点的最后一枚叶，保留实号和真实祖先。"""
try:from .dormant_copy import *
except ImportError:from dormant_copy import *


def release(v,a,b,p,col,n,st):
    # 本轮的活动点是 b，真实词还带 col 枚尚未使用的叶。
    assert b+col<len(a) and col>0
    h=plus((),p,v.d+1)
    for i in range(col):assert a[b+1+i]==a[b]+(h,)+((),)*i
    z=raw.step(a[:b+col+1],n)
    q=tuple(b+i*col for i in range(n+1))
    assert len(z)==q[-1]+col
    for j,x in enumerate(q):
        assert z[x][:b]==a[b]
        for y in q[:j]:assert z[x][y]==plus(h,y,v.d)
        for u in range(col-1):assert z[x+1+u]==z[x]+(h,)+((),)*u
        st['created']+=1
    st['releases']+=1
    return z,q


def trial(v,rng,st,init=11):
    t=raw.step(v.table(),init)
    d=v.d
    p=v.p
    i=v.q+init*v.m
    H=plus((),p,d+1)
    assert t[i][p]==H
    a=raw.cap(t[:i+1],p,H,1)
    shift=i-p
    p+=shift
    b0=v.q+shift
    H=plus((),p,d+1)
    q=tuple(range(b0,b0+init*v.m,v.m))
    degree=v.m-1
    p0=tuple(range(p,p+v.r))
    for stage in range(v.m):
        assert all(a[x][j]==H for x in q for j in p0)
        assert all(a[x][y]==plus(H,y,d)for k,x in enumerate(q)for y in q[:k])
        assert all(a[x+l+1]==a[x]+(H,)+((),)*l for x in q for l in range(degree))
        # 一次使用最高额或真早额的直接访问，访问像仍附自己的叶。
        b=q[-1];y=q[-2]
        C=rng.choice(p0+q[:-3])
        cut=H if C in p0 else plus(H,C,d)
        if rng.randrange(2):cut=plus((),0,0)
        A=raw.cap(a[:b+1],C,cut,1)
        delta=b-C
        iy=lambda i:i+delta if i>=C else i
        oldh=H
        p=iy(p)
        H=plus((),p,d+1)
        for x in q[:-1]:
            assert A[iy(x)][:C]==a[x][:C]
            for t in range(degree):assert A[iy(x)+1+t]==A[iy(x)]+(H,)+((),)*t
        for x in q[:-1]:
            for v0 in (plus((),0,0),plus(oldh,x,d)):
                if v0<cut:assert bool(a[b][x]>=v0)==bool(A[b][x]>=v0)
        q=tuple(iy(t)for t in q[:-1]);p0=tuple(iy(i)for i in p0)
        st['moves']+=1
        st['width']=max(st['width'],q[-1])
        if not degree:break
        a,q=release(v,A,q[-1],p,degree,rng.randint(7,16),st)
        degree-=1
        if len(a)>500:break


def test_ports(N=260,seed=93):
    st=Counter();rng=Random(seed)
    for _ in range(N):
        d=rng.randrange(4);r=rng.randint(1,4);m=rng.randint(2,4)
        v=Leaf(tuple(sorted((rng.randint(d+1,d+2)for _ in range(rng.randrange(3))),reverse=True))+(d+1,),r,m)
        try:trial(v,rng,st)
        except:print(v,v.y());raise
        st['rows']+=1
    return st

if __name__=='__main__':print(test_ports())
