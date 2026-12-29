"""不把 V_d 预先标准化，核验一对受保护位置跨越任意长的活跃串。"""
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import bt_step,_copy
from .ledge_alias import raw,test as alias_test
from .chain_fair import _all_profiles,_available,_shift
from .ridge_port import _fire,_clip
from .strong_anchors import K,I


def _run(y,n):
    t,p=w._unpack(y,False)
    seam,a=w._seam(t,p)
    start=len(y)-1
    width=start-a
    assert a>=0 and n>=1
    end=start+n*width
    out=list(t[:-1])
    vals=list(y[:-1])
    for x in range(start,end):
        k=a+1+(x-a-1)%width
        c=seam if x==start else w._copy(p,out,out[k],a,x-k)
        v=w._save(p,c)
        out.append(c)
        vals.append(v)
        if x+1<end:p.append(w._profile(p,c,v))
    return tuple(vals)


def _lower(t,c,u,h):
    tab,p=w._unpack(t,False)
    new=_clip(tab,p,c,u,h,len(tab)-1)
    v=w._save(p,new,check=True)
    assert v<=t[-1]
    y=t[:-1]+(v,)
    assert w._seam(*w._unpack(y,False))[1]==c
    return y


def _match(e,y,f):
    t,p=w._unpack(y,False)
    _,q=_all_profiles(e)
    assert len(e)==len(f) and f[-1]<len(y)-1
    for j,r in enumerate(f):
        for h in q[j].available:
            assert _available(p[r],_shift(h,f))
        for i in range(j+1,len(f)):
            s=t[f[i]][r]
            h=e[i][j]
            assert (not s)==(not h)
            if not h:continue
            assert _shift(h,f)<=s
            if w.root(h)==j and len(h)==2:
                a=w.extend((),j,w.degree(h)+1)
            else:
                a=next((a for a in q[j].available if a>h),w.extend((),j,0))
            assert _shift(a,f)>s


def port(d,r):
    y=_run(raw(d),6)
    E=w._unpack(y[:-1],False)[0]
    f=tuple(range(len(E)))
    y=y[:-1]+(y[-2]+2,)
    marker=len(E)-3
    x=len(y)-1
    width=x-w._seam(*w._unpack(y,False))[1]
    y=_run(y,r+1)[:x+r*width+1]
    rail=[x+j*width for j in range(r+1)]
    main=tuple(range(3,len(E)-1,2))
    for j in range(r):
        c,u=5+j,6+j
        h=w.extend((),c,d+1)
        _match(E,y,f)
        y0=_lower(y,f[c],f[u],_shift(h,f))
        size=rail[-1]-f[c]
        E=_fire(E,c,u,h)
        f=f[:u]+tuple(i+size for i in f[c:])
        main=tuple(i for i in main if i<u)+tuple(i+u-c for i in main if i>=c)
        marker+=1
        rail=[i+size for i in rail[:-1]]
        y=_run(y0,1)[:rail[-1]+1]
    _match(E,y,f)
    n=len(E)-1
    for i in range(5,5+r):
        assert E[n][i]>=w.extend((),i,d)
    H=w.extend((),1,0)
    y0=_lower(y,f[marker],f[n],H)
    E=_fire(E,marker,n,H)[:n+1]
    f=f[:n]+(len(y)-1,)
    y=_run(y0,1)[:len(y)+2]
    assert y[-1]>=y[-2]+2
    y=y[:-1]+(y[-2]+2,)
    _match(E,y,f)
    T=w._unpack(y,False)[0]
    assert all(T[-1][f[i]]for i in range(n+1))
    assert all(T[f[i]+1][f[i]]>=_shift(H,f)for i in main)
    return len(y)


def R(d):
    return ((),((0,K(1,1)*d+K(1,0)),))


def D(d,b):
    weak=tuple(c or ((1,()),)for c in _copy(b,0,d+2))
    return ((),((0,K(1,1)*d+weak),))


def test(depth=3,n=3,reps=8):
    for d in range(depth):
        assert bt_standard(R(d))
        for i in range(7):
            assert bt_step(R(d),i+1)==D(d,bt_step(R(d),i))
        assert bt_standard(((),((0,K(1,1)*d+I(1)*2),)))
        print("次数",d,"端口长度",[port(d,r)for r in range(1,n+1)],flush=True)
    alias_test(min(2,depth),reps,inside_v=True)


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
