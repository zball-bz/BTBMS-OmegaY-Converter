"""变档及次串中间号的上界复验。"""
from dataclasses import dataclass
from collections import Counter
from random import Random
from low.native_bt import bt_step,show_bt
from full.embedding import bt_standard
from full import raw_steps as raw
from experimental import subrelay as sub, active_cover as ac
from experimental.fork_rows_cover import write,o
try:from .middle_active import *
except ImportError:from middle_active import *


class Chart(sub.Chart):
    def __init__(self,q,a,pos):
        y=a;offset=0
        self.q=q
        self.y=y
        d=q.d
        self.a=t=a
        self.ps=ps=tuple(map(cn.summary,t))
        self.fold=not q.head and bool(q.copies)
        self.start=[]
        self.weak=[]
        self.idx=[]
        self.high={}
        self.marks={}
        self.parents={}
        self.tab={}
        self.offset=offset
        x0=offset
        for j,c in enumerate(t):
            if not any(c):root=j
            self.start.append(root)
            self.weak.append(w.extend((),root,0))
            self.idx.append(x0)
            x0+=int(any(c)or not self.fold)
            for i,h in enumerate(c):
                if not h:continue
                p,k=h[0][1:]
                if not self.last(p):continue
                if k<=d:continue
                assert k==d+1 and ps[j]==q.levels or len(h)>=3
                if len(h)!=2:continue
                if i==p:
                    assert j not in self.high
                    chain=(p,)+tuple(i for i in range(p+1,j)if c[i]==h)
                    assert len(chain)<=q.copies+1
                    self.high[j]=chain
                    if len(chain)==q.copies+1:
                        assert all(z<self.weak[j] for z in c[chain[-1]+1:])
                        self.marks[j]=chain[-1]
                        self.parents.setdefault(chain[-1],[]).append(j)
        self.width=x0
        for j,c in enumerate(t):
            for i,h in enumerate(c):
                if i in self.marks and h:
                    assert h<=self.weak[i]
                if i in self.high and h:assert h<=w.extend((),self.high[i][0],d+1)
            if not q.copies:
                self._free(j,c)
            else:self._shared(j,c)

        self.idx=pos
        self.fold=False
        if not q.inner:return
        a = self.a
        self.paid = {}
        self.gamma = {}
        for j, c in enumerate(a):
            scan = {}
            for i, h in enumerate(c):
                if not h:
                    continue
                if i in self.paid:
                    v, U = self.paid[i]
                    assert h < U, ("rich-out", q, y, i, j, U, h)
                    if h >= w.extend(U, i, 0):
                        assert len(h) == len(U) + 1 and w.root(h) == i
                        ds = scan.setdefault(v, [])
                        e = w.degree(h)
                        while ds and ds[-1] < e:
                            ds.pop()
                        ds.append(e)
                if not self.live(i, j) or j in self.marks and self.marks[j] == i:
                    continue
                if q.copies:
                    if i not in self.high or len(self.high[i]) != q.copies:
                        continue
                    high = self.high[i]
                else:
                    if not self.last(i):
                        continue
                    high = None
                U = sub.gate(q, high, i)
                assert h <= U, ("rich-big", y, i, j, w.pairs(h), w.pairs(U))
                if h == U:
                    assert j not in self.paid
                    self.paid[j] = i, U
            for v, ds in scan.items():
                assert tuple(ds) <= q.inner, ("rich-sum", q, y, j, v, ds)
            if j in self.paid:
                v, U = self.paid[j]
                self.gamma[j] = tuple(scan.get(v, ()))
                assert self.gamma[j] < q.inner, ("rich-hig", q, y, j, v, self.gamma[j])
    def price(self,x,i,h):
        if not h:return ()
        p,k=h[0][1:]
        v=self.q
        if p==self.start[x] and not v.head:return (gr.key((0,(((1,gr.BARE),),)),1),)
        if k==v.d+1 and len(h)==2 and x in self.marks and i in self.high[x][v.stop:]:
            return tuple((k,())for k in v.head)+(o.named(self.idx[self.marks[x]],v.d),)
        z=super().price(x,i,h)if v.inner else ac.Chart.price(self,x,i,h)
        return tuple(o.named(g,W//2)if W%2 else(W//2,())for W,g in z)


@dataclass
class State:
    v:Joint
    a:tuple
    f:tuple
    pos:tuple
    def check(self,out):
        t=Chart(self.v,self.a,self.pos)
        assert len(self.a)==len(self.pos)
        assert not self.a or self.pos[-1]+1==len(self.f)
        assert all(i<j for i,j in zip(self.pos,self.pos[1:]))
        front=[]
        for x,c in enumerate(self.f):
            row=[]
            Q=()
            for p,h in c:
                Q=o.add(Q,gr.key(h,x))
                row.append((p,Q))
            front.append(row)
        for x,c in enumerate(self.a):
            for i,h in enumerate(c):
                if not h:continue
                P=t.price(x,i,h)
                z=self.pos[x]
                while z>self.pos[i]:
                    z=next((p for p,U in front[z] if U>=P),-1)
                assert z==self.pos[i],(self.v,x,i,h,P,z,self.pos,o.disp(self.f[:18]))
                out['fees']+=1
        return self

    def step(self,n,cert=False):
        v=self.v;x=len(self.a)-1
        ch=Chart(v,self.a,self.pos)
        c=w.bad_root(self.a[-1])
        a=raw.step(self.a,n)
        pos=self.pos[:-1]
        if n and c>=0:
            fresh=Chart(v,a,self.pos+tuple(0 for _ in range(len(a)-len(self.pos))))
            W=max(fresh.price(x,i,a[x][i])for i in range(c,x))
            if x in ch.marks:W+=((v.d,()),)*(n-1)
            assert W<ch.price(x,c,self.a[x][c])
            d=self.pos[-1]-self.pos[c]
            f=write(self.f,self.pos[c],W,n,cert)
            pos+=tuple(i+j*d for j in range(1,n+1)for i in self.pos[c:-1])
        else:f=self.f
        return State(v,a,f[:pos[-1]+1]if pos else (),pos)


def initial(v,n,cert=False):
    m=len(v.inner)+1
    s=v.stop
    T=v.span
    p=v.p
    M=(n+1)*(m+1)-1
    a=raw.step(v.table(),n)
    if not s:
        first=(p+T-1)//T
        b=first*T
        f=v.branch(M+first)
    elif not p:
        f=v.branch(M)
        b=0
    else:
        w0=s+(M+1)*T
        f=v.branch(M+1)[:w0+1]
        count=(p+w0-1)//w0
        b=count*w0
        price=tuple(gr.key(h,w0)for t,h in f[-1][:-1])
        f=write(f,0,price,count+1,cert)
    pos=tuple(range(b-p,b+s))
    for i in range(n+1):
        z=b+s+i*(m+1)*T
        pos+=tuple(range(z,z+T))+tuple(z+k*T for k in range(1,m+1))
    assert pos[-1]<len(f)
    f=f[:pos[-1]+1]
    if cert:
        assert bt_standard(gr.decode(f)) and gr.decode(f)<v.bt()
    return State(v,a,f,pos)


def test(N=150,seed=3735,D=3,width=4):
    rng=Random(seed);out=Counter()
    for t in range(N):
        d=rng.randint(1,D)
        r=rng.randint(1,4)
        z=rng.randrange(r)
        P=tuple(sorted((rng.randint(d+1,d+2)for _ in range(rng.randrange(3))),reverse=True))
        k=rng.randint(1,d)
        J=tuple(sorted((rng.randrange(k+1)for _ in range(rng.randint(0,width))),reverse=True)) if k<d else ()
        v=Joint(P+(d+1,),r,k,J,z)
        assert w.standard(v.y()) and bt_standard(v.bt())

        for n in range(2):
            assert gr.decode(v.branch(n))==bt_step(v.bt(),n)
            y=initial(v,n,not n).check(out);out['starts']+=1
            for _ in range(14):
                if not y.a:break
                k=0 if len(y.a)>16 else rng.choice((0,0,1,2,1,3))
                try:y=y.step(k,not n and _<2).check(out)
                except:
                    print(v,n,_,k);raise
                out['steps']+=1
    return out

if __name__=='__main__':print(test())
