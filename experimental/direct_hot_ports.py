"""一组多个直付点，取任一尚未使用的点开启下一时钟。"""
try:from .direct_hot import *
except ImportError:from direct_hot import *


def check(v,which,st):
    z=v.branch(10+v.D)
    p0=v.p-1
    # 先前缀根移动，空出纯哨。
    a=raw.cap(z,p0,v.H if not p0 else plus((),p0,v.D),1)
    p=len(z)-1
    H=plus((),p,v.D)
    q=p+1+2*v.step_width
    g=q+which
    Q=plus((),q,v.t)
    F=plus((),q,v.d)
    assert all(a[i][q]==Q for i in range(q+1,q+v.m+1))
    assert a[-1][p]==H and a[-1][q]==(H if v.k<0 else plus((),q,v.k))
    assert all(a[-1][i]==H for i in range(q+1,q+v.m+1))
    read=tuple(range(q+v.step_width,len(a)-2,v.step_width))
    fee=H
    low={}
    for i in range(v.D):
        loc=read[i]
        fee=plus(fee,loc,v.D-1-i)
        assert raw.Lookup(a).available(loc,fee)and a[-1][loc]>=fee
        low[loc]=fee
    gap=len(a)-1-g
    b=raw.cap(a,g,H,1)
    G=g+gap
    assert b[G][q]==Q and b[-1][G]
    assert all(b[G][i]==H for i in range(q+1,g))
    n=8
    d2=len(b)-1-q
    f=raw.cap(b,q,Q,n,G)
    f=f[:q+n*d2+1]
    for j in range(2):
        sh=j*d2
        u=q+sh
        assert f[-1][u]==plus((),u,v.d) and f[u+1][u]==plus((),u,v.t)
        assert f[-1][u+1]>()
        assert f[-1][p]==H
        assert all(f[-1][i+sh]==H for i in range(q+1,g))
        for i,k in low.items():
            h=w.moved(k,q,sh)
            assert f[-1][i+sh]>=h and raw.Lookup(f).available(i+sh,h)
            st['supports']+=1
        st['arms']+=1
    # 在两个实际界间再开四个首指标槽，第二界仍可以继续工作。
    root=q+d2
    user=root+1
    rgt=tuple(q+j*d2 for j in range(2,n+1))
    earlier=[]
    for _ in range(4):
        old=root
        f,rgt,fwd=raw.insert(f,rgt,root,plus((),root,v.t),user)
        root,user=fwd(root),fwd(user)
        earlier.append(old)
        assert f[-1][root]>=plus((),root,v.d)
        assert all(q<i<root and f[root][i]>=plus((),i,v.d) and f[-1][i]>=plus((),i,v.d)for i in earlier)
        st['late']+=1
    st['groups']+=1
    st['width']=max(st['width'],len(f))


def run():
    st=Counter()
    for v in allrows(3,3,True):
        for i in range(1,v.m+1):
            try:check(v,i,st)
            except:print(v,i);raise
        st['rows']+=1
    return st

if __name__=='__main__':print(run())
