"""核验第二次数串在中间取根时的上界。"""
from dataclasses import dataclass
from collections import Counter
from random import Random
from experimental.fork_rows_cover import o,write
from full import raw_steps as raw
from full.embedding import bt_standard
from low.native_bt import reachable,show_bt
try:from .middle_relay import *
except ImportError:from middle_relay import *


class Chart:
    def __init__(self, q, a, pos):
        self.q = q
        self.pos = pos
        self.a = a
        self.ps = tuple(map(cn.summary, a))
        self.high = {}
        self.marks = {}
        self.gamma = {}
        d, r = q.d, q.copies
        for j, c in enumerate(a):
            assert self.ps[j] <= q.levels
            for p, h in enumerate(c):
                if h != one(p, d + 1) or not self.last(p):
                    continue
                chain = (p,) + tuple(i for i in range(p + 1, j) if c[i] == h)
                assert j not in self.high and len(chain) <= r + 1
                self.high[j] = chain
                if len(chain) == r + 1:
                    self.marks[j] = chain
            scan = {}
            for i, h in enumerate(c):
                if i not in self.marks:
                    continue
                chain = self.marks[i]
                p = chain[0]
                high = one(p, d + 1)
                if h < w.extend(high, i, 0):
                    continue
                assert len(h) == 3 and h[0] == high[0] and w.root(h) == i
                ds = scan.setdefault(chain, [])
                while ds and ds[-1] < w.degree(h):
                    ds.pop()
                ds.append(w.degree(h))
            for chain, ds in scan.items():
                assert tuple(ds) <= q.inner
                if self.marks.get(j) == chain:
                    assert tuple(ds) < q.inner
            if j in self.marks:
                self.gamma[j] = tuple(scan.get(self.marks[j], ()))

    def last(self, p):
        ps = self.ps[p]
        q = self.q
        return ps != q.levels and cn.first_gap(ps, q.levels) == q.p

    def price(self, x, i, h):
        if not h:
            return ()
        p, k = h[0][1:]
        q = self.q
        d = q.d

        def vec(h):
            return cn.price(h, ((),) * (h[0][1] + 1), (d,)) if d else ()

        def name(t):
            return ((2 * d + 1, t),)

        pre = cn.word(q.head)
        L = ((2 * d, 0),) if d else ()
        if not self.last(p):
            v = cn.price(h, self.ps, q.levels)
        elif k <= d:
            v = pre + name(p) + vec(h)
        elif len(h) == 2:
            if x in self.marks and i in self.marks[x][q.stop:]:
                v = pre + name(self.marks[x][-1]) + L + cn.word(q.inner)
            else:
                v = pre + ((2 * d + 2, 0),)
        else:
            g = h[1][1]
            assert self.high[g][0] == p
            if g in self.marks:
                v = (
                    pre
                    + name(self.marks[g][-1])
                    + L
                    + cn.price(h[1:], (self.gamma[g],) * (g + 1), q.inner)
                )
            else:
                v = pre + name(g) + vec(h[1:])
        return tuple(o.named(self.pos[p],k//2) if k%2 else (k//2,())for k,p in v)

@dataclass
class State:
    v:Middle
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
            W=max(ch.price(x,i,a[x][i])for i in range(c,x))
            assert W<ch.price(x,c,self.a[x][c])
            d=self.pos[-1]-self.pos[c]
            f=write(self.f,self.pos[c],W,n,cert)
            pos+=tuple(i+j*d for j in range(1,n+1)for i in self.pos[c:-1])
        else:f=self.f
        return State(v,a,f[:pos[-1]+1]if pos else (),pos)


def initial(v,n,cert=False):
    m=len(v.inner)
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
        d=rng.randrange(D+1)
        r=rng.randint(1,4)
        z=rng.randrange(r)
        P=tuple(sorted((rng.randint(d+1,d+2)for _ in range(rng.randrange(3))),reverse=True))
        J=tuple(sorted((rng.randrange(d+1)for _ in range(rng.randint(1,width))),reverse=True))
        v=Middle(P+(d+1,),r,J,z)
        assert w.standard(v.y()) and bt_standard(v.bt())
        assert identify(True,v.bt())==identify(False,v.y())==v
        for n in range(3):
            assert gr.decode(v.branch(n))==bt_step(v.bt(),n)
            y=initial(v,n,not n).check(out);out['starts']+=1
            for _ in range(14):
                if not y.a:break
                k=0 if len(y.a)>24 else rng.choice((0,0,1,2,1,3))
                try:y=y.step(k,not n and _<2).check(out)
                except:
                    print(v,n,_,k);raise
                out['steps']+=1
    return out

if __name__=='__main__':print(test())
