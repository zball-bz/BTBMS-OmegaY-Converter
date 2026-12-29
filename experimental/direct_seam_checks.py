"""首用户的实位激活、旧项值的移位、价格和新最高额。"""
try:
    from .direct_seam_wide import *
    from .early_global_checks import inspect
except ImportError:
    from direct_seam_wide import *
    from early_global_checks import inspect
from low.native_bt import _prefix,_word

def sample(rng,dmax=4):
    D=rng.randint(1,dmax);t=rng.randint(1,D)
    P=tuple(sorted((rng.randint(D,D+2)for _ in range(rng.randrange(3))),reverse=True))
    j=rng.randrange(D+1)
    u=list(range(j))+([] if j==D else [None])
    return mode(D,t,rng.randrange(-1,t),rng.randint(1,4),P,j,rng.choice(u))


def physical(v,st,rng):
    for n in range(3):
        a=v.btstep(n)
        b=gr.decode(a)
        assert b==bt_step(v.bt(),n)
        x=begin(v,n) if v.h is not None else start(v,n)
        x.check(st)
        for _ in range(25):
            if b:
                inspect(gr.encode(b,check=False),v,n,st)
                st['tables']+=1
                b=bt_step(b,rng.choice((0,0,1,1,2,3)))
                z=len(tuple(_word(b)))
                if z>900:b=()
                elif z>130 or z>16 and rng.randrange(10)==0:b=_prefix(b,rng.randint(1,z-1))
            if x.a:
                m=0 if len(x.a)>30 or len(x.f)>200 else rng.choice((0,0,1,1,2))
                x=x.move(m,st)
                if x.a:x.check(st)
                st['steps']+=1


def pose(v,which,st):
    d=v.D-1;k=v.t-1
    w0=1+(v.m if v.h is None else v.count)
    z=v.branch(10+v.D)
    p=v.p-1
    a=raw.cap(z,p,plus((),p,v.D),1)
    p=len(z)-1
    H=plus((),p,v.D)
    q=p+1+2*w0
    g=q+which
    Q=plus((),q,v.t)
    qmax=a[-1][q];mu=a[-1][g]
    assert H<=qmax and H>mu>=plus(H,q,0)
    B0=raw.Lookup(a).floor(q,mu)
    assert B0<=qmax
    assert all(a[g][i]==a[-1][i]for i in range(q+1,g))
    low=tuple(range(q+w0,len(a)-2,w0))[:v.D]
    asks=[]
    J=mu
    for j in reversed(range(w.degree(mu))):
        x=low[j]
        # 让物理位置随次数下降而上升。
        x=low[w.degree(mu)-1-j]
        J=plus(J,x,j)
        assert raw.Lookup(a).available(x,J)and a[-1][x]>=J
        asks.append((x,J))
    if v.h is not None:asks.append((low[-1],B0))
    for stage in range(2):
        if stage==0:
            c=a;u=q;z0=g
        else:
            c=raw.cap(a,q,H,1)
            u=len(a)-1
            z0=u+which
            asks=[(x,plus(H,x,d))for x in low]
        gap=len(c)-1-z0
        first=raw.cap(c,z0,c[-1][z0],1)
        b=raw.cap(first,u,plus((),u,v.t),4,z0+gap)
        jump=len(first)-1-u
        e=u+4*jump
        assert b[e][p]==H
        assert all(b[e][x]>=h and raw.Lookup(b).available(x,h)for x,h in asks)
        for j in (0,1):
            x=u+j*jump
            assert b[e][x]==plus((),x,k)
            assert b[x+1][x]==plus((),x,v.t)and b[e][x+1]
            if not stage:
                for i in range(q+1,g):
                    assert b[e][i+j*jump]>=w.moved(a[-1][i],q,j*jump)
                for i,h in asks:
                    assert b[e][i+j*jump]>=w.moved(h,q,j*jump)
                st['paid']+=len(asks)+which-1
        st['prior' if stage else 'direct']+=1


def run_samples(N=200,seed=283):
    st=Counter();rng=Random(seed)
    for _ in range(N):
        v=sample(rng)
        try:
            physical(v,st,rng)
            for i in range(1,1+v.m) if v.h is None else [v.count]:pose(v,i,st)
        except:print(v,v.y(),show_bt(v.bt()));raise
        st['rows']+=1
    return st

if __name__=='__main__':print(run_samples())
