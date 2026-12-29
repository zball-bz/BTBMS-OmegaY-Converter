"""最后一组后的任意对角尾。原生支可在参数式上计算。"""
from __future__ import annotations
from dataclasses import dataclass
from experimental.fork_series import Series,Block,cn,w,one,B,gr,letter
from experimental.fork_rows_cover import word
from experimental.three import pay
from experimental.fork_prefix import at_bt,at_y


def level(q):
    """紧前主点的有效纯次数尾，不含第一枚 K。"""
    if q.r>q.h:return (q.r,)
    return ((q.h,) if q.h else ())+q.tail


def lead(base,upper):
    return tuple(i for i in base if i>=upper)


@dataclass(frozen=True)
class Tail:
    source:Series
    degrees:tuple[int,...]
    head:tuple[int,...]=()
    def __post_init__(self):
        if self.source.end or not self.source.blocks or not self.degrees:
            raise ValueError("需要至少一组及非空对角尾")
        cn._valid(self.head+(self.d+1,))
        cn._valid((self.d,)+self.degrees)

    @property
    def d(self):return self.source.d
    @property
    def last(self):return self.source.blocks[-1]

    def before_y(self):
        return at_y(self.source.table()[:-1],self.head)

    def table(self):
        t=self.before_y()
        p=len(t)-1
        r=t[-1]+tuple(one(p+i,k)for i,k in enumerate(self.degrees))
        return t+tuple(r[:x]for x in range(len(t),len(r)+1))

    def y(self):return w.decode(self.table())

    def group_fee(self,z):
        p=z-self.last.span(self.d)
        return pay(z,self.d,0,z+1,p)

    def form(self):
        f=self.source.form()[:-1]
        e=self.degrees[-1]
        slots=lead(level(self.last),self.degrees[0])+self.degrees[:-1]
        z=len(f)-1
        c=self.group_fee(z)+tuple((z,(k,()))for k in slots)+((z,letter(z+1,e)),)
        return at_bt(f+(c,),self.head)
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()

    def branch(self,n):
        k=self.degrees[-1]
        if not k or n<=0:raise ValueError("这里只对正末次取正支")
        return Tail(self.source,self.degrees[:-1]+(k-1,)*n,self.head)

    @classmethod
    def read_form(cls,f):
        if len(f)<3 or not f[1] or len(f[-1])<2:return None
        core=f[:-1]
        d=f[1][0][1][0]
        z=len(f)-2
        trial=f[:-1]+((f[-1][0],(z,letter(z+1,d+1))),)
        try:b=Series.read_form(trial)
        except ValueError:return None
        if b.end is not None or not b.blocks:return None
        v=f[-1]
        if any(p!=z for p,h in v):return None
        left=level(b.blocks[-1])
        seen=tuple(t for _,(t,g)in v[1:-1])
        i=0
        while i<min(len(left),len(seen)) and left[i]==seen[i]:i+=1
        t,g=v[-1][1]
        if t and not g:return None
        terms=seen[i:]+((t+1 if g else 0),)
        try:y=cls(b,terms)
        except ValueError:return None
        return y if y.form()==f else None

    @classmethod
    def read_table(cls,a,d):
        if len(a)<4 or d<0:return None
        p=max((i for i in range(len(a)-1) if a[i+1][i]==one(i,d+1)),default=-1)
        if p<0:return None
        x=next((j for j in range(p+1,len(a)-1)if a[j+1][j]and a[j+1][j][0][1]==j),None)
        if x is None:return None
        trial=a[:x+1]+(a[x]+(one(x,d+1),),)
        try:
            s=Series.read_table(trial,d)
            v=cls(s,tuple(w.degree(h)for h in a[-1][x:]))
        except ValueError:return None
        return v if v.table()==a else None

    @classmethod
    def parse(cls,text):
        base,s=text.split("@")
        head,sp,tail=base.partition("|")
        return cls(Series.parse(tail if sp else base),tuple(map(int,s.split(","))),
                   tuple(map(int,head.split(","))) if sp else ())
