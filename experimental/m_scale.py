"""第一笔额外 Q(p) 的各支，按同一 p 的嵌套颜色逐层给出 BT 真上界。"""
from collections import Counter
from random import Random
from full import weak_y as w, grades as gr
from full.strong import standard as relative_standard
from experimental.strong_crown import crown
from low.native_bt import reachable

if __package__:
    from . import m_open as op
else:
    import m_open as op


def raw(d):
    return op.raw(d,d+4)


def standard(d):
    if type(d) is not int or d<0:raise ValueError("要求非负 d")
    h=1+(d+2)*(d+3)*(d+7)//6
    m=d+5
    n=m+h
    u=n+h-2*d
    return 1,d+3,h,h+1,2,m,n,u,u+d+4


def mark(d):
    return ((),((0,op.seal_physical(1,d+1)),))


def branch(d,n):
    if type(n)!=int or n<0:raise ValueError("份数应为自然数")
    M=2*n+4
    def fee(g,k):
        a=2*k+2;t=g+1
        part=(((g,op.bare),(1,op.seal(t,1,d,a))),)
        if k:
            q=t+1;b=q+1
            part+=(((t,op.seal(q,1,d,a)),)*2,
                   ((q,op.seal(b,1,d,a)),(q,(d,fee(b,k-1)))))
        return part
    return ((),((0,op.seal(1,0,d,M)),),((1,op.seal(2,1,d,M)),),
            ((2,op.seal(3,1,d,M)),(2,(d,fee(3,n)))))


def cover(d,n,cert=False):
    y=w.step(raw(d),n,check=False)
    levels=(0,0)+tuple(i for i in reversed(range(n+1))for j in range(3))
    return op.Cover(y,d,branch(d,n),tuple(range(len(y))),levels).check(cert)


def points(D=4,N=4):
    ans=[]
    for d in range(D+1):
        a=raw(d);h=a[3]-a[2]
        assert relative_standard(a) and crown(a)==(1,d+3,h,h+1)+a[1:]==standard(d) and w.standard(standard(d))
        assert w.cut(a,check=False)[2]==2
        for n in range(N+1):
            t=cover(d,n,True)
            assert reachable(mark(d),gr.decode(t.B))
            ans.append(len(op.disp(t.B)))
    return len(ans),max(ans)


def sample(d,N=40,nmax=3,seed=724):
    rng=Random(seed+d)
    stats=Counter()
    for rep in range(N):
        m=rng.randint(1,nmax)
        c=cover(d,m)
        hist=[]
        for i in range(35):
            if not c.y:break
            n=rng.choice((0,0,0,0,1,1,2))
            if c.y[-1]>2**21 or len(c.y)>22:n=0
            if len(c.y)>50:break
            hist.append(n)
            try:c,typ=c.move(n,check=rep%13==0)
            except Exception:
                print("fail",d,m,hist,c.y,c.f,c.levels,op.disp(c.B)[:500],flush=True);raise
            stats[typ]+=1
            stats["depth"]=max(stats["depth"],max(map(len,c.S.path),default=0))
    return stats


def force(d=1,n=1,repeats=2,openn=2):
    c=cover(d,n)
    t=len(c.y)-4
    stats=Counter()
    def take(i,cert=False):
        nonlocal c
        c,kind=c.move(i,check=cert)
        stats[kind]+=1
    take(0)
    while c.y[-1]>c.y[t]+1:
        size=len(c.y)
        take(1)
        while len(c.y)>size:take(0)
    assert w.bad_root(c.S.a[-1])==t
    take(repeats,True)
    take(0)
    assert len(c.S.groups[t-1])==repeats+1
    take(openn,True)
    while len(c.y)>t+2*repeats+1:take(0)
    take(1,True)
    assert stats['payJ']+stats['crossJ']
    return stats

if __name__=="__main__":
    import sys
    print(globals()[sys.argv[1]](*map(int,sys.argv[2:])))
