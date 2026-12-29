"""第四位参与收费时，恢复中间位置并实际开启较早的列。"""
from __future__ import annotations
from collections import Counter
from .paid_four_cover import choices,w,raw,plus

def restrictions(a,h):
    look=raw.Lookup(a)
    return tuple(min(look.floor(i,h,True),t)for i,t in enumerate(a[-1]))

def hold(a,pre,st,key):
    for j,h in enumerate(pre):
        if h:
            assert a[j]>=h,(key,j,h,a[j])
            st["guard"]+=1
    st[key]+=1

def check(v,m,n,st):
    w0=3-v.s
    run=raw.step(v.tab,m)
    last=3+(m-1)*w0
    u=run[:last+1]
    p=w0 if v.s==0 else 0
    g=w0+1 if v.s<=1 else 1
    z=w0+2
    H=plus((),p,v.D)
    q=v.z
    eta=u[z][g]
    A=u[z][p]
    P,T,M=(u[-1][j]for j in (p,g,z))
    assert M and A==plus((),p,q.i)and u[g][p]==H
    assert eta==w.moved(v.eta,v.s,w0)
    if v.s<=1:assert T>=min(eta,raw.Lookup(u).floor(g,M))
    assert M==w.moved(v.mu,v.s,w0)
    # 截至 Z 的首缝。实际 P 和 G 的原边一并恢复。
    first=raw.cap(u,z,M,1)
    assert first[last][:z]==u[z]
    assert first[last][p]==A and first[last][g]==eta
    ideal=restrictions(u,M)
    hold(first[last],ideal,st,"restore")
    # 从恢复的 G -> Z 取 n 份。末次正号则这一步仅供建立普通层。
    amt=min(M,eta)
    guards=restrictions(u,amt)
    F=raw.cap(first[:last+1],g,eta,n)[:g+n*(last-g)+1]
    assert F[-1][p]==H
    hold(F[-1],guards,st,"via_g")
    ordinary=raw.cap(F,p,H,2)
    hold(ordinary[len(F)-1],guards,st,"ordinary")
    assert ordinary[len(F)-1][p]==plus((),p,v.d)
    # 在新缝上真正开出 Z 的第三位，保留本次需要的肯定。
    b0=w.bad_root(first[last])
    I=raw.step(first[:last+1],n)[:b0+n*(last-b0)+1]
    assert w.bad_root(first[last])==(p if q.phase=='+'else g)
    span=last-(p if q.phase=='+'else g)
    for j in range(n):
        P0=p+(j*span if q.phase=='+'else 0)
        G0=g+j*span
        assert I[G0][P0]==plus((),P0,v.D)
        assert I[-1][G0]==q.price(P0,G0)
        if q.phase=='+':assert I[-1][P0]==plus((),P0,q.i-1)
        else:assert I[-1][P0]==H
        st[q.phase]+=1
    hold(I[-1],guards,st,"open")
    # 若最大值在 G 上，先作 G 的真移动。第一像在移动后 Z 处还有原价。
    if T>M and v.s<=1:
        b=raw.cap(u,g,T,1)
        hold(b[last],restrictions(u,T),st,"move_g")
        assert b[last][p]==H and b[last+1][last]==w.moved(eta,g,last-g)
        y=raw.cap(b[:last+1],p,H,1)
        hold(y[last],restrictions(u,T),st,"move_p")
    if not v.s and P>max(T,M):
        b=raw.cap(u,p,P,1)
        hold(b[last],restrictions(u,P),st,"move_base")
        assert b[last+1][last]==plus((),last,v.D)
    if v.folded:st['fold']+=1
    if v.active:st['active']+=1
    st['cases']+=1

def reserve(v,m,n,st):
    # 先在 p 左侧放足纯哨。固定三枚，另作一条整列以后的真启动。
    k=3
    a=raw.step(v.tab,m+2)
    end=3+(m-1)*(3-v.s)
    a=a[:end+2]
    p=k*(end+1)
    g=p+1
    z=g+1
    h=plus((),0,v.D)
    b=raw.cap(a,0,h,k+1,via=1)
    x=p+end
    u=b[:x+1]
    H=plus((),p,v.D)
    eta=u[z][g];M=u[x][z]
    assert u[g][p]==H and eta==w.moved(v.eta,0,p) and M==w.moved(v.mu,0,p)
    first=raw.cap(u,z,M,1)
    lo=first[x][z]
    assert lo>=plus((),end+1,0),(lo,end)
    assert first[x][g]==eta
    root=p if v.z.phase=='+'else g
    assert w.bad_root(first[x])==root
    q=x-root
    a=raw.step(first[:x+1],n)[:root+n*q+1]
    for j in range(n):
        P=p if root==g else p+j*q
        G=g+j*q;Z=G+1
        assert a[G][P]==plus((),P,v.D)
        assert a[Z][G]==w.moved(eta,root,j*q)
        assert a[Z][P]==plus((),P,v.z.i)
        assert a[-1][Z]>=plus((),end+1,0),(lo,a[-1][Z],v.s)
        assert a[-1][G]==v.z.price(P,G)
        for i in range(root,x):
            for o in range(root,i):
                assert a[i+j*q][o+j*q]==w.moved(u[i][o],root,j*q)
                st['copied']+=1
        for r in range(j+1,n):
            a1=g+r*q
            assert a[a1][G]==v.z.price(P,G)
            assert a[a1][Z]>=plus((),end+1,0)
            st['later']+=1
        st['awake']+=1
    if v.mu==plus((),0,0):st['minimum']+=1
    if v.active:st['active_g']+=1


def run(a=4,N=0,m=5,n=4,seed=97):
    st=Counter()
    for v in choices(a,N,seed):
        try:
            check(v,m,n,st)
            reserve(v,m,n,st)
        except:
            print("bad",v,v.fam,v.z.spec,flush=True);raise
    print(a,st)
if __name__=='__main__':
    import sys
    run(*map(int,sys.argv[1:]))

