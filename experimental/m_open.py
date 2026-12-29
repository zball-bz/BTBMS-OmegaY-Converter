"""把共同高点的一级用户及内部真实支付装入标点第二槽。"""
from __future__ import annotations
from dataclasses import dataclass
from random import Random
from collections import Counter
from full import grades as bt, weak_y as w
from full.embedding import bt_standard
from low.native_bt import show_bt, reachable
from experimental import p2_price as base, cnf_upper as cn

bare = bt.BARE
token = (0, ((((1,0),bare),),))


def seal(x,p,d,j):
    if not j:return d,()
    return d,( ((x,bare),(p,seal(x+1,p,d,j-1))), )


def named(p,d):return (d,((((1,0),bare),((0,p),bare)),))

def E(p,d,j):return key(p+1,seal(p+1,p,d,j))


def raw(d,offset=None):
    a=base.raw(d,(1,)) if d else (1,2,5,13,21)
    return a+(a[-1]+(d+3 if offset is None else offset),)


def start(d):
    return ((), ((0,seal(1,0,d,4)),), ((1,seal(2,1,d,4)),),
            ((2,seal(3,1,d,4)), (2,(d,(((3,bare),(1,seal(4,1,d,2))),
                                        ((4,seal(5,1,d,2)),))))))


def disp(B):return show_bt(bt.decode(B))


def key(x,h):return bt.key(h,x)


def unkey(x,h):return h[0],bt._move(h[1],lambda a:x+a[1] if a[0] else a[1])


def add(w,h):
    while w and w[-1]<h:w=w[:-1]
    return w+(h,)


def signature(d,p):return w.extend((),p,d+1)


def channel(d,p,i,j):return signature(d,p) if j>d else w.extend(signature(d,p),i,j)


class Y:
    def __init__(self,y,d):
        self.y=y;self.d=d
        a=self.a=w.encode(y,check=False)
        self.src={};self.marks={};self.owners={}
        self.t={};self.groups={};self.roots=[];self.path=[];self.duties=[]
        for x,c in enumerate(a):
            if not any(c):r=x
            self.roots.append(r)
            for i,h in enumerate(c):
                if h and len(h)==2 and h[0][2]>d:
                    p=h[0][1]
                    assert h==signature(d,p)
                    if i==p:
                        self.src[x]=p
                    elif not d and any(g<x and c[g] for g in self.owners.get(i,())):
                        del self.src[x]
                        continue
                    else:
                        assert self.src[x]==self.src[i]==p
                        assert x not in self.marks and i not in self.marks
                        self.marks[x]=i
                        self.owners.setdefault(i,[]).append(x)
            levels=[]
            for q,p in self.src.items():
                if q>=x or q in self.marks:continue
                if c[q]<channel(d,p,q,0):continue
                if self.marks.get(x)==q:continue
                g=next((g for g in self.owners.get(q,())if g<x and c[g]),None)
                if g is not None:
                    if c[q]==channel(d,p,q,1):
                        assert x not in self.t and not any(h for i,h in enumerate(c) if q<i and i!=g)
                        self.t[x]=g
                        self.groups.setdefault(g,[]).append(x)
                    else:
                        assert c[q]==channel(d,p,q,0),(x,q,g,y,c)
                levels.append((q,p,g))
            self.duties.append(levels)
            path=[]
            for t,g in self.t.items():
                if t==x or c[t]:
                    path.append(g)
                    if t<x:
                        p=self.src[g]
                        assert all(not h or h==w.extend((),r,0)for h in c[p+1:t+1]),(y,x,t,p,c)
            self.path.append(tuple(path))

@dataclass
class Cover:
    y: tuple
    d: int
    B: tuple
    f: tuple
    levels: tuple = ()

    def __post_init__(self):
        self.S=Y(self.y,self.d)
        assert len(self.f)==len(self.y)
        self.Jmem={};self.trace_mem={}

    @classmethod
    def make(cls,d,offset=None):
        return cls(raw(d,offset),d,start(d),tuple(range(6)))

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

    def D(self,p,x):return E(self.f[p],self.d,self.level(x)+2)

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
        if x in s.t:
            g=s.t[x]
            if i>s.src[g]:return (bare,)
            if not d and i==s.src[g]:return (self.K(p),bare)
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
            assert col[0]==(a,seal(x,p,self.d,self.level(g)+2)) and col[1][0]==a
            if g not in s.groups:
                assert self.J(g)==self.K(s.src[g]),(g,q,self.y,disp(self.B))
            else:
                Z=self.J(g)
                assert E(p,self.d,self.level(g)+1)<=Z<E(p,self.d,self.level(g)+2)
        for t,g in s.t.items():
            col=self.col(t)
            p=f[s.src[g]]; x=f[t]
            assert col==((f[g],bare),(p,seal(x,p,self.d,self.level(g)))),(t,g,col)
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
        z=Cover(y,d,new,f2,lvl)
        if c>=0 and n:
            z=Cover(y,d,z.cut(len(y)-1),f2,lvl)
        if audit:z.check(check)
        return z,typ


def sample(d,N=100,steps=45,seed=471,cert=10):
    rng=Random(seed+d)
    stats=Counter()
    for rep in range(N):
        z=Cover.make(d,rng.randint(1,d+3)).check(rep==0)
        hist=[]
        for k in range(steps):
            if not z.y:break
            n=rng.choice((0,0,0,0,1,1,2))
            if len(z.y)>23 or z.y[-1]>=2**30:n=0
            if len(z.y)>68:break
            if len(z.B)>60:break
            hist.append(n)
            try:
                z,kind=z.move(n,check=rep%cert==0)
            except Exception:
                print('FAILED',d,rep,hist,z.y,z.f,disp(z.B)[:700],flush=True)
                raise
            stats[kind]+=1
            stats['height']=max(stats['height'],max(map(len,z.S.path),default=0))
    return stats





def hand(d=1,n=1,opening=1,level=1,check=True,verbose=False):
    z=Cover.make(d)
    x0=len(z.y)
    stats=Counter()
    def take(i):
        nonlocal z
        old=z
        z,kind=z.move(i,check=check)
        if verbose:print(kind,i,old.y,'→',z.y,flush=True)
        stats[kind]+=1
    take(1)
    while len(z.y)>x0+1:take(0)
    t=x0-2
    while z.y[-1]>z.y[t]+1:
        width=len(z.y)
        take(1)
        while len(z.y)>width:take(0)
    assert w.bad_root(z.S.a[-1])==t
    take(n)
    take(0)
    assert len(z.S.groups[3])==n+1
    take(opening)
    assert len(z.S.groups[3])==n
    while len(z.y)>x0+2*n-1+level:take(0)
    if verbose:print('state',z.y,z.S.path,z.S.t,z.f,disp(z.B))
    take(1)
    return z,stats



def probe(d=1,N=100,seed=137):
    rng=Random(seed+d)
    tall=Counter()
    tips=[hand(d,i,j,k,False)[0] for i in (1,2) for j in (1,2) for k in (0,1,2)]
    for rep in range(N):
        z=rng.choice(tips)
        hist=[]
        for step in range(35):
            if not z.y or len(z.y)>71:break
            n=rng.choice([0,0,0,0,1,1,1,2])
            if len(z.y)>28 or z.y[-1]>2**27:n=0
            hist.append(n)
            try:z1,kind=z.move(n,check=rep%12==0)
            except Exception:
                print('fail',hist,z.y,z.f,disp(z.B)[:750]);raise
            if 'J' in kind:
                z1.check(True)
            tall[kind]+=1
            z=z1
            tall['depth']=max(tall['depth'],max(map(len,z.S.path),default=0))
    return tall


def landmarks(D=6):
    from experimental.strong_crown import crown
    from full.strong import standard
    for d in range(1,D+1):
        t=raw(d)
        h=t[3]-t[2]
        assert standard(t) and crown(t)==(1,d+3,h,h+1)+t[1:]
        assert w.cut(t,check=False)[-1]==1
        c=Cover.make(d).check(True)
        assert reachable(((), ((0,seal_physical(1,d+1)),)),bt.decode(c.B))
    return D


def seal_physical(x,n):return (((x,()),(x,())),)*n


if __name__=='__main__':
    import sys
    print(globals()[sys.argv[1]](*map(int,sys.argv[2:])))
