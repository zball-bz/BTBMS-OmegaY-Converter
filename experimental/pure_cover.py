"""把共同高点的一级用户及内部真实支付装入标点第二槽。"""
from __future__ import annotations
from dataclasses import dataclass
from random import Random
from collections import Counter
from full import grades as bt, weak_y as w
from full.embedding import bt_standard
from low.native_bt import show_bt, reachable
from experimental import cnf_upper as cn
from experimental import m_open as op

bare = bt.BARE
token = (0, ((((1,0),bare),),))


from experimental.pure_rows import Pure,tower,fee

def named(p,d):return (d,((((1,0),bare),((0,p),bare)),))

def E(p,d,j,P):return key(p+1,tower(p+1,p,d,j,P))

def disp(B):return show_bt(bt.decode(B))


def key(x,h):return bt.key(h,x)


def unkey(x,h):return h[0],bt._move(h[1],lambda a:x+a[1] if a[0] else a[1])


def add(w,h):
    while w and w[-1]<h:w=w[:-1]
    return w+(h,)


def signature(d,p):return w.extend((),p,d+1)


def channel(d,p,i,j):return signature(d,p) if j>d else w.extend(signature(d,p),i,j)


class Y:
    def __init__(self,y,d,depth=1,P=()):
        self.y=y;self.d=d;self.depth=depth
        a=self.a=w.encode(y,check=False)
        self.ps=tuple(map(cn.summary,a))
        self.P=P
        self.top=P+(d+1,)
        self.src={};self.marks={};self.owners={};self.high={}
        self.t={};self.groups={};self.roots=[];self.path=[];self.duties=[]
        for x,c in enumerate(a):
            if not any(c):r=x
            self.roots.append(r)
            for i,h in enumerate(c):
                if h and len(h)==2 and h[0][2]>d:
                    p=h[0][1]
                    if not self.last(p):continue
                    assert h==signature(d,p)
                    if i!=p:continue
                    chain=tuple(j for j,b in enumerate(c) if b==h)
                    assert len(chain)<=depth+1,(y,x,chain)
                    if len(chain)==depth+1:
                        q=chain[-1]
                        if not d and any(g<x and c[g]for g in self.owners.get(q,())):
                            continue
                        self.marks[x]=q
                        self.owners.setdefault(q,[]).append(x)
                    self.high[x]=chain
                    if len(chain)>=depth:self.src[x]=chain[depth-1]
            levels=[]
            for q,s in self.src.items():
                p=self.high[q][0]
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
                levels.append((q,s,g))
            self.duties.append(levels)
            path=[]
            for t,g in self.t.items():
                if t==x or c[t]:
                    path.append(g)
                    if t<x:
                        p=self.src[g]
                        assert all(not h or h==w.extend((),r,0)for h in c[p+1:t+1]),(y,x,t,p,c)
            self.path.append(tuple(path))

    def last(self,p):
        return self.ps[p]<self.top and cn.first_gap(self.ps[p],self.top)==len(self.P)

@dataclass
class Cover:
    y: tuple
    d: int
    B: tuple
    f: tuple
    levels: tuple = ()
    depth: int = 1
    P: tuple = ()

    def __post_init__(self):
        self.S=Y(self.y,self.d,self.depth,self.P)
        self.b=len(self.P)+1
        self.pre=tuple((k,())for k in self.P)
        assert len(self.f)==len(self.y)
        self.Jmem={};self.trace_mem={}

    def col(self,x):
        b=self.B;z=0
        for g in self.S.path[x]:
            at=self.f[g]
            b=b[at-z][self.b][1][1]
            z=at+1
        return b[self.f[x]-z]

    def trace(self,x):
        """列号按当前可见路径。进入标点时只保留前二槽。"""
        path=self.S.path[x]
        if path in self.trace_mem:return self.trace_mem[path]
        z=0;b=self.B;out=[]
        for g in path:
            at=self.f[g]
            out.extend(b[:at-z]);out.append(b[at-z][:self.b+1])
            b=b[at-z][self.b][1][1];z=at+1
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

    def D(self,p,x):return E(self.f[p],self.d,self.level(x)+2,self.P)

    def J(self,g):
        if g not in self.Jmem:
            self.Jmem[g]=key(self.f[g],self.col(g)[self.b][1])
        return self.Jmem[g]

    def charge(self,s,x,p,i):
        U=(self.K(p),)
        n=1
        for q,b,g in s.duties[x]:
            if b!=p or q>i:continue
            if g is not None:
                U=add(U,self.J(g));n=0
            if q<i and s.a[x][q]==channel(self.d,s.high[q][0],q,self.d):n+=1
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
        if not s.last(p):
            return tuple((j//2,()) if j%2==0 else named(self.f[v],j//2) for j,v in cn.price(h,s.ps,s.top))
        if x in s.t:
            g=s.t[x]
            if i>s.src[g]:return (bare,)
            if not d and i>=p and k==1 and len(h)==2:return self.pre+(self.K(s.src[g]),bare)
        if k<=d:return self.pre+(self.K(p),)+self.vector(h)
        assert k==d+1
        if len(h)>2:
            a=h[1][1]
            if a not in s.src:
                assert len(s.high[a])<self.depth
                return self.pre+(self.K(a),)+self.vector(h[1:])
            b=s.src[a]
            U,n=self.charge(s,x,b,a)
            return self.pre+U+((d,()),)*n+self.vector(h[1:])
        if x not in s.src:
            assert len(s.high[x])<self.depth
            return self.pre+((d+1,()),)
        b=s.src[x]
        if x in s.marks or x in s.owners:
            return self.pre+(self.D(b,x),)
        U,n=self.charge(s,x,b,x)
        return self.pre+U+((d,()),)*(n+1)

    def check(self,cert=False):
        f,s=self.f,self.S
        if self.levels:
            assert len(self.levels)==len(self.y)
            for x,p in s.src.items():
                for q,r in s.src.items():
                    if p==r and q<x and s.a[x][q]>=channel(self.d,s.high[q][0],q,0):
                        assert self.levels[q]==self.levels[x],(self.y,q,x,p,self.levels)
                for g in s.path[x]:
                    if s.src[g]==p:
                        assert self.levels[x]<self.levels[g],(self.y,x,g,self.levels)
        for g,q in self.S.marks.items():
            col=self.col(g)
            p=f[s.src[g]]; x=f[g];a=f[q]
            assert col[:self.b]==fee(a,self.P)+((a,tower(x,p,self.d,self.level(g)+2,self.P)),) and col[self.b][0]==a
            if g not in s.groups:
                assert self.J(g)==self.K(s.src[g]),(g,q,self.y,disp(self.B))
            else:
                Z=self.J(g)
                assert E(p,self.d,self.level(g)+1,self.P)<=Z<E(p,self.d,self.level(g)+2,self.P)
        for t,g in s.t.items():
            col=self.col(t)
            p=f[s.src[g]]; x=f[t]
            assert col==((f[g],bare),)+fee(p,self.P)+((p,tower(x,p,self.d,self.level(g),self.P)),),(t,g,col)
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
            a,b=forest[i][:self.b],forest[i][self.b]
            p,(d,v)=b
            seg=go(v,start+i+1,path[1:])
            return forest[:i]+(a+((p,(d,seg)),),)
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
            prev=self.col(g)[self.b][1][1][:f[x]-z-1]
            J=(d,prev) if prev else unkey(z,self.K(p))
            cut=self.col(g)[:self.b]+((q,J),)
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
            s2=Y(y,d,self.depth,self.P)
            X=f[x];a=f[c];gap=X-a
            f2=f[:x]+tuple(f[i]+j*gap for j in range(1,n+1)for i in range(c,x))
            if x in s.marks:
                cap=self.cut(x,self.col(x)[:self.b]+((a,bare),))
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
        z=Cover(y,d,new,f2,lvl,self.depth,self.P)
        if c>=0 and n:
            z=Cover(y,d,z.cut(len(y)-1),f2,lvl,self.depth,self.P)
        if audit:z.check(check)
        return z,typ




def branch(d,n,r,P):
 M=2*n+4
 full=P+(d+1,)
 def body(g,k):
    a=2*k+2;t=g+1
    part=(((g,op.bare),)+fee(s,P)+((s,tower(t,s,d,a,P)),),)
    if k:
        q=t+1;b=q+1
        part+=(fee(t,P)+((t,tower(q,s,d,a,P)),)*2,
               fee(q,P)+((q,tower(b,s,d,a,P)),(q,(d,body(b,k-1)))))
    return part
 m=(len(P)+1+r-1)//r
 off=r*m-len(P)-1
 s=r*m+r-1
 return ((),)+tuple(fee(i,full)if(i+1)%r else fee(i,P)+((i,tower(i+1,i,d,M+1,P)),)for i in range(s))+(
            fee(s,P)+((s,tower(s+1,s,d,M,P)),) + (((s-1,(d+1,())),)if r>1 else ()),
            fee(s+1,P)+((s+1,tower(s+2,s,d,M,P)),(s+1,(d,body(s+2,n))))),off

def cover(d,n,r,P=()):
 y=Pure(P+(d+1,),r).y_run(n,raw=True)
 B,o=branch(d,n,r,P)
 return Cover(y,d,B,(0,)+tuple(range(o+1,o+len(y))),(0,)*(len(P)+r+1)+tuple(i for i in reversed(range(n+1))for j in range(3)),r,P).check(True)
def sample(d,r,P,N=100,nmax=2,seed=711):
 rng=Random(seed+d+r*5)
 stats=Counter()
 cache={}
 for rep in range(N):
    m=rng.randint(0,nmax)
    if m not in cache:cache[m]=cover(d,m,r,P)
    c=cache[m]
    hist=[]
    for i in range(65):
        if not c.y:break
        n=rng.choice((0,0,0,0,1,1,2))
        if c.y[-1]>2**21 or len(c.y)>24:n=0
        if len(c.y)>55:break
        hist.append(n)
        try:c,typ=c.move(n,check=rep%100==0)
        except Exception:
            print('fail',d,r,m,hist,c.y,c.f,c.levels,op.disp(c.B)[:500],flush=True);raise
        stats[typ]+=1
        stats['depth']=max(stats['depth'],max(map(len,c.S.path),default=0))
 return stats

def endpoints():
    from itertools import product
    from full.normal_y import normalize
    from full.strong import standard
    from low.native_bt import bt_step
    stats=Counter()
    for P in ((),(2,),(3,2),(1,1),(2,2,1),(3,3,2)):
        for d,r in product(range(P[-1] if P else 3),range(1,4)):
            s=Pure(P+(d+1,),r)
            b=s.bt()
            assert bt_standard(b) and w.standard(s.y()) and standard(s.raw())
            assert s.y()==normalize(s.raw(),shortcuts=False)
            assert s==Pure.read(s.y(),False)==Pure.read(b,True)
            for n in range(3):
                assert s.bt_run(n)==bt_step(b,n)
                assert s.y_run(n)==w.step(s.y(),n)
                assert s.y_run(n,raw=True)==w.step(s.raw(),n,check=False)
                q=cover(d,n,r,P)
                assert reachable(b,bt.decode(q.B))
                stats['runs']+=1
            stats['pairs']+=1
    return stats

if __name__=="__main__":
    import sys
    if len(sys.argv)==1:print(endpoints())
    else:
        P=tuple(map(int,sys.argv[1].split(',')))
        print(sample(P[-1]-1,int(sys.argv[2]),P[:-1],*map(int,sys.argv[3:])))
