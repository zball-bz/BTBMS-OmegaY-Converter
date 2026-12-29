"""整组选位的原位和拷贝。m 个角色内逐个转到实际末价，并检查旧支撑。"""
from collections import Counter
from random import Random
try:from .cooled_checks import *
except ImportError:from cooled_checks import *


def prep(v,n=11):
    t=raw.step(v.table(),n)
    off=0
    if v.stop:
        off=len(t)-1-v.p
        t=raw.cap(t,v.p,v.H,1)
    q=v.q+off+3*v.step_width
    p=v.p+off+(3*v.step_width if not v.stop else 0)
    return t,p,q


def test(v,st,blocks=True):
    d=v.d;u=v.step_width;s=v.stop
    t,p,q=prep(v,10)
    g=q+1;root=g+1-u
    h=plus((),p,d+1)
    rate=t[-1][root:g+1]
    assert h==t[g][q]
    a=tuple(w.moved(w.moved(x,0,p),p+s,0 if not s else 3*u)for x in v.east())
    assert rate==a
    high=max(rate)
    used=rate.index(high)+root
    assert all(t[i][j]==h for i in range(root+1,g+1)for j in range(root,i))
    assert all(t[y][root+i]==fee for y in range(g+1,len(t))for i,fee in enumerate(rate))
    assert all(t[y][i]==h for y in range(root,len(t))for i in range(p,p+s))
    assert min(rate)>plus((),0,0)
    earlier=used-u
    v0=t[-1][earlier]
    assert all(t[y][earlier]==v0 for y in range(root,len(t)))
    assert t[-1][used+u]>=high and raw.Lookup(t).available(used+u,high)
    fixed=(w.root(v0)<root-u)
    assert (v0==high)==fixed
    st['variable'if not fixed else 'constant']+=1
    look=raw.Lookup(t)
    arms={g}
    for start in range(root,q+1):
        fee=max(t[-1][start:g+1])
        j=max(t0 for t0 in range(start,g+1)if t[-1][t0]==fee)
        assert fee>=t[-1][g]
        arms.add(j)
    # G 的先前资格在包之前，旧 T 的成功值可用在移走的号之前。
    for j in sorted(arms):
        fee=t[-1][j]
        old={(i,min(t[-1][i],look.floor(i,fee,True)))for i in range(len(t)-1)}
        if j==g:
            z=t;x=q;H=h;step1=0
        else:
            z=raw.cap(t,j,fee,1)
            step1=len(t)-1-j
            x=q+step1
            H=w.moved(h,j,step1)
            assert z[x+1][x]==H and z[-1][x+1]==w.moved(rate[-1],j,step1)
            assert all(z[i+step1][:j]==t[i][:j]for i in range(j,len(t)-1))
            assert all(z[j+step1][i]>=k for i,k in old)
            st['first']+=1
        X=x+1
        z0=raw.cap(z,X,z[-1][X],1)
        mark=len(z)-1
        assert z0[mark][x]==H and z0[-1][mark]
        n=4
        B=raw.cap(z0,x,H,n,mark)
        step2=len(z0)-1-x
        A=B[:x+n*step2+1]
        for i,k in old:
            assert A[-1][i]>=k,(v,x,i,k,A[-1][i])
            st['bits']+=1
        assert A[-1][earlier]>=v0
        y=x+step2
        for k in range(n):
            a=x+k*step2
            assert A[a+1][a]==H and A[-1][a+1]
            assert A[-1][a]==plus(H,a,d)
            assert all(A[a][i]==H and A[-1][i]==H for i in tuple(range(p,p+s))+tuple(k if k<j else k+step1 for k in range(root,q)))
        # 整套纯名可在实际响应号的第一移位重算。
        for i in range(len(t)-2):
            k=i+(step1 if i>=j else 0)
            assert A[-1][k]>=plus((),0,0),(i,k,j,p,x,g,step1,step2,t[-1][i],z[-1][k],z0[mark][k])
            st['names']+=1
        st['releases']+=1
        st['peak']=max(st['peak'],len(A))
    if not blocks:return
    # q 前任一被收费的地址可在该地址的末号上注册。
    for index,early in enumerate(rate,root):
        for slot,(_,i,j)in enumerate(early[:-1]):
            if i==g:continue
            target=early[:slot]+((0,i,0),w.END)
            assert look.available(i,target) and t[-1][i]>=target
            assert t[g][i]==h
            assert t[-1][g]>plus((),0,0)
            st['anchors']+=1
    # 真实的最高边可供 T_q 拒绝后的可见支撑回到内点。
    z=t;right=tuple(range(g+1,len(t),u))
    z=z[:right[-1]+1]
    for _ in range(2):
        oldq=q
        z,right,f=raw.insert(z,right,q,h,g)
        q=f(q);g=f(g)
        assert z[q][oldq]==plus(h,oldq,d) and z[g][oldq]>=plus(h,oldq,d)
        st['pins']+=1


def exercise(N=400,seed=320):
    st=Counter();rng=Random(seed)
    for _ in range(N):
        v=sample(rng,4,4)
        try:test(v,st)
        except:print(v,v.y(),show_bt(v.bt()));raise
        st['rows']+=1
    return st


if __name__=='__main__':print(exercise())
