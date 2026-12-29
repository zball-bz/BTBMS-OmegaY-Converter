"""带公共纯价的独立末裸同胞。"""
from random import Random
from collections import Counter
from low.native_bt import _word,_prefix,reachable
from .bare_marks import *
from .marked_cover import Lane

@dataclass(frozen=True)
class State:
    y:tuple
    b:tuple
    P:tuple
    lanes:tuple
    limits:tuple
    f:tuple

    @classmethod
    def start(cls,tag,n):
        p=tag.prefix
        k=len(p)
        assert k>0
        D=tag.all[:-1]
        r=len(D)
        y=wy.step(tag.y(),n)
        b=bt_step(tag.bt(),n+k)
        f=tuple(i*(r+1)for i in range(k))+tuple(range(k*(r+1),len(b)))
        lanes=tuple(Lane(p[:i],p[i])for i in range(k))+((Lane(p,-1),)+(None,)*r)*(n+1)
        limits=(None,)*k+((-1,)+D)*(n+1)
        return cls(y,b,p,lanes,limits,f).check()

    def price(self,h):
        if not h:return ()
        p,k=h[0][1:]
        v=self.lanes[p].price(h)
        return tuple((j,self.f[z]if j%2 else 0)for j,z in v)

    def check(self):
        v,b,a,g,f=self.y,self.b,self.lanes,self.limits,self.f
        p0=self.P
        assert len(v)==len(f)==len(a)==len(g)
        assert not b or f[-1]+1==len(b)
        assert bt_standard(b)
        paths=tuple(dm._column(c,i,p0[0]) for i,c in enumerate(b))
        old=wy.encode(v)
        for x,c in enumerate(old):
            mark=a[x] is None
            if mark:
                p=wy.bad_root(c)
                assert c==old[p]+(wy.extend((),p,g[x]+1),)+((),)*(x-p-1)
                assert g[p] is not None and g[x]>=g[p] and a[p] is not None
                assert all(a[j]is None and g[j]>=g[x]for j in range(p+1,x))
                z=f[x]
                assert b[z]==tuple((f[p],cn.K(z,z)*e)for e in p0)+((f[p],dm._J(z,g[x]) if g[x]>=0 else ()),)
            elif g[x] is not None:
                assert a[x].prefix[:len(p0)]==p0 and all(k<=g[x] for k in a[x].bound[len(p0):])
            else:assert a[x].bound==p0[:len(a[x].bound)]
            wanted={}
            for i,h in enumerate(c):
                if not h:continue
                assert a[i]is not None
                if mark and i==p:u=cn.word(p0)+(((2*g[x]+1,-1) if g[x]>=0 else (0,0)),)
                else:
                    h0=h[0][1]
                    if g[h0]is not None:assert g[x] is not None and g[h0]<=g[x]
                    if i==h0 and not mark:
                        u=a[i];z=a[x]
                        assert h[0][2]<=u.degree
                        assert u.bound<=z.prefix or (u==z and h[0][2]<u.degree)
                    u=self.price(h)
                wanted[h]=u
                s=f[x]
                while s>f[i]:
                    s=next((p1 for v1,p1 in paths[s]if u<=v1),-1)
                assert s==f[i],(self,x,i,h,u)
            z=[wanted[h]for h in sorted(wanted)]
            assert all(l<r for l,r in zip(z,z[1:])),(x,c,z,self)
        return self

    def step(self,n):
        if not self.y:raise ValueError("空词没有支")
        y=wy.step(self.y,n)
        b,a,g,f=self.b,self.lanes,self.limits,self.f
        P=self.P
        if n==0 or self.y[-1]==1:
            f=f[:-1];a=a[:-1];g=g[:-1]
            t=b[:f[-1]+1]if f else ()
        else:
            _,seam,p=wy.cut(self.y)
            width=f[-1]-f[p]
            if a[-1] is None and g[-1]==-1:
                cap=b
                a=a[:-1]+a[p:-1]*n;g=g[:-1]+g[p:-1]*n
            elif a[-1] is None:
                e=g[-1]
                k=max((len(z.prefix)+1 for z in a[:p]if z is not None),default=0)
                base=bt_step(b,k+n+1)
                cap=base[:-1]+(base[-1][:-1]+((f[p],()),),)
                assert reachable(base,cap)
                tail=a[p+1:-1]
                assert all(z is None for z in tail)
                a=a[:p]+tuple(q for j in range(n+1)for q in (Lane(P+(e,)*(k+j),e),)+tail)
                g=g[:p]+((e,)+g[p+1:-1])*(n+1)
            else:
                cost=max(self.price(h)for h in seam[p:])
                cap=dm._ordinary(b,f[p],cost,P[0],True)
                a=a[:-1]+a[p:-1]*n;g=g[:-1]+g[p:-1]*n
            f=f[:-1]+tuple(i+j*width for j in range(1,n+1)for i in f[p:-1])
            t=bt_step(cap,n)[:f[-1]+1]
        assert t<b
        return State(y,t,P,a,g,f).check()

    def take(self,n):
        return State(self.y[:n],self.b[:self.f[n-1]+1],self.P,self.lanes[:n],self.limits[:n],self.f[:n]).check()


def instance(rng,d):
    h=rng.randint(0,d)
    p=tuple(sorted([rng.randint(h,d)for _ in range(rng.randint(0,3))]+[h],reverse=True))
    D=tuple(sorted((rng.randint(0,h-1)for _ in range(rng.randrange(5))),reverse=True)) if h>0 else ()
    return Bare(p,D,rng.randint(1,4))


def upper(n=350,d=4,seed=593):
    rng=Random(seed)
    c=Counter();seen=set()
    for i in range(n):
        t=instance(rng,d)
        y,b=t.y(),t.bt()
        assert wy.standard(y)and bt_standard(b)
        assert read(y)==read(b,True)==t
        seen.add((y,b))
        j=rng.randrange(4)
        s=State.start(t,j)
        path=[j]
        for _ in range(35):
            if not s.y or len(s.y)>32 or len(tuple(_word(s.b)))>470:break
            i=rng.choice([0,0,0,1,1,2,3])
            if len(s.y)>15 and i>1:i=1
            if i:c[('bare' if s.limits[-1]==-1 else 'positive') if s.lanes[-1]is None else 'ordinary']+=1
            try:
                path.append(i)
                s=s.step(i)
                if s.y and rng.random()<.18:
                    i=rng.randint(1,len(s.y))
                    s=s.take(i);path.append(-i)
            except Exception:
                print(t,path,s,flush=True)
                raise
            c['steps']+=1
    rows=sorted(seen)
    assert all(x[0]<y[0] and x[1]<y[1]for x,y in zip(rows,rows[1:]))
    c['anchors']=len(rows)
    print(c)


def audit(b,z,n,c):
    P=z.prefix
    D=z.all[:-1]
    cap=tuple((k,False)for k in P)
    r=len(z.marks)
    R=len(D)
    def walk(f,prior):
        stack=list(prior)
        for i,col in enumerate(f):
            x=len(stack)
            def count(x):
                m=0
                while m<R and x+1+m<len(prior)+len(f):
                    a=x+1+m-len(prior)
                    if f[a]!=row(x+1+m,P,D[m],x):break
                    assert a+1==len(f)or not f[a+1]or f[a+1][0][0]<x+1+m
                    m+=1
                return m
            m=count(x)
            k=0
            if m<r and i+1+m<len(f):
                z0=x+1+m
                v=f[i+m+1]
                if v[:len(P)]==row(z0,P,0,x)[:-1]:
                    for u,h in v[len(P):]:
                        if u!=x or h!=cn.K(z0,z0)*D[m]:break
                        k+=1
            elif m>=r:
                z0=x
                while True:
                    t=z0+m+1
                    if t>=len(prior)+len(f) or f[t-len(prior)]!=row(t,P,0,z0)[:-1] or count(t)!=m:break
                    k+=1;z0=t
            if m==R:assert k<=n,(x,m,k,n)
            live=i+1<len(f)and f[i+1] and f[i+1][0][0]==x
            w=()
            for p,h in col:
                u=0
                while u<len(h)and h[u]==((x,()),(x,())):u+=1
                a=(u,bool(h[u:]))
                while w and w[-1]<a:w=w[:-1]
                w+=(a,)
                c['slots']+=1
                m0,k0,live0=stack[p]
                if m0>=x-p>=1 and p+i>=x and col==row(x,P,D[x-p-1],p):continue
                if m0<r:assert w<cap+((D[m0],False),)*(k0+1)
                else:assert w<=cap
            if m>=r and live:
                assert w<=cap
                if w==cap:
                    m0,k0,live0=stack[col[-1][0]]
                    if m0>=r:
                        c['edge']+=1
                        c['same' if m==m0 else 'less']+=1
                        assert live0 and (m,k)<(m0,k0),(x,col,m,k,m0,k0)
            stack.append((m,k,live))
            for p,h in col:
                if h:walk(h,stack)
            c['positions']+=1
    walk(b,())


def lower(n=300,d=5,seed=78):
    rng=Random(seed)
    c=Counter()
    for _ in range(n):
        z=instance(rng,d)
        j=rng.randint(1,5)
        b=bt_step(z.bt(),j)
        path=[j]
        if z.prefix==(0,):continue
        for _ in range(40):
            if not b:break
            try:audit(b,z,j,c)
            except Exception:
                print(z,path,show_bt(b)[:1300],flush=True)
                raise
            c['tables']+=1
            i=rng.choice([0,0,0,1,1,1,2,2,3])
            path.append(i);b=bt_step(b,i)
            length=len(tuple(_word(b)))
            if length>970:break
            if length>260 or length>5 and rng.random()<.18:
                i=rng.randrange(length//3,length)
                path.append(-i);b=_prefix(b,i)
    print(dict(c),flush=True)


if __name__=='__main__':
    import sys
    globals()[sys.argv[1]](*map(int,sys.argv[2:]))
