"""若干个更高的孤立根叶，最后接一个共根三位词。见 isolated_three.md。"""
from __future__ import annotations

from dataclasses import dataclass
from full import grades as gr
from experimental.cnf_upper import _valid
from .three import Three,letter,read_form


def labels(ds,x=0):
    return tuple(((x,letter(i,e)),)for i,e in enumerate(ds,x+1))


def insert(f,ds):
    return ((),)+labels(ds)+gr._move(f[1:],lambda x:x+len(ds) if x else 0)


def read_head(f):
    head=[]
    for x,c in enumerate(f[1:],1):
        if len(c)!=1 or c[0][0]:break
        e=c[0][1][0]+1
        if c[0][1]!=letter(x,e):break
        head.append(e)
    return tuple(head)


@dataclass(frozen=True,order=True)
class Isolated:
    levels:tuple[int,...]
    local:Three
    def __post_init__(self):
        z=self.local
        _valid(self.levels)
        if not self.levels or self.levels[-1]<=z.a-2 or z.a<3 or not z.a+1<z.b<=z.top:
            raise ValueError("需要若干较高标叶，其后为共同祖先段三位词")
    def y(self):return (1,)+tuple(i+2 for i in self.levels)+self.local.y()[1:]
    def form(self):return insert(self.local.form(),self.levels)
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt() if bt else self.y()

    @classmethod
    def from_form(cls,f):
        if not f or f[0]:return None
        h=read_head(f)
        if not h or len(f)-len(h) not in (2,3):return None
        lower=((),)+gr._move(f[1+len(h):],lambda x:x-len(h) if x else 0)
        v=read_form(lower)
        if v is None:return None
        try:q=cls(h,v)
        except ValueError:return None
        return q if q.form()==f else None

    @classmethod
    def read(cls,bt,t):
        if len(t)<(3 if bt else 4):return None
        if bt:return cls.from_form(gr.encode(t,check=False))
        if t[0]!=1 or t[1]<=t[-2] or t[-2]+1>=t[-1]:return None
        try:q=cls(tuple(i-2 for i in t[1:-2]),Three(*t[-2:]))
        except ValueError:return None
        return q if q.y()==t else None

def terms(top=4,wide=2):
    for a in range(3,top+3):
        for b in range(a+2,Three(a,1).top+1):
            for j in range(1,wide+1):
                marks=(a,)*(j//2)+(a-1,)*(j-j//2)
                yield Isolated(marks,Three(a,b))

