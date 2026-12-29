"""把一个高孩子和紧接的一枚有保护的普通点对齐到同一个 BT 位置。"""
from __future__ import annotations
from collections import Counter
from random import Random
from low.native_bt import bt_step,reachable,show_bt
from full import weak_y as w
from full.embedding import bt_standard
from experimental import dormant as dm,cnf_upper as cn,ledge_ceiling as lc
if __package__:
    from .v_pair import raw
    from .v_pair_branches import mark
else:
    from v_pair import raw
    from v_pair_branches import mark


I=(1,-1)


def visible(y,f):
    return max((q for i,q in enumerate(f)if y[i]>1),default=-1)+1


class Chart(lc.Chart):
    @classmethod
    def make(cls,y,d,k,f):
        self=super().read(y,d)
        self.y,self.k,self.f=y,k,tuple(f)
        r=0
        roots=[]
        assert len(f)==len(y)
        for x,t in enumerate(y):
            if t==1:r=x
            roots.append(r)
            if x==r:continue
            if x==r+1:
                assert f[r]==f[x]
                continue
            assert f[x]>=f[x-1]
            if f[x]==f[x-1]:
                g=x-1
                p=self.high[g]
                a=self.a[x]
                assert a[g]==w.extend((),r,0) and a[p][0][1]==p and a[p][0][2]<=k
                assert not any(a[p+1:g])
        self.root=roots
        return self

    def mark(self,p):return (2*self.d+1,self.f[p])

    def price(self,x,i,h):
        if not h:return ()
        p,l=h[0][1:]
        if p==self.root[x]:return (I,)*(1 if i==p or i in self.high else 2)
        if l==self.d+1:
            assert self.high[x]==i==p
            return (self.mark(p),)
        b,t=self.slots[x][p]
        bound=self.k if b==p else self.d
        price=cn.price(h,((),)*(p+1),(bound,))
        tail=tuple((r,self.f[v]if r%2 else v)for r,v in price)
        return ((self.mark(b),) if b>=0 else ())+((2*self.d,0),)*t+tail

    def covers(self,b):
        assert len(b)==visible(self.y,self.f)
        paths=[dm._column(c,i,self.d)for i,c in enumerate(b)]
        for i,c in enumerate(b):assert not c or c[0][1]
        for x,c in enumerate(self.a):
            for i,h in enumerate(c):
                if not h:continue
                v=self.price(x,i,h)
                t=self.f[x]
                while t>self.f[i]:
                    t=next((p for w,p in paths[t] if w>=v),-1)
                if t!=self.f[i]:
                    raise ArithmeticError((x,i,w.pairs(h),self.f,v,self.y,show_bt(b)[:300]))
        return self


def initial(d,k,j,m):
    v=w.step(raw(d,k),j,check=False)
    y=w.step(v,m,check=False)
    f=(0,)+tuple(i//2 for i in range(1,2*j+2))+tuple(range(j+1,j+1+m))
    top=mark(d,k,j)
    x=bt_step(top,m+2)
    cap=x[:-1]+(x[-1][:-1]+((j,()),),)
    b=bt_step(cap,m)
    if not m:b=top[:-1]
    assert bt_standard(b) and b<top
    return Chart.make(y,d,k,f).covers(b),b


def advance(c,b,n,*,check=True):
    y,d,k,f=c.y,c.d,c.k,c.f
    x=len(y)-1
    r=c.root[x]
    z=w.step(y,n,check=False)
    if x==r:
        f1=f[:-1]
        t=b
    elif x==r+1:
        f1=f[:r]+(-1,)*(len(z)-r)
        t=b[:visible(z,f1)]
    elif not n:
        f1=f[:-1]
        if f[x]==f[x-1]:
            s=c.high[x-1]
            cost=(c.mark(s),)
            v=dm._ordinary(b,f[s],cost,d,check)
            t=v[:-1]+(v[-1][:-1],)
        else:t=b[:visible(z,f1)]
    else:
        s=w.bad_root(c.a[x])
        h=x-s;delta=f[x]-f[s]
        offset=2 if f[x]==f[x-1] else 1
        assert delta>0
        f1=f[:x]+tuple(f[i]+m*delta*offset for m in range(1,n+1)for i in range(s,x))
        if s==r:
            assert offset==1
            cost=()
        else:
            cut=Chart.make(z,d,k,f1)
            cost=max(cut.price(x,i,cut.a[x][i])for i in range(s,x))
            if x in c.high:cost+=((2*d,0),)*(n-1)
            if offset==2:cost=max(cost,(c.mark(s),))
            if f[s]==f[s-1]:cost=max(cost,(I,))
            assert cost<c.price(x,s,c.a[x][s]),(s,x,cost,c.a[x][s])
        v=dm._ordinary(b,f[s],cost,d,check)
        t=bt_step(v,offset*(n+1)-1)[:visible(z,f1)]
    assert t<b or x==r and t==b
    if check:assert bt_standard(t)
    zc=Chart.make(z,d,k,f1)
    return zc.covers(t),t


def demo(maxd=3,N=180):
    out=Counter();rng=Random(608133)
    for d in range(1,maxd+1):
        for k in range(1,d+1):
            for i in range(N):
                j=rng.randint(1,5);m=rng.randint(0,4)
                c,b=initial(d,k,j,m)
                trace=[]
                for _ in range(20):
                    if not c.y or len(c.y)>26 or len(b)>55 or c.y[-1]>10**9:break
                    n=rng.randrange(4)
                    if rng.random()<.31:n=0
                    trace.append(n)
                    try:
                        if len(c.y)>1 and c.f[-1]==c.f[-2] and c.y[-2]>1:
                            out['expand'if n else 'trim']+=1
                        if n and c.y[-1]>1:
                            a=w.bad_root(c.a[-1])
                            if a in c.high:out['trigger']+=1
                        c,b=advance(c,b,n,check=True)
                    except Exception:
                        print('FAIL',d,k,j,m,trace,c.y,c.f,show_bt(b)[:220],flush=True)
                        raise
                    out["moves"]+=1
                    if rng.random()<.2 and len(c.y)>6:
                        for _ in range(rng.randint(1,len(c.y)-3)):
                            trace.append(0);c,b=advance(c,b,0,check=False)
            print(d,k,out,flush=True)
    return out


def stress(d,k,N=300):
    out=Counter();rng=Random(7583+d*d+k)
    for i in range(N):
        j=rng.randint(1,5);m=rng.randint(0,4)
        c,b=initial(d,k,j,m)
        trace=[]
        for _ in range(15):
            if len(c.y)<3 or c.y[-1]>100000:break
            if rng.random()<.6 or len(c.y)>15 or len(b)>24:
                t=rng.randint(2,min(len(c.y),16))
                while len(c.y)>t:
                    trace.append(0)
                    c,b=advance(c,b,0,check=False)
            if len(c.y)<3:break
            x=len(c.y)-1
            v=c.y[-1]
            if v>1 and rng.random()<.75:v=rng.randrange(max(2,v-10),v+1)
            while c.y[-1]>v:
                trace.append(1)
                c,b=advance(c,b,1,check=False)
                while len(c.y)>x+1:
                    trace.append(0)
                    c,b=advance(c,b,0,check=False)
            n=rng.randint(1,3)
            trace.append(n)
            assert len(c.y)==x+1
            a=w.bad_root(c.a[x])
            if a in c.high:out["H_actor"]+=1
            if c.f[x]==c.f[x-1]:out["split"]+=1
            if a>0 and c.f[a]==c.f[a-1] and c.y[a-1]!=1:out["actor_second"]+=1
            if a+1<x and c.f[a]==c.f[a+1] and a in c.high:out["actor_first"]+=1
            try:
                c,b=advance(c,b,n,check=rng.random()<.1)
            except Exception:
                print("FAIL",d,k,j,m,trace,c.y,c.f,show_bt(b)[:260],flush=True)
                raise
            out["moves"]+=1
        out["all"]+=len(trace)
    return out


if __name__=='__main__':
    import sys
    print(globals()[sys.argv[1]](*map(int,sys.argv[2:])))
