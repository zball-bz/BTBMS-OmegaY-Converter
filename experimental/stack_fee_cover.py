"""为多组 p,q,g,t 同时提供内层早名的真实付款。见 stack_fee_upper.md。"""
from __future__ import annotations
from experimental import m_open as op
from experimental.m_open import Y, bare, channel, disp, named, key, unkey, token, add
from experimental.stack_fee import fee, D as Dinit, StackFee
from full import weak_y as w, grades as bt
from full.embedding import bt_standard
from low.native_bt import reachable
from experimental import cnf_upper as cn
from collections import Counter
from dataclasses import dataclass
from random import Random

def raw(d,i):
 return StackFee(d,i).raw()

def score(x,p,d,i):return tuple(key(x,h)for j,h in fee(x,p,d,i))

def rep(d,i,N):
 def pairs(p,k):
    x=p+1;g=p+2;t=p+3
    l=2*k
    H=((g,bare),)+fee(t,p,d,i)
    tail=pairs(t+1,k-1)if k else ()
    J=d,(H,)+tail
    return (((p-1,Dinit(p,p-1,d,i,l)),),((p,Dinit(x,p,d,i,l)),),
            ((x,Dinit(g,p,d,i,l)),(x,J)))
 return ((),)+pairs(1,N)

@dataclass
class Cover:
    y: tuple
    d: int
    B: tuple
    f: tuple
    levels: tuple = ()
    lev: int = 0

    def __post_init__(self):
        self.S=Y(self.y,self.d)
        assert len(self.f)==len(self.y)
        self.Jmem={};self.trace_mem={}



    def col(self,x):
        b=self.B;z=0
        for g in self.S.path[x]:
            at=self.f[g]
            b=b[at-z][1][1][1]
            z=at+1
        return b[self.f[x]-z]

    def trace(self,x):
        """列号按当前可见路径。进入标点时只保留前二槽。"""
        path=self.S.path[x]
        if path in self.trace_mem:return self.trace_mem[path]
        z=0;b=self.B;out=[]
        for g in path:
            at=self.f[g]
            out.extend(b[:at-z]);out.append(b[at-z][:2])
            b=b[at-z][1][1][1];z=at+1
        out.extend(b)
        paths=[]
        for t,c in enumerate(out):
            s=();seq=[]
            for i,h in c:
                s=add(s,key(t,h));seq.append((s,i))
            paths.append(tuple(seq))
        self.trace_mem[path]=paths
        return paths

    def K(self,p):return named(self.f[p],self.d)

    def level(self,x):
        return 2*self.levels[x]+2 if self.levels else 2

    def D(self,p,x):
        return key(self.f[x],Dinit(self.f[x],self.f[p],self.d,self.lev,2*self.levels[x]))

    def J(self,g):
        if g not in self.Jmem:
            self.Jmem[g]=key(self.f[g],self.col(g)[1][1])
        return self.Jmem[g]

    def charge(self,s,x,p,i):
        U=(self.K(p),)
        n=1
        for q,b,g in s.duties[x]:
            if b!=p or q>i:continue
            if g is not None:
                U=add(U,self.J(g));n=0
            if q<i and s.a[x][q]==channel(self.d,p,q,self.d):n+=1
        return U,n

    def vector(self,h):
        costs=cn.price(h,((),)*(h[0][1]+1),(self.d,))
        return tuple((j//2,())if j%2==0 else
                     named(self.f[t],j//2)for j,t in costs)

    def price(self,x,i,h,s=None):
        if s is None:s=self.S
        if not h:return ()
        p,k=h[0][1:]
        d=self.d
        if p==s.roots[x]:
            assert h==w.extend((),p,0)
            return (bare,)
        if x in s.t and i>s.src[s.t[x]]:return (bare,)
        if k==0:return (self.K(p),)
        if x in s.t:
            g=s.t[x]
            if i==s.src[g]:return score(self.f[x],self.f[p],d,self.lev)
        if k<=self.lev:
            v=cn.price(h,((),)*(p+1),(self.lev,))
            return (self.K(p),)+tuple((j//2,())if j%2==0 else named(self.f[t],j//2)for j,t in v)
        if k<=d:return (self.K(p),)+self.vector(h)
        assert k==d+1
        if len(h)>2:
            a=h[1][1]
            U,n=self.charge(s,x,p,a)
            return U+((d,()),)*n+self.vector(h[1:])
        assert s.src[x]==p
        if x in s.marks or x in s.owners:
            return (self.D(p,x),)
        U,n=self.charge(s,x,p,x)
        return U+((d,()),)*(n+1)

    def check(self,cert=False):
        f,s=self.f,self.S
        if self.levels:
            assert len(self.levels)==len(self.y)
            for x,p in s.src.items():
                for q,r in s.src.items():
                    if p==r and q<x and s.a[x][q]>=channel(self.d,p,q,0):
                        assert self.levels[q]==self.levels[x],(self.y,q,x,p,self.levels)
                for g in s.path[x]:
                    if s.src[g]==p:
                        assert self.levels[x]<self.levels[g],(self.y,x,g,self.levels)
        for g,q in self.S.marks.items():
            col=self.col(g)
            p=f[s.src[g]]; x=f[g];a=f[q]
            assert col[0]==(a,Dinit(x,p,self.d,self.lev,2*self.levels[g])) and col[1][0]==a
            if g not in s.groups:
                assert self.J(g)==self.K(s.src[g]),(g,q,self.y,disp(self.B))
            else:
                Z=self.J(g)
                assert self.K(s.src[g])<Z<self.D(s.src[g],g),(g,self.levels[g],Z,self.D(s.src[g],g))
        for t,g in s.t.items():
            col=self.col(t)
            p=f[s.src[g]]; x=f[t]
            assert col==((f[g],bare),)+fee(x,p,self.d,self.lev),(t,g,col)
        for q,gs in s.owners.items():
            fees=[self.J(g)for g in gs]
            assert fees==sorted(fees,reverse=True)
        for x,C in enumerate(s.a):
            paths=self.trace(x)
            if any(C) and x not in s.t:
                assert self.col(x)[0][1]!=bare,(x,self.y,self.col(x))
            for i,h in enumerate(C):
                if not h:continue
                P=self.price(x,i,h)
                assert s.path[x][:len(s.path[i])]==s.path[i]
                j=f[x]
                while j>f[i]:j=next((u for v,u in paths[j]if v>=P),-1)
                if j!=f[i]:
                    print('bad',x,i,h,P,self.y,self.f,disp(self.B)[:450])
                    raise ArithmeticError('missing BT path')
        if cert:assert bt_standard(bt.decode(self.B)),disp(self.B)[:450]
        return self

    def cut(self,x,col=None):
        """截至位置 x，必要时重写到给出的列。"""
        def go(forest,start,path):
            if not path:
                i=self.f[x]-start
                c=forest[i] if col is None else col
                return forest[:i]+(c,)
            i=self.f[path[0]]-start
            a,b=forest[i][:2]
            p,(d,v)=b
            seg=go(v,start+i+1,path[1:])
            return forest[:i]+((a,(p,(d,seg))),)
        return go(self.B,0,self.S.path[x])

    def cap(self,x,Q,P):
        col=self.col(x)
        paths=self.trace(x)
        X=self.f[x]
        j=next(i for i,(v,p)in enumerate(paths[X])if v>Q)
        prior=paths[X][j-1][0]if j else ()
        out=col[:j]
        t=0
        while t<min(len(prior),len(Q)) and prior[t]==Q[t]:t+=1
        p=col[j][0]
        if t<len(Q) and Q[t][0]==self.d and Q[t][1] and len(Q[t][1][0])>1 and Q[t][1][0][1][1]!=bare:
            h=Q[t]
            assert h in {self.J(g) for g in self.S.groups},(h,Q,x,bare)
            # 首个需补的非空材料字。先写成末尾有一裸宿主的可重复版本。
            d,segment=unkey(X,h)
            anchor=self.cut(x,out+((p,(d,segment+(((X,bare),),))),))
            assert anchor<=self.B and bt_standard(bt.decode(anchor)), ("bad transfer",disp(anchor)[:600],self.y)
        out+=tuple((p,unkey(X,h))for h in Q[t:])+((P,bare),)
        assert bt.strength(out[:-1],X)==Q
        return self.cut(x,out)

    def move(self,n,*,check=False,audit=True):
        f,s,d=self.f,self.S,self.d
        x=len(f)-1
        assert x>=0
        y=w.step(self.y,n,check=False)
        c=w.bad_root(s.a[x])
        cap=None
        if x in s.t:
            g=s.t[x]
            assert c==s.marks[g]
            q=f[c];z=f[g];p=s.src[g]
            prev=self.col(g)[1][1][1][:f[x]-z-1]
            J=(d,prev) if prev else unkey(z,self.K(p))
            cut=self.col(g)[:1]+((q,J),)
            if n:
                cap=self.cut(g,cut+((q,bare),))
                new=bt.step(cap,n*2+1)
                L=z-q
                f2=f[:x]+tuple(f[i]+2*j*L for j in range(1,n+1)for i in range(c,x))
                typ="user"
            else:
                new=self.cut(g,cut)
                f2=f[:x];typ="user0"
        elif c<0 or not n:
            f2=f[:x]
            new=self.cut(x-1)if x else ()
            typ="drop"
        else:
            s2=Y(y,d)
            X=f[x];a=f[c];gap=X-a
            f2=f[:x]+tuple(f[i]+j*gap for j in range(1,n+1)for i in range(c,x))
            if x in s.marks:
                cap=self.cut(x,self.col(x)[:1]+((a,bare),))
                typ="mark"
            else:
                W=max((self.price(x,i,s2.a[x][i],s2)for i in range(c,x)),default=())
                if s.a[x][c]!=w.extend((),s.roots[x],0):
                    W=max(W,(token,))
                assert W<self.price(x,c,s.a[x][c]),(x,c,s.a[x][c],W,self.price(x,c,s.a[x][c]),self.y)
                cap=self.cap(x,W,a)
                typ="pay"
                if s.path[x]!=s.path[c]:typ="cross"
                elif c in s.marks:typ="clone"
                elif c in s.t:typ="fork"
                if any(h[0]==d and h[1] and h not in {self.K(u)for u in range(x)}for h in W):typ+="J"
            new=bt.step(cap,n)
        assert new<self.B
        if check and cap:
            assert bt_standard(bt.decode(cap)), ("bad cap",typ,disp(cap)[:650],self.y,n)
            assert reachable(bt.decode(self.B),bt.decode(cap)), ("unreachable",disp(cap)[:650])
        lvl=self.levels[:x]+(self.levels[c:x]*n if c>=0 else ())
        z=Cover(y,d,new,f2,lvl,self.lev)
        if c>=0 and n:
            z=Cover(y,d,z.cut(len(y)-1),f2,lvl,self.lev)
        if audit:z.check(check)
        return z,typ



def make(d,i,n):
 y=w.step(raw(d,i),n,check=False)
 levels=(0,)+tuple(j for j in reversed(range(n+1))for _ in range(4))
 return Cover(y,d,rep(d,i,n),tuple(range(len(y))),levels,i).check(True)
def sample(d,i,N=100,nmax=3,seed=741):
 rng=Random(seed+d)
 stats=Counter()
 cache={}
 for repn in range(N):
    j=rng.randrange(nmax+1)
    if j not in cache:cache[j]=make(d,i,j)
    s=cache[j]
    hist=[]
    for step in range(50):
        if not s.y:break
        n=rng.choice([0,0,0,0,1,1,2])
        if len(s.y)>22 or s.y[-1]>10**6:n=0
        hist.append(n)
        try:s,kind=s.move(n,check=repn%20==0)
        except:print('bad',d,i,j,hist,s.y,s.f,op.disp(s.B)[:420],flush=True);raise
        stats[kind]+=1
 return stats

if __name__=='__main__':
 import sys
 print(sample(*map(int,sys.argv[1:])))
