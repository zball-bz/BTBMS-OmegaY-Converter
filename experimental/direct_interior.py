"""任意无根单裸的直接树中把单裸 x 提高到 [x,0]。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import cached_property
from .direct_bounds import bounds,supremum,_limit,_edges,_tree
from .direct_switch import Switch
from .direct_words import Direct,read,wy,width,emit
from .strong_crown import crown,open_crown
from full import ordinal_y as oy
from full.embedding import bt_standard
from low.native_bt import _copy


def strong_base(direct):
    cols=[(),(wy.extend((),0,0),)]
    emit(cols,1,(0,),direct.rows)
    return wy.decode(tuple(cols))


def record_path(rows,x):
    p=1
    path=[]
    while rows:
        p+=width(rows[:-1])
        path.append((p,rows))
        if p==x:return path
        p+=1
        rows=rows[-1][1]
    raise ValueError("所给号码不在右路上")


@dataclass(frozen=True)
class Interior:
    upper:Direct

    def __post_init__(self):
        if not self.upper.rows or self.upper.rows[-1][0]==(0,):
            raise ValueError("需要没有根单裸的直接树")
        a=_edges(self.upper)
        if not a[-1][0]or a[-1][1]:raise ValueError("需要内点上的末零叶")
        if self.tree.rows[-1][0]==(0,):raise ValueError("到根的一裸查询已中断")

    @cached_property
    def cut(self):
        return _limit(self.upper)

    @cached_property
    def x(self):return self.cut.b[-1][0][0]

    @cached_property
    def tree(self):return read(self.cut.b[:-1],True)

    @property
    def p(self):return _edges(self.upper)[-1][0]

    @cached_property
    def reduced(self):return _tree(_edges(self.upper)[:-1])

    @cached_property
    def span(self):
        w,f=self.path[-1][1][-1]
        cols=[()]
        emit(cols,0,w,f)
        return len(cols)

    @property
    def q(self):return len(self.s)-self.span

    @cached_property
    def s(self):return strong_base(self.tree)

    def y(self,*,raw=False):
        if raw:
            a=self.s
            return a+(a[self.q]+2,)
        v=strong_base(self.reduced)
        q=len(v)-self.span
        return crown(v+(v[q]+2,))

    def bt(self):return self.cut.b[:-1]+(((self.x,()),(0,())),)

    @property
    def path(self):return record_path(self.tree.rows,self.x)

    def bp(self,exps,*,check=True):
        if any(a<b for a,b in zip(exps,exps[1:])):raise ValueError("参数应依次不增")
        A=self.tree.bt()
        x=self.x
        b=A[:x]
        for v in exps:
            p=len(b)
            b+=_copy(A[x:],x,p-x)
            b+=tuple(c or ((p,()),)for c in _copy(v,0,len(b)))
        if check and not bt_standard(b):raise ValueError("参数幂超过标准范围")
        return b

    def yp(self,u,*,raw=True):
        return Switch.yp(self,u,raw=raw)


def which(t,bt=False,*,check=True):
    t=tuple(t)
    if bt:
        if len(t)<3 or len(t[-1])!=2 or t[-1][0][1]or t[-1][1]!=(0,()):return None
        old=t[:-1]+(t[-1][:1],)
    else:
        if 2 not in t:return None
        try:
            y=open_crown(t,check=check)
            old=crown(y[:-1]+(y[-1]-1,))
        except (ValueError,IndexError):return None
    try:
        bracket=bounds(old,bt,check=check)
        if not bracket.cofinal:return None
        v=Interior(bracket.above)
        if v.cut.at(bt)!=old:return None
        if (v.bt()if bt else v.y())!=t:return None
        return v
    except (ValueError,IndexError):return None


def translate(t,bt=False):
    v=which(t,bt)
    if v is None:raise ValueError("不是无根单裸的直接树内部转向 0 的项")
    return v.y()if bt else v.bt()
