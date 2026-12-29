"""有限多张指定表的高根准备。见 experimental/copies.md。"""
from __future__ import annotations
from full import weak_y as wy
from experimental.copies import pair
from experimental.ridge_port import _match,_lower,_one,_shift,_fire


def audit(v,r,m=6):
    k=len(v)-1
    H=wy.extend((),k,v[-1])
    low=wy.extend(wy.extend((),0,v[0]),k,0) if k else wy.extend(H,1,v[-1]-1)
    y0,_=pair(v,r)
    es=wy.encode(wy.step(y0,m))
    y=wy.step(y0,2*m+2)
    t=k+r-1
    f=tuple(range(t))+tuple(t+2*i for i in range(m+2))
    y=y[:-1]+(y[-2]+2,)
    marker=t+m
    _match(es,y,f)
    x=len(y)-1
    width=x-wy.cut(y)[-1]
    n=r+1
    y=_one(y,n+1)[:x+n*width+1]
    rail=[x+i*width for i in range(n+1)]
    for a in range(k+1,k+r):
        x=rail[-1]
        z=_lower(y,f[a],f[t+2],_shift(H,f))
        w=x-f[a]
        f=f[:a]+tuple(i+w for i in f[a:])
        rail=[i+w for i in rail[:-1]]
        y=_one(z)[:rail[-1]+1]
        _match(es,y,f)
    assert all(i+1<j for i,j in zip(f[k:],f[k+1:]))
    assert all(wy.encode(y)[i+1][i]>=_shift(low,f) for i in f[k:-1])
    u=t+m-2
    for a,b,h in [(k,u,H),(u+r,u+r+1,wy.extend(wy.extend((),u,v[-1]),u+r,v[-1]-1))]:
        x=rail[-1]
        z=_lower(y,f[a],f[b],_shift(h,f))
        w=x-f[a]
        es=_fire(es,a,b,h)
        f=f[:b]+tuple(i+w for i in f[a:])
        marker+=b-a
        rail=[i+w for i in rail[:-1]]
        y=_one(z)[:rail[-1]+1]
        _match(es,y,f)
        H2=wy.extend((),u,v[-1])
        assert all(es[j][i]>=H2 for i in range(u,u+r)for j in range(i+1,len(es)))
        a=wy.encode(y)
        assert all(a[i+1][i]>=_shift(low,f) and a[-1][i+1] for i in f[k:-1])
    n=len(es)-1
    x=len(y)-1
    z=_lower(y,f[marker],f[n],_shift(low,f))
    es=_fire(es,marker,n,low)[:n+1]
    f=f[:n]+(x,)
    y=_one(z)[:x+2]
    assert y[-1]>=y[-2]+2
    y=y[:-1]+(y[-2]+2,)
    _match(es,y,f)
    assert y<y0
    return len(y)


if __name__=="__main__":
    for r in range(1,5):
        for v in ((1,),(1,1),(2,),(2,1)):
            if r>=4 and v[0]>1:continue
            print(v,r,audit(v,r),flush=True)

