"""最后一枚直接地址次数为零。覆盖全部第四位及紧上端用到的多用户。"""
from __future__ import annotations
try:
    from . import direct_hot as hot,direct_seam as seam,direct_seam_wide as wide
    from . import direct_shadow_mix as a,direct_shadow_root as b
    from . import direct_pivot as c,direct_gate as d
except ImportError:
    import direct_hot as hot,direct_seam as seam,direct_seam_wide as wide
    import direct_shadow_mix as a,direct_shadow_root as b
    import direct_pivot as c,direct_gate as d
from dataclasses import dataclass
from math import comb
from random import Random
from collections import Counter
from functools import lru_cache
from full import grades as gr,raw_steps as raw,weak_y as w
from full.embedding import bt_standard
from low.native_bt import show_bt,bt_step
from experimental.fan import plus,K,L,bare

@lru_cache(maxsize=256)
def head(D):
    H=plus((),0,D);Q=plus((),1,0)
    return (), (H,), (H,Q)

def first(D):return comb(D+4,3)-D
def upper(D):return w.decode(head(D)+(head(D)[2]+(plus((),2,0),),))[-1]

def trim(f):
    out=[]
    for x,z in enumerate(f):
        t=[]
        for j,(p,h)in enumerate(z):
            if j and j+2==len(z) and z[j+1]==(p,bare) and z[j-1][1][0]>0 and not z[j-1][1][1] and h==(0,(((x,bare),(p,bare)),)):continue
            t.append((p,h))
        out.append(tuple(t))
    return tuple(out)

@dataclass(frozen=True)
class Fixed:
    base:object
    prefix=()
    t=0
    d=-1
    cap=L(0)
    p=1
    r=0
    def __getattr__(self,n):return getattr(self.base,n)
    @property
    def v(self):return self
    @property
    def levels(self):return self.D,0
    def table(self):
        return tuple(tuple(plus((),1,0)if h==plus((),1,1)else h for h in z)for z in self.base.table())
    def form(self):return trim(self.base.form())
    def bt(self):return gr.decode(self.form())
    def y(self):return w.decode(self.table())
    def btstep(self,n):return gr.step(self.form(),n)
    def branch(self,n):return raw.step(self.table(),n)
    def start(self,n):
        p=self.base
        if isinstance(p,b.Root):return b.anchor(self,n)
        if isinstance(p,d.Gate):return d.start_gate(self,n)
        if isinstance(p,c.Pivot):return c.start(self,n)
        if isinstance(p,a.Compact):return a.begin(self,n)
        if isinstance(p,wide.Wide):return wide.begin(self,n)
        if isinstance(p,seam.Line):return seam.start(self,n)
        if isinstance(p,hot.Hot):return hot.start(self,n)
        raise ValueError('未处理类型')

def kind(D,h,k,m=1):
    x=head(D);H=x[1][0];Q=x[2][1];J=plus(H,1,0)
    if h==H:return hot.Hot(D,1,-1,m)
    if h<J:return a.Compact(D,1,h,k,m)
    if h>H:raise ValueError('已经超过整价')
    j=h[1][2]if h[1][1]==1 else D
    return wide.mode(D,1,-1,m,(),j,w.degree(h)if w.root(h)==2 else None)

@dataclass(frozen=True)
class Entry:
    D:int
    last:int
    @property
    def a(self):return self.D+2
    @property
    def begin(self):return first(self.D)+1
    @property
    def end(self):return upper(self.D)
    def __post_init__(self):
        if not self.D>=1 or not self.begin<=self.last<=self.end:raise ValueError('第四位不在正出边段')
    def y(self):return (1,self.a,first(self.D),self.last)
    def column(self):return w.encode(self.y())[-1]
    def root(self):return w.bad_root(self.column())
    def get(self,m=1):
        D=self.D; p,q,g=self.column()
        H=head(D)[1][0];J=plus(H,1,0);Q=head(D)[2][1]
        if self.root()==0:
            if g<J:return b.Root(D,1,g,q,1,(),w.degree(p))
            return c.Pivot(D,1,g,q)
        if self.root()==1:
            if q==Q or g<J:return kind(D,g,q)
            return d.Gate(D,1,g,raw.Lookup(head(D)).floor(1,q,True))
        if self.last in (self.begin,self.end):raise ValueError('另有端点')
        h=raw.Lookup(head(D)).floor(2,g,True)
        return kind(D,h,Q,m)
    def form(self):
        G=((0,(self.D,())),(0,bare))
        if self.last==self.begin:return (),G,((1,bare),)
        if self.last==self.end:return (),G+((0,bare),)
        e=self.get()
        if self.root()!=2:return Fixed(e).form()
        if isinstance(e,a.Compact):return trim(e.limit.form())
        if isinstance(e,seam.Line):return trim(gr.encode(e.top()[1]))
        return trim(e.upper().form())
    def bt(self):return gr.decode(self.form())
    def issue(self,n):
        g=Fixed(self.get(n if self.root()==2 else 1))
        if self.root()==2 and g.y()!=w.step(self.y(),n):raise AssertionError((self,g,n,g.y(),w.step(self.y(),n)))
        return g

def to_bt(y):
    y=tuple(y);x=Entry(y[1]-2,y[-1])
    if x.y()!=y:raise ValueError('不在零次直接用户段')
    return x.bt()
def to_y(B):
    B=tuple(B);D=gr.encode(B,check=False)[1][0][1][0]
    l,h=first(D),upper(D)+1
    while l+1<h:
        m=(l+h)//2
        if Entry(D,m).bt()<=B:l=m
        else:h=m
    x=Entry(D,l)
    if x.bt()!=B:raise ValueError('不在零次直接用户段')
    return x.y()

def rows(d):
    for D in range(1,d+1):
        for c0 in range(first(D)+1,upper(D)+1):yield Entry(D,c0)

def tests(Dmax=3):
    st=Counter();last=()
    for x in rows(Dmax):
        try:
            y=x.y();a=x.bt()
            assert bt_standard(a)and w.standard(y)
            assert a>last
            last=a
            if x.D==1:
                from experimental.post_jump import predict
                assert a==predict(y)
            if x.last not in (x.begin,x.end):
                for n in (1,2,3) if x.root()==2 else (1,):
                    g=x.issue(n)
                    assert w.standard(g.y())and bt_standard(g.bt())
                    if x.root()==2:
                        assert bt_step(a,n-1)<=g.bt()<bt_step(a,n+3)
                        st['edges']+=1
                    else:assert g.y()==y and g.bt()==a
                    g.start(2).check(st)
            assert to_y(a)==y and to_bt(y)==a
            st['terms']+=1
        except:print(x,x.y(),show_bt(x.bt()),show_bt(last),x.column());raise
    return st
if __name__=='__main__':print(tests())

def moves(dmax=4,N=180,seed=212):
    st=Counter();rng=Random(seed)
    for _ in range(N):
        D=rng.randint(1,dmax);q0=Entry(D,rng.randint(first(D)+2,upper(D)-1))
        v=q0.issue(rng.randint(1,4));path=[]
        try:
            for n in range(3):
                z=v.start(n).check(st)
                for rep in range(2):
                    x=z;path=[]
                    for j in range(22):
                        if not x.a:break
                        m=0 if len(x.a)>20 or len(x.f)>130 else rng.choice((0,0,1,1,2,3))
                        path.append(m)
                        x=x.move(m,st);st['steps']+=1
                        if x.a:x.check(st)
            st['rows']+=1
        except:print(v,n,path,v.y(),show_bt(v.bt()),flush=True);raise
    return st
