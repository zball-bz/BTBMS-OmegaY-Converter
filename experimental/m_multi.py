"""任意早组及复制深度，纯高端点左边的逐支坐标。"""
from itertools import product
from dataclasses import dataclass
from random import Random
from collections import Counter
from full import grades as bt, weak_y as w
from full.embedding import bt_standard
from full.strong import standard
from low.native_bt import show_bt, reachable, bt_step
from experimental import m_open as op, cnf_upper as cn, strong_crown
from experimental import pure_cover as support
from experimental.pure_rows import Pure
from experimental.diagonal import Point
bare=bt.BARE


def fee(x,P):return tuple((x,(i,()))for i in P)


def row(d,k,x,p,s,P):
    if not k:
        u=(d,(((x,bare),(p,bare)),));j=(d,(((x,bare),),))
        return (u,(d,j[1]*2)) if s is None else (u,)+(j,)*s
    return ((d,(((x,bare),)+fee(p,P)+tuple((p,h)for h in row(d,k-1,x+1,p,s,P)),)),)


def actual(d,k,r,P=(),s=None):
    P=tuple(P);L=P+(d+1,)
    prefix=((),)+tuple(fee(x,L)for x in range(r-1))
    return bt.decode(prefix+(fee(r-1,P)+tuple((r-1,h)for h in row(d,k,r,r-1,s,P)),))


def raw(d,k,r,P=()):
    return Pure(P+(d+1,),r).y_run(k,raw=True)



@dataclass(frozen=True,order=True)
class Branch:
    levels:tuple
    copies:int
    step:int

    def __post_init__(self):
        self.base
        if type(self.step)!=int or self.step<0:raise ValueError("支号必须为非负整数")

    @property
    def base(self):return Pure(self.levels,self.copies)

    def y(self):return self.base.y_run(self.step)

    def raw(self):return self.base.y_run(self.step,raw=True)

    def bt(self):return actual(self.base.d,self.step,self.copies,self.levels[:-1])

    def run(self,r):
        if type(r)!=int or r<0:raise ValueError("支号必须为非负整数")
        return actual(self.base.d,self.step,self.copies,self.levels[:-1],r)

    def at(self,bt):return self.bt()if bt else self.y()

    @classmethod
    def read(cls,t,side):
        if side:
            z=bt.encode(tuple(t),check=False)
            if len(z)<2 or not z[-1]:raise ValueError("缺少付款")
            P=()
            c=z[-1]
            while c and not c[0][1][1]:
                P+=(c[0][1][0],)
                c=c[1:]
            if not c:raise ValueError("没有开放槽")
            d=c[0][1][0]
            k=0
            while len(c)==1:
                h=c[0][1][1]
                if len(h)!=1:raise ValueError("开放列数不对")
                c=h[0][1+len(P):]
                k+=1
            x=cls(P+(d+1,),len(z)-1,k)
        else:
            y=tuple(t)
            c=y.index(2)-1
            p=Point.from_y(y[:c])
            x=cls(p.levels,p.copies,(len(y)-2*c-2)//3)
        if tuple(t)!=x.at(side):raise ValueError("不属于本族逐支端点")
        return x


def to_bt(y):return Branch.read(y,False).bt()


def to_y(b):return Branch.read(b,True).y()


def setup(d,N,l,r,P):
    P=tuple(P);full=P+(d+1,);R=l+1
    m=(len(P)+r)//r
    offset=r*m-len(P)-1
    p=r*m+r-1
    def D(x,k):return row(d,k,x,p,R+k,P)
    def J(g,k):
        assert k
        t=g+1
        part=(((g,bare),)+fee(p,P)+tuple((p,h)for h in D(t,k-1)),)
        if k==1:
            part+=tuple(fee(x-1,P)+tuple((x-1,h)for h in D(x,0)) for x in range(t+1,t+1+2*(l+1)))
        else:
            q=t+1;b=q+1
            part+=(fee(t,P)+((t,D(q,k-1)[0]),)*2,
                   fee(q,P)+((q,D(b,k-1)[0]),(q,(d,J(b,k-1)))))
        return part
    B=((),)+tuple(fee(i,full)if (i+1)%r else
                  fee(i,P)+tuple((i,h)for h in row(d,N,i+1,i,R+N+1,P)) for i in range(p))
    carry=(((p-1,(d+1,())),)if r>1 else ())
    if N:
        B+=(fee(p,P)+((p,D(p+1,N)[0]),)+carry,
            fee(p+1,P)+((p+1,D(p+2,N)[0]),(p+1,(d,J(p+2,N)))))
    else:
        B+=tuple(fee(x-1,P)+tuple((x-1,h)for h in row(d,0,x,x-1,R,P))+carry for x in range(p+1,p+1+2*(l+1)))
    y=w.step(raw(d,N,r,P),l,check=False)
    f=(0,)+tuple(range(offset+1,offset+len(y)))
    levels=(0,)*(len(P)+r+1)+tuple(k for k in reversed(range(1,N+1))for j in range(3))+(0,)*(2*l+2)
    return Cover(y,d,B,f,levels,r,P,R)


def test():
    stats=Counter()
    for P in [(),(1,),(2,),(3,2),(2,2,1),(1,1),(3,3,2)]:
        for d,r,N,l in product(range(P[-1] if P else 3),range(1,4),range(3),range(3)):
            z=setup(d,N,l,r,P).check()
            y,B=z.y,z.B
            Y=raw(d,N,r,P)
            A=actual(d,N,r,P)
            if not bt_standard(A) or not bt_standard(bt.decode(B)) or not bt.decode(B)<A:
                print('fail',d,N,l,r,P,'top',bt_standard(A),'start',bt_standard(bt.decode(B)),'cmp',bt.decode(B)<A,flush=True)
                print(op.disp(B)[:490],show_bt(A)[:380],flush=True)
                return
            pt=Branch(P+(d+1,),r,N)
            assert Branch.read(A,True)==Branch.read(pt.y(),False)==pt
            assert strong_crown.crown(Y)==pt.y() and w.standard(pt.y())
            assert w.step(pt.base.y(),N)==pt.y()
            assert bt_step(A,l)==actual(d,N,r,P,l)
            lo=N+int(not P and d==0)
            assert pt.base.bt_run(lo)<A<pt.base.bt_run(lo+1)
            assert bt.decode(B)<actual(d,N,r,P,N+l+3)
            stats['points']+=1
    return stats

@dataclass
class Cover(support.Cover):
    r:int=1

    def bound(self,p,k):
        x=self.f[p]+1
        return tuple(op.key(x,h)for h in row(self.d,k,x,self.f[p],self.r+k,self.P))

    def D(self,p,x):
        return self.bound(p,self.levels[x])[0]

    def J(self,g):
        if self.levels[g]:return super().J(g)
        return self.bound(self.S.src[g],0)[1]

    def price(self,x,i,h,s=None):
        if s is None:s=self.S
        if h and len(h)==2 and h[0][2]==self.d+1 and s.last(h[0][1]) and (x in s.marks or x in s.owners):
            return self.pre+self.bound(s.src[x],self.levels[x])
        return super().price(x,i,h,s)

    def check(self,cert=False):
        f,s=self.f,self.S
        assert len(self.levels)==len(self.y)
        for x,p in s.src.items():
            for q,r in s.src.items():
                if p==r and q<x and s.a[x][q]>=op.channel(self.d,s.high[q][0],q,0):
                    assert self.levels[q]==self.levels[x], (self.y,q,x,p,self.levels)
            for g in s.path[x]:
                if s.src[g]==p:
                    assert self.levels[x]<self.levels[g],(self.y,x,g,self.levels)
        for g,q in self.S.marks.items():
            if not self.levels[g]:
                assert g not in s.groups
                continue
            c=self.col(g)
            p=s.src[g];x=f[g];a=f[q];k=self.levels[g]
            assert c[:self.b]==fee(a,self.P)+((a,op.unkey(x,self.D(p,g))),) and c[self.b][0]==a
            if g not in s.groups:assert self.J(g)==self.K(p)
            else:
                Z=self.J(g)
                assert self.bound(p,k-1)[0]<Z<self.bound(p,k)[0]
        for t,g in s.t.items():
            c=self.col(t)
            p=s.src[g];x=f[t];k=self.levels[g]
            assert c==((f[g],bare),)+fee(f[p],self.P)+tuple((f[p],op.unkey(x,h))for h in self.bound(p,k-1)),(t,g,c)
        for q,gs in s.owners.items():
            fees=[self.J(g)for g in gs]
            assert fees==sorted(fees,reverse=True)
        for x,C in enumerate(s.a):
            count=Counter(p for q,p,g in s.duties[x]if g is not None and self.levels[g]==0)
            assert max(count.values(),default=0)<self.r
            paths=self.trace(x)
            if any(C) and x not in s.t:assert self.col(x)[0][1]!=bare,(x,self.y,self.col(x))
            for i,h in enumerate(C):
                if not h:continue
                P=self.price(x,i,h)
                assert s.path[x][:len(s.path[i])]==s.path[i]
                z=f[x]
                while z>f[i]:z=next((u for v,u in paths[z]if v>=P),-1)
                if z!=f[i]:
                    print('bad',x,i,h,P,self.y,self.f,op.disp(self.B)[:420])
                    raise ArithmeticError('missing BT path')
        if cert:assert bt_standard(bt.decode(self.B)),op.disp(self.B)[:420]
        return self

    def move(self,n,check=False):
        f,s,d=self.f,self.S,self.d
        x=len(f)-1
        assert x>=0
        y=w.step(self.y,n,check=False)
        c=w.bad_root(s.a[x])
        cap=None
        if x in s.t:
            g=s.t[x]
            assert c==s.marks[g] and self.levels[g]>0
            q=f[c];z=f[g];p=s.src[g]
            prev=self.col(g)[self.b][1][1][:f[x]-z-1]
            J=(d,prev) if prev else op.unkey(z,self.K(p))
            cut=self.col(g)[:self.b]+((q,J),)
            if n:
                cap=self.cut(g,cut+((q,bare),))
                new=bt.step(cap,n*2+1)
                gap=z-q
                f2=f[:x]+tuple(f[i]+2*j*gap for j in range(1,n+1)for i in range(c,x))
                typ="user"
            else:
                new=self.cut(g,cut)
                f2=f[:x];typ="user0"
        elif c<0 or not n:
            f2=f[:x]
            new=self.cut(x-1)if x else ()
            typ="drop"
        else:
            s2=support.Y(y,d,self.depth,self.P)
            X=f[x];a=f[c];gap=X-a
            f2=f[:x]+tuple(f[i]+j*gap for j in range(1,n+1)for i in range(c,x))
            if x in s.marks and self.levels[x]:
                cap=self.cut(x,self.col(x)[:self.b]+((a,bare),))
                typ="mark"
            else:
                W=max((self.price(x,i,s2.a[x][i],s2)for i in range(c,x)),default=())
                if x in s.marks:W+=((d,()),)*(n-1)
                if s.a[x][c]!=w.extend((),s.roots[x],0):W=max(W,(op.token,))
                assert W<self.price(x,c,s.a[x][c]),(x,c,s.a[x][c],W,self.price(x,c,s.a[x][c]),self.y)
                cap=self.cap(x,W,a)
                typ="pay"
                if s.path[x]!=s.path[c]:typ="cross"
                elif c in s.marks:typ="clone"
                elif c in s.t:typ="fork"
                elif x in s.marks:typ="leaf"
                if any(h[0]==d and h[1] and len(h[1][0])>1 and h[1][0][1][1]!=bare for h in W):typ+="J"
            new=bt.step(cap,n)
        assert new<self.B
        if check and cap:
            assert bt_standard(bt.decode(cap)), ("bad cap",typ,op.disp(cap)[:620],self.y,n)
            assert reachable(bt.decode(self.B),bt.decode(cap))
        lvl=self.levels[:x]+(self.levels[c:x]*n if c>=0 else ())
        z=Cover(y,d,new,f2,lvl,self.depth,self.P,self.r)
        if c>=0 and n:z=Cover(y,d,z.cut(len(y)-1),f2,lvl,self.depth,self.P,self.r)
        return z.check(check),typ



def sample(d,N,r,P,T=50,seed=412):
    rng=Random(seed+d*31+r*13)
    count=Counter()
    for i in range(T):
        t=rng.choice(range(4))
        z=setup(d,N,t,r,P).check(i==0)
        hist=[]
        for j in range(40):
            if not z.y or len(z.y)>64:break
            n=0 if len(z.y)>26 or z.y[-1]>2**28 else rng.choice([0,0,0,0,1,1,2])
            hist.append(n)
            try:z,kind=z.move(n,check=i%21==0)
            except Exception:
                print("fail",d,N,r,P,t,hist,z.y,z.f,z.levels,op.disp(z.B)[:650],flush=True);raise
            count[kind]+=1
            count['depth']=max(count['depth'],max(map(len,z.S.path),default=0))
    return count

def force(d,N,r,P,l=0,copies=2,opening=2):
    if N<=0:raise ValueError("需要至少一层未开的用户")
    z=setup(d,N,l,r,P).check(True)
    stats=Counter()
    t=3+len(P)+r+3*(N-1)
    def take(n,cert=False):
        nonlocal z
        z,kind=z.move(n,check=cert)
        stats[kind]+=1
    while len(z.y)>t+3:take(0)
    while z.y[-1]>z.y[t]+1:
        width=len(z.y)
        take(1)
        while len(z.y)>width:take(0)
    assert w.bad_root(z.S.a[-1])==t
    take(copies,True)
    take(0)
    assert len(z.S.groups[t-1])==copies+1
    take(opening,True)
    while len(z.y)>t+2*copies+1:take(0)
    take(1,True)
    assert stats["payJ"]+stats["crossJ"]
    return stats



def stress(T=30):
    stats=Counter()
    for P in [(), (1,), (2,), (2,1), (3,2)]:
        for d,r,N in product(range(P[-1]if P else 2), (1,2,3), (0,1,2)):
            s=sample(d,N,r,P,T)
            del s['depth']
            stats.update(s)
    return stats


def forced():
    stats=Counter()
    for P,d,r in [((),0,2), ((1,),0,1), ((2,),1,1), ((),1,2)]:
        for n in range(1,3):stats.update(force(d,n,r,P))
    return stats


if __name__=='__main__':
    import sys
    print(globals()[sys.argv[1]](*map(int,sys.argv[2:])))
