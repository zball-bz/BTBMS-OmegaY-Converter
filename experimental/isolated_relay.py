"""在较高孤立根叶以后，给最后一个低根叶一串任意第二次数。"""
from __future__ import annotations
from dataclasses import dataclass
from full import grades as gr,weak_y as w
from . import isolated_three as it
from . import cnf_upper as cn
from .three import letter

@dataclass(frozen=True,order=True)
class Rows:
    levels:tuple[int,...]
    D:int
    inner:tuple[int,...]
    plus:bool=True

    def __post_init__(self):
        cn._valid(self.levels+(self.D,))
        cn._valid(self.inner)
        if not self.levels or self.levels[-1]<=self.D or not self.inner or self.inner[0]>=self.D:
            raise ValueError("需要非空的高标叶串、低一档的正次数和可用的第二次数串")
        if type(self.plus)is not bool or not self.plus and not self.inner[-1]:
            raise ValueError("负号须有正的末次")

    @property
    def d(self):return self.D-1
    def plain(self):
        h=w.extend((),0,self.D)
        top=(h,)+tuple(w.extend(h,i,e)for i,e in enumerate(self.inner,1))
        last=top if self.plus else (w.extend((),0,self.d),)+top[1:]
        return tuple(top[:i]for i in range(len(top)))+(last,)
    def y(self):
        v=w.decode(self.plain())
        return (1,)+tuple(i+2 for i in self.levels)+v[1:]

    def form(self):
        d=self.d
        x=len(self.levels)+1
        top=((0,(d,(((x,gr.BARE),(0,gr.BARE)),))),)+(((0,(d,())),)if d else ())
        h=self.inner if self.plus else self.inner[:-1]
        tail=tuple((0,(z,()))for z in h)
        last=gr.BARE if self.plus else letter(x,self.inner[-1])
        return ((),)+it.labels(self.levels)+(top+tail+((0,last),),)

    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()

    def lower(self,n):
        if self.plus or type(n)is not int or n<1:raise ValueError
        return Rows(self.levels,self.D,self.inner[:-1]+(self.inner[-1]-1,)*n)

    @classmethod
    def from_form(cls,f):
        if not f or f[0] or not f[-1]:return None
        marks=it.read_head(f)
        if not marks or len(f)!=len(marks)+2:return None
        d=f[-1][0][1][0]
        c=f[-1][1+bool(d):]
        if not c:return None
        plus=c[-1][1]==gr.BARE
        inner=tuple(h[0] for p,h in c[:-1])
        if not plus:inner+=(c[-1][1][0]+1,)
        try:q=cls(marks,d+1,inner,plus)
        except ValueError:return None
        return q if q.form()==f else None

    @classmethod
    def read(cls,bt,t):
        if len(t)<(3 if bt else 4):return None
        if bt:return cls.from_form(gr.encode(t,check=False))
        if t[0]!=1 or t[1]<4:return None
        end=2
        while end<len(t) and t[end]<=t[end-1]:end+=1
        if not 3<=end<len(t) or t[end-1]<3:return None
        pre=tuple(i-2 for i in t[1:end-1])
        D=t[end-1]-2
        if pre[-1]<=D:return None
        tail=w.encode(t,check=False)[-1]
        top=w.extend((),0,D)
        if not tail or not tail[0] or any(len(h)!=3 or h[:1]!=top[:1] for h in tail[end-1:]):return None
        try:q=cls(pre,D,tuple(w.degree(h)for h in tail[end-1:]),tail[0]==top)
        except ValueError:return None
        return q if q.y()==t else None

def examples(D=4,width=3):
    from itertools import combinations_with_replacement
    for n in range(1,D+1):
        for size in range(1,width+1):
            for v in combinations_with_replacement(range(n-1,-1,-1),size):
                for yes in (True,False):
                    if yes or v[-1]:yield Rows((n+2,n+1),n,v,yes)

