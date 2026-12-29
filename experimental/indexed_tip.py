"""逐行降低，也允许本号自付；登记上限严格低于前一整额。"""
from dataclasses import dataclass
from collections import Counter
from random import Random
from functools import cached_property
from itertools import pairwise
from experimental.positive_triangle import Triangle, gr, w, raw
from experimental.constant_path_cover import dict_rows, follows
from experimental.fan import K, L, opt, plus, prefix
from experimental.fan_drop import bill
from experimental.fan_cover import write,read
from full.embedding import bt_standard
if __package__:
    from .slice_tip import lower
else:
    from slice_tip import lower


def move_fee(W,c,d):
    return tuple((k,p+d if p>=c else p)for k,p in W)

@dataclass(frozen=True)
class Tag:
    h:tuple
    anchor:int
    first:tuple
    carry:int=0
    @property
    def deg(self):return w.degree(self.h)
    def moved(self,c,d):
        return Tag(w.moved(self.h,c,d),self.anchor+d if self.anchor>=c else self.anchor,move_fee(self.first,c,d),self.carry)


def amount(h,tags):
    if not h:return ()
    J=();E=();cost=0
    for u,d in w.pairs(h):
        t=tags[u]
        if w.root(t.h)==u and prefix(t.h)==J:
            cost=t.deg;E=t.first
        assert d<=cost and cost>=0,(h,tags)
        full=d==cost
        if not full:E+=K(cost-1,u)
        J=plus(J,u,d);cost=d
    return E+(L(cost)if full else opt(cost))


def quote(h,tags,c):
    u=w.degree(h);Z=amount(h,tags)
    return Z[:-1]+K(u-1,c)+opt(u-1)+L(tags[c].carry)if u else Z


@dataclass(frozen=True)
class Index:
    addr:tuple
    def __post_init__(self):
        hs=self.addr
        if not(len(hs)>=2 and all(hs)and all(x>y for x,y in pairwise(hs))):raise ValueError('非严格降')
        if not all(w.degree(h)>0 for h in hs[:-1])or w.degree(hs[-1])or w.root(hs[-1])==self.b:raise ValueError('末次或最后自付')
        if not all(all(c)for c in self.table()):raise ValueError('不递增')
        if any(t.h and w.root(t.h)==i and prefix(t.h)>hs[i-1] for i,t in enumerate(self.tags)if i):
            raise ValueError('直接相接')
    @property
    def b(self):return len(self.addr)-1
    @property
    def D(self):return w.degree(self.addr[0])
    @cached_property
    def tags(self):
        ts=[];look=raw.Lookup(self.table())
        for i,h in enumerate(self.addr):
            j=self.addr[i+1] if i<self.b else ()
            carry=w.degree(j) if j and w.root(j)==i+1 and prefix(j)==h else 0
            if i and w.root(h)==i:
                J=prefix(h)
                if not J or J>self.addr[i-1]:raise ValueError('直接相接')
                R=look.floor(i-1,J,True)
                W=amount(R,ts)
                if not all(d>=w.degree(h)for d,j in W):raise ValueError('校准')
                ts.append(Tag(h,i-1,W,carry))
            else:ts.append(Tag(h,-1,(),carry))
        return tuple(ts)
    def table(self):return lower(self.addr)+((plus((),0,0),)*(self.b+2),)
    def code(self,i):return quote(self.addr[i],self.tags,i)
    def form(self):
        return ((),)+tuple(bill(self.code(i),i,i+1)for i in range(self.b+1))+(((self.b+1,gr.BARE),),)
    def terms(self):
        y=w.decode(self.table());b=gr.decode(self.form())
        if not w.standard(y) or not bt_standard(b):raise ValueError('原生标准')
        return y,b
    def at(self,bt=False):return self.terms()[int(bt)]
    @classmethod
    def parse(cls,t,bt=False):
        t=tuple(t)
        if not bt:
            a=w.encode(t)
            if len(a)<4:raise ValueError('太短')
            v=cls(tuple(c[-1] for c in a[1:-1]))
        else:v=cls(reverse(gr.encode(t,check=False)))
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

def actual_words(hs):
    """所有非空可用旧头、可选的本位延长，最坏用显式有限域。"""
    i=len(hs);a=lower(hs)
    P=w.packed(w.decode(a)+(1,),False)[1][-1]
    if hasattr(P,'available'):
        yield from (h for h in P.available if h<hs[-1])
        return
    L0=raw.Lookup(a)
    def grow(h,start,maxdegree):
        for u in range(start,i+1):
            for d in range(maxdegree):
                j=plus(h,u,d)
                if not L0.available(i,j):continue
                if j<hs[-1]:yield j
                if d:yield from grow(j,u+1,d)
    yield from grow((),0,w.degree(hs[0])+1)


def reverse(f):
    if len(f)<4 or f[0] or not f[1] or not f[1][0][1][1]:raise ValueError('无首实字')
    b=len(f)-3
    D=f[1][0][1][0]+1
    h=plus((),0,D)
    hs=(h,);tags=(Tag(h,-1,()),)
    for i,c in enumerate(f[2:-1],1):
        W=()
        for p,(k,T)in c:
            if p!=i:raise ValueError('不是同父段')
            if not T:W+=L(k);continue
            if len(T)!=1 or len(T[0])!=2:raise ValueError('实字形状')
            u=T[0][1][0]
            if u==i:
                if i==b:raise ValueError('末行不应有本号')
                W+=L(k+1);break
            W+=K(k,u)
        look=raw.Lookup(lower(hs))
        hit=None
        for h in actual_words(hs):
            own=w.root(h)==i
            if (i==b)!=(w.degree(h)==0)or (i==b and own):continue
            if own:
                J=prefix(h)
                if not J or J>hs[-1]:continue
                R=look.floor(i-1,J,True)
                tag=Tag(h,i-1,amount(R,tags))
            else:tag=Tag(h,-1,())
            if amount(h,tags+(tag,))==W:
                if hit is not None:raise ValueError('价格不唯一')
                hit=tag
        if hit is None:raise ValueError('无相符的下一费用')
        tags+=(hit,);hs+=(hit.h,)
    return hs


def translate(t,bt=False):return Index.parse(t,bt).at(not bt)
@dataclass
class Cover:
    v:Index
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
                H=self.tags[i].h
                assert H and h<=H,(str(self.v),x,i,h,H)
                if h==H:
                    assert r==i,(str(self.v),x,i,r,H)
                    self.active[x]=i
                    assert max(c[i+1:],default=())<=self.tags[x].h<h
                if h[0][2]>=self.v.D and len(h)==2:assert c[h[0][1]]==h
    def price(self,h,x):
        if not h:return ()
        if x in self.active and w.peak(self.a[x])==h:
            W=quote(h,self.tags,self.active[x])
        else:W=amount(h,self.tags)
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
        m=self.tags[:-1]+tuple(t.moved(q,k*(x-q))for k in range(1,n+1)for t in self.tags[q:x])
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
    return Cover(v,a,f,tuple(range(len(f))),v.tags+(Tag((),-1,()),)*(n+1))


def exercise(v,st,rng,rounds=12):
    y,b=v.terms()
    assert translate(y)==b and translate(b,True)==y
    assert Triangle.from_y(y).form()==v.form()
    st['duals']+=1
    if any(i and w.root(h)==i for i,h in enumerate(v.addr)):st['self']+=1
    if any(t.carry for t in v.tags):st['attached']+=1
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
    return tuple(u for u in p.available if u<h[-1] and (w.root(u)<len(h) or (w.degree(u) and prefix(u)<=h[-1])))


def series(d=3,N=5):
    stack=[(plus((),0,i),)for i in range(1,d+1)]
    while stack:
        h=stack.pop()
        for u in followers(h):
            if not w.degree(u):yield Index(h+(u,))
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
        else:return Index(h+(rng.choice(zeros),))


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
