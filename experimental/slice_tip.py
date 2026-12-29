"""各列最后一格最高，该地址只用以前的号，按实序严格降低。"""
from dataclasses import dataclass
from collections import Counter
from random import Random
from itertools import pairwise
from experimental.positive_triangle import Triangle,gr,w,raw
from experimental.constant_path_cover import dict_rows,follows
from experimental.fan import K,L,opt,plus
from experimental.fan_drop import bill
from experimental.fan_cover import write,read
from full.embedding import bt_standard

def lower(hs):
    A=[()]
    for i,h in enumerate(hs):
        lookup=raw.Lookup(A)
        if not lookup.available(i,h):
            raise ValueError("地址在本位不可用")
        A.append(tuple(min(c,lookup.floor(t,h))for t,c in enumerate(A[i]))+(h,))
    return tuple(A)

def plain(D,h):
    if not h:return ()
    B=()
    for p,d in w.pairs(h):
        assert d<D,(D,h,p,d)
        B+=K(D-1,p);D=d
    return B+opt(D)

def quote(D,h,i):
    d=w.degree(h)
    if not d:return plain(D,h)
    z=()if len(h)==2 and d==D else plain(D,h)[:-1]
    return z+K(d-1,i)+opt(d-1)+L(0)


@dataclass(frozen=True)
class Slice:
    addr:tuple
    def __post_init__(self):
        a=self.addr
        if len(a)<2 or not all(a)or not all(x>y for x,y in pairwise(a)):raise ValueError('各行没有降价')
        if w.degree(a[-1]) or any(not w.degree(x)for x in a[:-1]):raise ValueError('在末行降至零次')
        if any(w.root(x)>=i for i,x in enumerate(a)if i):raise ValueError('带自付')
        if not all(all(c)for c in self.table()):raise ValueError('要求递增')
    @property
    def b(self):return len(self.addr)-1
    @property
    def D(self):return w.degree(self.addr[0])
    def table(self):return lower(self.addr)+((plus((),0,0),)*(self.b+2),)
    def code(self,i):return quote(self.D,self.addr[i],i)
    def form(self):
        return ((),)+tuple(bill(self.code(i),i,i+1)for i in range(self.b+1))+(((self.b+1,gr.BARE),),)
    def terms(self):
        y=w.decode(self.table());b=gr.decode(self.form())
        if not w.standard(y)or not bt_standard(b):raise ValueError('标准性')
        return y,b
    def at(self,bt=False):return self.terms()[int(bt)]
    @classmethod
    def parse(cls,t,bt=False):
        t=tuple(t)
        if not bt:v=cls(tuple(wrd[-1]for wrd in w.encode(t)[1:-1]))
        else:
            f=gr.encode(t,check=False);D=f[1][0][1][0]+1
            hs=[plus((),0,D)]
            for i,c in enumerate(f[2:-1],1):
                Ls=[]
                for _,(d,T)in c:
                    if not T:break
                    if len(T[0])<2:raise ValueError('无实字')
                    Ls.append((T[0][1][0],d+1))
                h=()
                for (x,k),(_,j)in pairwise(Ls):h=plus(h,x,j)
                if i==len(f)-3:h=plus(h,Ls[-1][0],0)
                hs.append(h)
            v=cls(tuple(hs))
        if v.at(bt)!=t:raise ValueError('非本族')
        return v
    @classmethod
    def label(cls,s):
        a=[]
        for part in s.split('/'):
            h=()
            for bits in part.split('.'):
                i,j=map(int,bits.split(','));h=plus(h,i,j)
            a.append(h)
        return cls(tuple(a))
    def __str__(self):
        return '/'.join('.'.join(f"{i},{d}"for i,d in w.pairs(h))for h in self.addr)

def translate(t,bt=False):return Slice.parse(t,bt).at(not bt)

@dataclass
class Cover:
    v:Slice
    a:tuple
    f:tuple
    pos:tuple
    tags:tuple
    def chart(self):
        self.active={}
        for x,c in enumerate(self.a):
            if not x:continue
            r=w.bad_root(c)
            for i,h in enumerate(c):
                if not h:continue
                H=self.tags[i]
                assert H and h<=H,(str(self.v),x,i,h,H)
                if h==H:
                    assert r==i,(str(self.v),x,i,r,H)
                    self.active[x]=i
                    assert max(c[i+1:],default=())<=self.tags[x]<h
                if h[0][2]>=self.v.D:assert len(h)==2 and c[h[0][1]]==h
    def price(self,h,x):
        if not h:return ()
        if x in self.active and w.peak(self.a[x])==h:
            W=quote(self.v.D,h,self.active[x])
        else:W=plain(self.v.D,h)
        return read(W,self.pos)
    def check(self,st):
        self.chart()
        nodes=dict_rows(self.f)
        assert len(self.pos)==len(self.a)
        assert all(x<y for x,y in pairwise(self.pos))
        for x,c in enumerate(self.a):
            costs={}
            for j,h in enumerate(c):
                if not h:continue
                W=self.price(h,x);costs[h]=W
                assert follows(nodes,self.pos[x],self.pos[j],W),(self.v,x,j,h,W,self.pos,self.tags)
                st['bills']+=1
            vals=[costs[h]for h in sorted(costs)]
            assert all(a<b for a,b in pairwise(vals))
        st['table']+=1
    def move(self,n,st,cert=False):
        a=raw.step(self.a,n)
        x=len(self.a)-1
        q=w.bad_root(self.a[-1])
        if not n or q<0:
            pos=self.pos[:-1];return Cover(self.v,a,self.f[:pos[-1]+1]if pos else (),pos,self.tags[:-1])
        m=self.tags[:-1]+tuple(w.moved(t,q,k*(x-q))for k in range(1,n+1)for t in self.tags[q:x])
        self.chart();g=Cover(self.v,a,(),self.pos,tuple(m))
        g.chart()
        W=max(g.price(h,x)for h in a[x][q:])
        assert W<self.price(self.a[x][q],x),(self.v,q,a[x],W,self.price(self.a[x][q],x))
        z=self.pos[q]
        f=write(self.f,z,W,n,cert)
        pos=self.pos[:-1]+tuple(t+k*(self.pos[-1]-z) for k in range(1,n+1)for t in self.pos[q:-1])
        if x in self.active:st['active']+=1
        return Cover(self.v,a,f[:pos[-1]+1],pos,tuple(m))


def start(v,n):
    f=gr.step(v.form(),n)
    a=raw.step(v.table(),n)
    assert len(a)==len(f)
    return Cover(v,a,f,tuple(range(len(f))),v.addr+((),)*(n+1))


def exercise(v,st,rng,rounds=12):
    y,b=v.terms()
    assert translate(y)==b and translate(b,True)==y
    assert Triangle.from_y(y).form()==v.form()
    st['duals']+=1
    if max(map(w.root,v.addr)):st['early']+=1
    if max(map(len,v.addr))>3:st['nested']+=1
    for n in (0,1,2):
        C=start(v,n)
        for j in range(rounds+1):
            if not C.a:break
            C.check(st)
            t=0 if len(C.f)>150 or len(C.a)>25 else rng.choice((0,0,1,1,2,2,3))
            C=C.move(t,st,cert=j<1)


def followers(h):
    a=lower(h)
    p=w.packed(w.decode(a)+(1,),False)[1][-1]
    return tuple(u for u in p.available if u<h[-1] and w.root(u)<len(h))


def series(d=3,N=5):
    stack=[(plus((),0,i),)for i in range(1,d+1)]
    while stack:
        h=stack.pop()
        for u in followers(h):
            if not w.degree(u):yield Slice(h+(u,))
            elif len(h)+2<=N:stack.append(h+(u,))


def sample(rng,d=5,N=7):
    h=(plus((),0,rng.randint(1,d)),)
    cap=rng.randint(2,N)
    while True:
        choices=followers(h)
        positive=[u for u in choices if w.degree(u)>0]
        zeros=[u for u in choices if not w.degree(u)]
        if len(h)+1<cap and positive and rng.randrange(5):
            h+=(rng.choice(positive),)
        else:return Slice(h+(rng.choice(zeros),))


def run(d=3,N=5,steps=10,seed=590):
    st=Counter();rng=Random(seed)
    for v in series(d,N):
        try:exercise(v,st,rng,steps)
        except Exception:print(str(v),flush=True);raise
    return dict(st)


def stress(d=5,N=7,L=180,steps=14,seed=141):
    st=Counter();rng=Random(seed)
    for _ in range(L):
        v=sample(rng,d,N)
        try:exercise(v,st,rng,steps)
        except Exception:print(str(v),flush=True);raise
    return dict(st)


if __name__=='__main__':
    import sys
    print(dict(run=run,stress=stress)[sys.argv[1]](*map(int,sys.argv[2:])))
