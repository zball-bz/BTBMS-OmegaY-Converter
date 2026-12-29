"""检验最高收费分裂时计数变化的位置及全部跨缝要求。"""
from __future__ import annotations
from collections import Counter
from random import Random
from .paid_four_cover import choices,raw,make,gr,w,plus
from .fan import prefix

def shift(a,r,b):
    return tuple((d,gr._move(t,lambda p:(0,p[1]+b)if p[0]==0 and p[1]>=r else p))for d,t in a)

def replay(s,T,n,st):
    r=w.bad_root(s.a[-1]);x=len(s.a)-1
    if not n or r<0:return
    T.update()
    y=T.a;v=s.v
    R=s.pos[r];D=s.pos[x]-R;d=x-r
    previous=()
    old=s.price(x,s.a[x][r])
    for j in range(1,n+1):
        k=r+j*d
        for a in range(r,x):
            b=a+j*d
            if a in s.zn:
                assert s.zn[a]==T.zn[b]
            for i,h in enumerate(s.a[a]):
                if not h:continue
                q=i+(0 if i<r else j*d)
                assert y[b][q]==w.moved(h,r,j*d)
                cost=T.price(b,y[b][q])
                was=shift(s.price(a,h),R,j*D)
                assert cost==was,('clone',a,i,b,q,cost,was)
                st['clone']+=1
            if a>r:
                for i,h in enumerate(y[b][k-d:k],k-d):
                    if not h:continue
                    u=T.price(b,h)
                    assert u<=T.price(k,y[k][i]),('link',i,k,b,u,T.price(k,y[k][i]))
                    assert u<=T.price(b,y[b][k]),('link2',i,k,b,u,T.price(b,y[b][k]))
                    st['seam']+=1
        c=max(T.price(k,h)for h in y[k][k-d:k])
        a=shift(c,R+(j-1)*D,-(j-1)*D)
        assert a<old
        if j>1:assert a==previous
        previous=a

def inputs(s,st):
    v=s.v;q=v.z
    for x,(p,g) in s.marked.items():
        assert s.a[x][p]==plus((),p,q.i)
        eta=s.invoke(v.eta,p,g,x)
        assert s.a[x][g]==eta
        Q=RAW(s,p,g)
        assert w.bad_root(s.a[x])==(p if q.phase=='+'else g)
        for i in range(p+1,g):
            assert s.a[x][i]==s.a[g][i]and s.a[x][i]<eta,('prior',i,p,g,x,s.a[x][i],s.a[g][i],eta)
            st['front']+=1
        for i in range(g+1,x):
            if s.a[x][i]>Q:
                assert v.folded and s.a[x][i]<s.invoke(v.X,p,g,x),('fold_gap',p,g,i,x,s.a[x][i],Q)
                st['over']=st['over']+1
            st['gap']+=1

        if any(s.users.get(u)==p for u in range(g+1,x)):st["cross_g"]+=1
        st['Z']+=1
        for i in range(x+1,len(s.a)):
            if v.selfpaid:
                A=s.charge_z(p,g,x)
                assert s.a[i][x]<=A
            else:assert s.a[i][x]<=s.invoke(v.mu,p,g,x)
            st['z_fee']+=1
    for g,p in s.users.items():
        for i in range(g+1,len(s.a)):
            h=s.a[i][g]
            assert h<=s.invoke(v.eta,p,g,i)
            if q.phase!='+' and h>RAW(s,p,g):
                assert s.marked.get(i)==(p,g)
            st['g_fee']+=1
    if q.t>=0 and not v.active:
        for g,p in s.users.items():
            for i in range(p+1,g):
                if s.a[g][i]>=plus(plus((),p,q.j),i,0):
                    assert s.users.get(i)==p,(p,i,g,s.a[g][i],s.users,s.marked)
                    assert s.a[g][i]<q.price(p,i)
                    st['joint']+=1
    if v.selfpaid:
        for z,(p,g)in s.marked.items():
            stem=prefix(s.charge_z(p,g,z))
            for i in range(g+1,z):
                if s.a[z][i]>=plus(stem,i,0):
                    assert s.marked.get(i)==(p,g),(i,z,s.a[z][i],stem,s.marked)
                    st['twin']+=1

def RAW(s,p,g):
    return s.invoke(s.v.threshold,p,g,g)

def run(a=4,N=1,L=30,seed=8762):
    r=Random(seed)
    st=Counter()
    for v in choices(a,N,seed):
        for n in (1,2,3):
            path=[n]
            s=make(v,n)
            s.update()
            try:
                for i in range(L):
                    inputs(s,st)
                    if not s.a:break
                    j=r.choice((0,1,1,2,3))if len(s.a)<27 and len(s.f)<100 else 0
                    path.append(j)
                    t=s.step(j,st)
                    t.update()
                    replay(s,t,j,st)
                    s=t
                    st['all']+=1
                st['branches']+=1
            except:
                print("bad",v,v.fam,v.z.spec,path,flush=True)
                raise
    print(a,st,flush=True)
if __name__=='__main__':
    import sys
    run(*map(int,sys.argv[1:]))

