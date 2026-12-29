"""第四位出价，检查转交中间支撑、整额控制、首块的插入和已选前段的完整副本。"""
from __future__ import annotations
from collections import Counter
from experimental.paid_four_cover import choices
from experimental.fan import plus
from full import weak_y as w,raw_steps as raw

def prior(t,h):
    L=raw.Lookup(t)
    return tuple(min(z,L.floor(i,h,True))for i,z in enumerate(t[-1]))

def seed(v,N=7):
    length=3+(N-1)*(3-v.s)
    z=raw.step(v.tab,N+1)[:length+2]
    new=raw.cap(z,0,plus((),0,v.D),2,1)
    p=length+1
    return new[:p+length+1],p

def wake(u,v,p,g,z,n=4):
    b=len(u)-1
    mu=u[-1][z]
    a=raw.cap(u,z,mu,1)
    root=p if v.z.phase=='+' else g
    assert w.bad_root(a[b])==root
    out=raw.step(a[:b+1],n)[:root+n*(b-root)+1]
    return out,root,b-root

def receipt(u,v,p,g,z,terms,st,n=4):
    out,root,step=wake(u,v,p,g,z,n)
    for t,h in terms:
        assert u[-1][t]>=h and raw.Lookup(u).available(t,h)
        if t<root:assert out[-1][t]>=h
        for i in range(n):
            x=t+step*i if t>=root else t
            assert out[-1][x]>=w.moved(h,root,step*i)
            st['paid']+=1

def coupons(v,st):
    u,p=seed(v)
    g=p+1;z=p+2
    if v.s==2 and not v.selfpaid:
        assert u[z+3][z+1]==u[-1][z]
        receipt(u,v,p,g,z+3,[(z+1,u[-1][z])],st)
        st['same-z']+=1
    if v.s==1:
        a=u[-1][g];b=u[-1][z];m=max(a,b)
        m1=max(u[-1][g+2],u[-1][z+2])
        m2=max(u[-1][g+4],u[-1][z+4])
        W=max(v.price(v.seam[1]),v.price(v.mu))
        varies=any(i==1 for d,i in W)
        assert m<=m1<=m2 and varies==(m<m1)
        for idx in (g,z):
            assert u[g+2][idx]>=u[-1][idx] and u[z+2][idx]>=u[-1][idx]
        carrier=next(i for i in(g+2,z+2)if u[-1][i]>=m and raw.Lookup(u).available(i,m))
        keep=[(g,a),(z,b),(carrier,m)]
        if varies:
            high=next(i for i in(g+4,z+4)if u[-1][i]>=m2)
            assert m2>m
            keep.append((high,m2))
        gnew=g+6;znew=z+6
        eta=u[znew][gnew]
        top=eta if v.z.phase=='+'else raw.Lookup(u).floor(gnew,eta,True)
        assert top>=m and (not varies or top>m)
        receipt(u,v,p,gnew,znew,keep,st)
        st['change' if varies else 'fixed']+=1
    h=u[-1][p]
    if v.s<=1 and u[-1][g]>u[-1][z]:
        a0=u[-1][g]
        lower=prior(u,a0)
        b0=len(u)-1
        f=raw.cap(u,g,a0,1)
        w0=f[:2*b0-(3-v.s)-g+1]
        w1,r,step=wake(w0,v,p,b0,b0+1)
        assert all(k<=j for k,j in zip(lower,w1[-1]))
        st['shift-g']+=1
    if not v.s and h>max(u[-1][g],u[-1][z]):
        lower=prior(u,h)
        b0=len(u)-1
        f=raw.cap(u,p,h,1)
        w0=f[:2*b0-3-p+1]
        w1,r,step=wake(w0,v,b0,b0+1,b0+2)
        assert all(k<=j for k,j in zip(lower,w1[-1]))
        st['shift-p']+=1

def gate(v,st):
    if v.z.phase=='+':return
    u,p=seed(v,5)
    g=p+1;z=p+2
    seal=len(u)-2
    t,r,d=wake(u,v,p,g,z,6)
    assert r==g
    Q=t[g+d][g]
    assert Q==raw.Lookup(t).floor(g,u[z][g],True)
    H=plus((),p,v.D);gatefee=plus(plus((),p,v.z.j),g,0)if v.z.k else Q
    for j in range(1,6):
        for i in range(g,seal+1):
            assert t[i+j*d][:g]==u[i][:g]
            assert t[i+j*d][g+j*d:]==tuple(w.moved(h0,g,j*d)for h0 in u[i][g:])
        assert t[g+j*d][g]>=gatefee
        assert t[g+j*d][p]==H and t[g+j*d][z]
        st['old-copy']+=1
    i,j,k=g+3*d,g+4*d,g+5*d
    assert t[j][i]==t[k][i]==w.moved(Q,g,3*d)
    assert t[j][i]>=Q and raw.Lookup(t).available(i,Q)
    assert (t[j][i]>Q)==bool(v.z.k)
    # 补一个实际首块时，先移动 G，再用像中的 Z 取回整 η。
    b=len(t)-1
    f=raw.cap(t,g,Q,1)
    req=prior(t,Q)
    assert all(x<=y for x,y in zip(req,f[b]))
    assert f[b+1][b]==w.moved(u[z][g],g,b-g)
    f=f[:k+b-g+1]
    assert f[-1][b+1]
    a,root,width=wake(f,v,p,b,b+1,5)
    for j in range(1,5):
        x=b+j*width
        assert a[x][p]==H and a[x][b]>=w.moved(gatefee,g,b-g)
        assert all(Y<=Z for Y,Z in zip(req,a[x]))
        st['new-copy']+=1
    st['neg' if v.z.k else 'equal']+=1

def run(a=4,samples=0,both=1):
    st=Counter()
    for v in choices(a,samples,319):
        try:
            coupons(v,st)
            if both:gate(v,st)
            st['terms']+=1
        except:print(v,v.y(),v.fam);raise
    return st
if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
