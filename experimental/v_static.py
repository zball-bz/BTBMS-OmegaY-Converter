"""双裸 K_d 后接一笔单裸宿主。"""
from __future__ import annotations
from collections import Counter
from random import Random

from experimental import dormant as dm, ledge_ceiling as lc, cnf_upper as cn
from experimental.strong_anchors import K,I
from experimental.ledge_v_port import _run,_lower,_fire,_shift,_match
from low.native_bt import bt_step,_word,_prefix
from full import weak_y as w
from full.normal_y import normalize
from full.embedding import bt_standard


def raw(d):
    if type(d) is not int or d<1:raise ValueError("应取正次数")
    return (1,2,d+5,d+8,d+16)


def point(d):return (1,d+3,d+4)+raw(d)[1:]


def cost(x,p,d):return K(x,x)*d+K(x,p)


def bound(d):
    raw(d)
    return ((),((0,cost(1,0,d)),(0,I(1))))


def translate(bt,x):
    if bt:
        if len(x)!=2 or len(x[1])!=2:raise ValueError("需要单列两笔")
        d=len(x[1][0][1])-1
    else:
        if len(x)!=7:raise ValueError("需要七位")
        d=x[1]-3
    if (bound if bt else point)(d)!=tuple(x):raise ValueError("不在该族")
    return (point if bt else bound)(d)


def P(q):return w.extend((),q,1)
def T(q,i):return w.extend(P(q),i,0)


class Chart(lc.Chart):
    @classmethod
    def make(cls,y,d,N):
        c=super().read(y,d)
        c.y=y;c.N=N;c.users={};c.rank={}
        for j,row in enumerate(c.a):
            for p,h in enumerate(row):
                if not h:continue
                if p in c.users:assert h<=T(c.users[p],p)
                if h[0][1]!=p:continue
                if c.slots[j][p][0]==p and c.high.get(j)!=p:
                    assert h<=P(p)
                    if h==P(p):
                        c.users[j]=p
                        c.rank[j]=sum(1 for i in range(p+1,j)
                                      if c.users.get(i)==p and row[i]==T(p,i))
                        assert c.rank[j]<N
        return c

    def price(self,x,h):
        if not h:return ()
        p,r=h[0][1:];b,t=self.slots[x][p];d=self.d
        top=() if b<0 else ((2*d+1,b),)
        if r>d:
            assert r==d+1 and self.high[x]==p
            return ((2*d+1,p),)
        if b==p:
            if not r:n=1
            elif len(h)>2:
                assert r==1 and len(h)==3
                n=2+self.rank[h[1][1]]
            else:
                assert h==P(p);n=self.N+2
            return top+((0,0),)*n
        return top+((2*d,0),)*t+cn.price(h,((),)*(p+1),(d,))


def initial(d,m):
    y=w.step(raw(d),m,check=False)
    N=m+1
    t=bt_step(bound(d),N+3)
    b=bt_step(t,len(y)-1)
    assert bt_standard(b)
    c=Chart.make(y,d,N)
    assert c.covers(b)
    return c,b


def descend(c,b,n,*,check=True):
    y,d,N=c.y,c.d,c.N
    x=len(y)-1
    z=w.step(y,n,check=False)
    new=Chart.make(z,d,N)
    if y[-1]==1 or not n:t=b[:-1]
    else:
        a=w.bad_root(c.a[x])
        cost=max(new.price(x,h)for h in new.a[x][a:])
        if x in c.high:cost+=((2*d,0),)*(n-1)
        assert cost<c.price(x,c.a[x][a]),(c.y,cost,c.price(x,c.a[x][a]))
        v=dm._ordinary(b,a,cost,d,check)
        t=bt_step(v,n)
    assert t<b and new.covers(t)
    if check:assert bt_standard(t)
    return new,t


def sample(d,loops=160):
    rng=Random(6673+d);out=Counter()
    assert normalize(raw(d))==point(d) and w.standard(point(d))
    assert translate(False,point(d))==bound(d) and translate(True,bound(d))==point(d)
    for _ in range(loops):
        y0=w.step(raw(d),rng.randrange(1,6),check=False)
        c,b=initial(d,len(y0)-4)
        trace=[]
        for j in range(15):
            if len(c.y)<2 or len(c.y)>22 or c.y[-1]>10**7:break
            if rng.random()<.34:
                t=rng.randrange(2,len(c.y)+1)
                c=Chart.make(c.y[:t],d,c.N);b=b[:t]
            if rng.random()<.60:
                for _ in range(min(c.y[-1]-1,rng.randrange(1,6))):
                    q,v=descend(c,b,1,check=False)
                    c=Chart.make(q.y[:len(c.y)],d,c.N);b=v[:len(b)]
                    out["low"]+=1
            n=rng.randrange(4)
            trace.append((c.y,n))
            try:c,b=descend(c,b,n)
            except Exception:
                print("FAIL",d,trace,flush=True)
                raise
            out["steps"]+=1
    return out


def transfer(d,n=3,push=2):
    y=_run(raw(d),n+4)
    a=w.encode(y[:-1],check=False)
    y=y[:-1]+(y[-2]+2,)
    # The penultimate point is the right sentinel, not an ordinary mode block.
    f=tuple(range(len(a)))
    x=len(y)-1
    width=x-w.cut(y,check=False)[2]
    count=push+3
    rail=[x+i*width for i in range(count+1)]
    y=_run(y,count+1)[:rail[-1]+1]
    def prepare(c,u,h):
        nonlocal y,f,a,rail
        _match(a,y,f)
        z=_lower(y,f[c],f[u],_shift(h,f))
        gap=rail[-1]-f[c]
        a=_fire(a,c,u,h)
        f=f[:u]+tuple(i+gap for i in f[c:])
        rail=[i+gap for i in rail[:-1]]
        y=_run(z,1)[:rail[-1]+1]
        _match(a,y,f)
    prepare(1,2,w.extend((),1,d+1))
    q=2;u=q+2
    last=len(a)-1
    assert all(a[last][i]==T(q,i)for i in range(u,last))
    # Use a later source slot from this same q as a spare or a clipping point.
    prepare(u+n,last-1,T(q,u+n))
    last=len(a)-1
    assert a[last][q]==P(q) and a[last-1][q]==P(q)
    assert all(a[last-1][i]>=T(q,i)for i in range(u,u+n))
    anchor=last-1
    prepare(q,anchor,P(q))
    assert a[anchor][q]==w.extend((),q,0)
    for i in range(push):
        r=anchor+i
        prepare(r,r+1,w.extend((),r,d+1))
    old=anchor+push
    assert a[old][q]==w.extend((),q,0)
    assert a[-1][old]==P(old)
    for i in range(u,u+n):
        assert a[old][i]>=T(q,i) and a[-1][i]>=T(q,i)
    for i in range(anchor,old):
        assert a[old][i]==w.extend((),i,d) and a[-1][i]==w.extend((),i,d)
    return len(y)


def physical(maxd=4,N=100):
    rng=Random(88107);out=Counter()
    def rec(f,start,d,n):
        for i,c in enumerate(f):
            x=start+i
            grades=[]
            for p,h in c:
                while grades and grades[-1]<h:grades.pop()
                grades.append(h)
                assert tuple(grades)<=(cost(x,p,d),)+((),)*n
                out["slots"]+=1
                if tuple(grades)==(cost(x,p,d),)+((),)*n:out["full"]+=1
                if h:rec(h,x+1,d,n)
    for d in range(1,maxd+1):
        b0=bound(d)
        assert bt_standard(b0)
        for _ in range(N):
            n=rng.randrange(10)
            b=bt_step(b0,n)
            for _ in range(45):
                if not b:break
                rec(b,0,d,n);out["tables"]+=1
                b=bt_step(b,rng.choice([0,0,0,1,1,1,2,3,4]))
                size=len(tuple(_word(b)))
                if size>1300:break
                if size>180 or size>5 and rng.random()<.2:
                    b=_prefix(b,rng.randrange(max(2,size//5),size))
    return out


if __name__=='__main__':
    import sys
    print(globals()[sys.argv[1]](*map(int,sys.argv[2:])))
