"""第四位仍使用第一根，但末端的第三位置已有正出价。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import cached_property,lru_cache
from full import grades as gr,weak_y as w,raw_steps as raw
from full.lower_row import Tier
from full.four_words import Row
from .three import Three,B,letter,pay,locate_form
from .fan import L,K,opt,plus
from .fan_drop import bill,suffix
from .spine import Spine,Event,Block

def single(t):return w.extend((),0,t)

@lru_cache(maxsize=2048)
def band(a,b):
    """返回可接旧号的最大末值以及许可的最大末值。"""
    z=Three(a,b)
    if a<3 or not a+1<b<z.top:raise ValueError('不是待解的共同祖先行')
    h=z.table()
    R=h[-1]
    t=Tier(a,b)
    if t.i==a-2:
        end=w.moved(R[-1],1,1)
    else:end=max(R)
    top=w.decode(h+(R+(end,),),check=True)[-1]
    last=top if t.i==a-2 else w.decode(h+(R+(w.extend((),2,a-2),),),check=True)[-1]
    return top,last

def reprice(P,k):
    return tuple(z for z in P if z>=(k,-1))+L(k)

@dataclass(frozen=True,order=True)
class Paid:
    a:int
    b:int
    c:int

    def __post_init__(self):
        if type(self.c)is not int or not self.b+1<self.c<=self.maximum:
            raise ValueError("第四位须在紧邻点以后且不超过返回界")
    @cached_property
    def z(self):return Tier(self.a,self.b)
    @property
    def d(self):return self.a-3
    @property
    def D(self):return self.a-2
    @property
    def maximum(self):return band(self.a,self.b)[1]
    @property
    def ceiling(self):return band(self.a,self.b)[0]
    @property
    def direct(self):return self.c>self.ceiling
    def y(self):return 1,self.a,self.b,self.c
    @cached_property
    def tab(self):return w.encode(self.y(),check=False)
    @cached_property
    def lookup(self):return raw.Lookup(self.tab[:-1])
    @property
    def uid(self):return self.tab[-1][2]
    @cached_property
    def s(self):return w.bad_root(self.tab[-1])
    @cached_property
    def seam(self):
        a=self.tab[-1]
        return self.tab[self.s]+(self.lookup.floor(self.s,a[self.s],True),)+a[self.s+1:]
    @property
    def eta(self):return self.tab[2][1]
    @property
    def X(self):return max(self.tab[2])
    @property
    def mu(self):return self.seam[2]
    @property
    def selfpaid(self):return w.root(self.mu)==2
    @property
    def extension(self):return self.z.i==self.D and self.z.k<self.z.j and self.uid>self.eta
    @cached_property
    def mark(self):
        if self.selfpaid:
            return max(min(self.lookup.floor(i,self.mu),v) for i,v in enumerate(self.tab[2]))
        return None
    @cached_property
    def threshold(self):
        if self.z.phase=='+':return max(single(self.z.i-1),self.eta)
        return self.lookup.floor(1,self.eta,True)
    @property
    def active(self):
        """第三位负档一旦对第四位有正要求，就按实际第二号计价。"""
        return self.z.phase=='-'
    @property
    def folded(self):
        return not self.extension and not self.direct and (self.z.phase=='+' or self.active) and self.mu>self.threshold
    @property
    def cut(self):return not self.folded and not self.extension and not self.direct
    @property
    def fam(self):
        tag='direct' if self.direct else 'row' if self.extension else ('folded' if self.folded else 'visible')
        return tag,self.z.phase,self.s,self.selfpaid,self.active
    @property
    def base(self):return K(self.d,0)+(opt(self.z.j-1) if self.z.k<self.z.j else ())
    def price(self,h):
        """对 s 及更晚的非底接缝地址逐个收费。"""
        if not h:return ()
        z=self.z
        j=h[0][2]
        k=w.degree(h)
        if len(h)==2:return K(self.d,0)+opt(j)
        if w.root(h)==2:
            if h!=self.mu:raise ValueError('不是本次的末位地址')
            return reprice(self.price(self.mark),k)
        if self.active and j==z.j:return self.base+K(z.k-1,1)+opt(k)
        if j==z.j and z.t>=0:
            r=K(self.d,0)+opt(j-1)
            return r+(L(k)if k==z.t else K(z.t-1,1)+opt(k))
        return K(self.d,0)+K(j-1,1)+opt(k)
    @cached_property
    def origin(self):
        if self.active:
            q=self.z
            G=q.main(0,1) if q.j<self.D else bill(self.base+L(q.k),0,1)
            node=self.base+K(q.k-1,1)+opt(q.k-1)
            return (),G,bill(node+L(0),1,2)
        return (),self.z.main(0,1),self.z.row(0,1,2)
    def outer(self):
        v=self.z
        if self.direct:
            q=Block(v.h,(v.k,)if v.k<v.j else (),v.i)
            return Spine((Event(self.D,q),Event(w.degree(self.uid)))).form()
        a=w.degree(self.tab[-1][0]);t=w.degree(self.uid)
        if v.j<self.D:
            from .fork_rows import Row as Two
            return Two(self.d,v.j,(v.k,t),a).form()
        if a==self.d and t==0:
            from .crest_fork import Crest
            return Crest(self.d,(v.k,)).form()
        T=pay(0,self.d,self.d,1,0)+((0,(v.k,())),)
        if a==self.d:return (),T+((0,letter(1,t)),)
        return (),T+((0,(t,())),(0,B))
    @cached_property
    def f(self):
        if self.direct or self.extension:return self.outer()
        A=self.origin
        W=self.price(self.mu)
        if self.folded:
            p=int(self.active)
            T=A[-1][:-1]
            k=w.degree(self.mu)
            if self.s<2:
                T+=((p,(k,())),)
                if self.active and self.s==0 and w.degree(self.seam[0])>=self.z.j:
                    T+=((0,(w.degree(self.seam[0]),())),)
                T+=((self.s,B),)
            else:
                if T[-1]==(p,(k,())):T=T[:-1]
                T+=((p,letter(2,k+1)),)
            return A[:-1]+(T,)
        if self.s==2:
            k=0
            if self.selfpaid:
                k=w.degree(self.mu)+1
                while W[-1]==(k-1,-1):W=W[:-1]
            T=bill(W,2,3)+((2,letter(3,k)),)
        else:
            T=()
            prev=()
            for j in reversed(range(self.s,3)):
                code=self.price(self.seam[j])
                if code>prev:
                    T+=bill(suffix(prev,code),j,3)
                    prev=code
            T+=((self.s,B),)
        return A+(T,)
    def form(self):return self.f
    def bt(self):return gr.decode(self.f)
    def at(self,bt):return self.bt() if bt else self.y()
    @property
    def G(self):return gr.strength(self.f[1],1)
    @property
    def Z(self):return gr.strength(self.origin[2],2)
    @staticmethod
    def relocate(cap,p,g):
        return tuple((k,gr._move(h,lambda j:(0,p if j[1]==0 else g)if j[0]==0 else j))for k,h in cap)
    @classmethod
    def from_y(cls,t):
        if len(t)!=4 or t[0]!=1:return None
        try:return cls(*t[1:])
        except (ValueError,ArithmeticError):return None
    @classmethod
    def from_form(cls,f):
        if len(f) not in (2,3,4) or f[0] or not f[1]:return None
        d,h=f[1][0][1]
        if not h:return None
        a=d+3
        t=locate_form(f,a)[0]
        if t is None or not a+1<t.b<t.top:return None
        b=t.b
        lo=b+1
        if f<=Row(a,b,lo).form():return None
        hi=band(a,b)[1]+1
        while lo+1<hi:
            j=(lo+hi)//2
            if cls(a,b,j).f<=f:lo=j
            else:hi=j
        if lo==b+1:return None
        y=cls(a,b,lo)
        return y if y.f==f else None
    @classmethod
    def read(cls,bt,t):
        return cls.from_form(gr.encode(t,check=False)) if bt else cls.from_y(t)

