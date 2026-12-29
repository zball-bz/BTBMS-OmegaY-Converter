"""以前段的整笔对角价作为高孩子之间的共同出价。"""
from __future__ import annotations
from dataclasses import dataclass
from experimental.fork_prefix import at_y,at_bt,one,cn,w,gr,G,B
from experimental.fork_band import V


def pure(p,head):
    return tuple((p,(k,()))for k in head)

@dataclass(frozen=True,order=True)
class Early:
    levels:tuple[int,...]
    cut:int
    m:int
    r:int

    def __post_init__(self):
        cn._valid(self.levels)
        if (len(self.levels)<2 or not self.levels[-1]or any(type(s)is not int for s in (self.cut,self.m,self.r))
            or not 1<=self.cut<len(self.levels) or self.m<1 or not 0<=self.r<=self.d):
            raise ValueError("需要正对角串、非空早段、正次数 m 和 0≤r≤d")

    @property
    def d(self):return self.levels[-1]-1
    @property
    def head(self):return self.levels[:-1]
    @property
    def price(self):return one(self.cut-1,self.head[self.cut-1])
    @property
    def fee(self):return self.head[:self.cut]

    def table(self):
        h=tuple(one(p,k) for p,k in enumerate(self.head))
        k=len(h)
        base=h+(one(k,self.d+1),)+(self.price,)*self.m
        return tuple(base[:s]for s in range(len(base)))+(h+(one(k,self.r+1),)+(self.price,)*self.m,)

    def y(self):return w.decode(self.table())

    def rows(self,p):
        c=pure(p,self.head)+G(self.d,p)
        out=[c]
        for g in range(p+1,p+1+self.m):
            t=self.r if g==p+self.m else self.d
            out.append(pure(g,self.fee)+pure(p,self.head[self.cut:])+V(self.d,t,g+1,p)+((p,B),))
        return tuple(out)

    def form(self):return ((),)+self.rows(0)

    def bt(self):return gr.decode(self.form())

    def at(self,bt):return self.bt() if bt else self.y()

    def groups(self,n):
        f=[()]
        for i in range(n+1):
            c=self.rows(i*(self.m+1))
            f.extend(c[:-1])
            if i<n:f.append(c[-1][:-1])
        return tuple(f)

    @classmethod
    def read(cls,bt,t,levels):
        h=levels[:-1]
        if bt:
            if len(t)<3:return None
            f=gr.encode(t,check=False)
            if not f[2] or len(f[-1])<2:return None
            cut=sum(p==1 for p,_ in f[2])
            r=f[-1][-2][1][0]if not f[-1][-2][1][1]else 0
            try:z=cls(levels,cut,len(f)-2,r)
            except ValueError:return None
            return z if z.form()==f else None
        if len(t)<len(h)+3:return None
        a=w.encode(t,check=False)
        if len(a[-1][-1])!=2:return None
        cut=w.root(a[-1][-1])+1
        r=w.degree(a[-1][len(h)])-1
        try:z=cls(levels,cut,len(t)-len(h)-2,r)
        except ValueError:return None
        return z if z.table()==a else None

@dataclass(frozen=True)
class Edge:
    levels:tuple[int,...]

    def __post_init__(self):
        cn._valid(self.levels)
        if len(self.levels)<2 or not self.levels[-1]:raise ValueError("需要非空早段")

    @property
    def d(self):return self.levels[-1]-1
    @property
    def head(self):return self.levels[:-1]

    def table(self):
        return at_y(((),(one(0,self.d+1),),(one(0,0),one(0,0))),self.head)

    def y(self):return w.decode(self.table())

    def form(self):
        return ((),pure(0,self.head)+G(self.d,0),pure(1,self.head)+((1,B),))

    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt() if bt else self.y()
    def branch(self,n):return Early(self.levels,len(self.head),n,self.d)

def terms(D=2,m=3):
    for d in range(D+1):
        for head in [(d+1,),(d+3,),(d+2,d+1),(d+3,d+3,d+2)]:
            for u in range(1,len(head)+1):
                for k in range(1,m+1):
                    for r in range(d+1):
                        yield Early(head+(d+1,),u,k,r)
