"""直接零次。已登记的见证取整份像；新普通运算只把 H 以前搬到 q′。"""
try:from .direct_zero import *
except ImportError:from direct_zero import *

def checkcopy(z,last,x,h,a0,st):
    for j in range(x,last+1):
        assert z[j+h][:x]==a0[j][:x]
        assert z[j+h][x+h:]==tuple(w.moved(v,x,h)for v in a0[j][x:])
        st['copied']+=1

def test(v,st):
    a0=v.branch(5)
    u=len(a0)-1
    r0=v.p-1
    H=plus((),r0,v.D)
    a0=raw.cap(a0,r0,H,1,r0+1)
    p=u
    H=plus((),p,v.D)
    q=p+1
    Q=plus((),q,0)
    g=q+1
    assert a0[g][q]==Q and a0[-1][g]
    R=a0[-1][g]
    s=len(a0)-1
    # 此前一次移根把原始 p 放在非空普通前段以后。
    G=raw.cap(a0,g,R,1)
    assert G[s][q]==Q and G[-1][s]
    k=len(G)-1-q
    z=raw.cap(G,q,Q,5,s)
    for i in range(1,5):
        checkcopy(z,s-1,q,i*k,a0,st)
        assert z[q+i*k][q+(i-1)*k]==H
        assert z[q+i*k][g]>()
        assert z[q+i*k][p]==H
    st['initial']+=1
    # 一些 H 额旧门在第一整组内。把主点移到第二份，
    # 静态否定取更早主点，给普通新见证取后面的一份。
    m=q+k; user=m+1
    hstar=q+4*k
    zz=z[:hstar+1]
    assert zz[-1][m]==H and zz[-1][user]
    T=raw.cap(zz,m,H,1)
    h=hstar-m
    checkcopy(T,hstar-1,m,h,zz,st)
    assert T[hstar][q]==H and T[hstar][p]==H
    assert T[hstar+1][hstar]==plus((),hstar,0)
    L=raw.Lookup(zz)
    for i,d0 in enumerate(zz[-1]):
        assert min(d0,L.floor(i,H,True))<=T[hstar][i]
        st['lower']+=1
    t=q+3*k+h
    assert T[t][hstar+1]
    Z=raw.cap(T[:t+1],hstar,plus((),hstar,0),4,hstar+1)
    h0=t-hstar
    for i in range(1,4):
        c=hstar+i*h0
        assert Z[c][hstar]==H and Z[c][q]==H
        checkcopy(Z,q+3*k-1,m,h+i*h0,zz,st)
        for j,d0 in enumerate(zz[-1]):
            assert min(d0,L.floor(j,H,True))<=Z[c][j]
        st['new']+=1

def run(N=36,seed=319):
    st=Counter();rng=Random(seed)
    for _ in range(N):
        D=rng.choice((1,2,3,4))
        y=Entry(D,rng.randint(first(D)+2,upper(D)-1))
        v=y.issue(1)
        try:test(v,st)
        except:print(y,v.y());raise
    return st
if __name__=='__main__':print(run())
