"""在首个 E 后再插入任意深三裸和双裸的交替组。"""
from __future__ import annotations
from functools import lru_cache
from full import template_self as s, double_code as dc
from . import open_front as op, self_front as sf
from low.native_bt import _copy


Y1=op.FY+(13,)
B1=op.FB+(sf.bare(3,3),)


def border(bt):return B1 if bt else Y1


def after(bt,h):
    k=op.e(bt)
    return sf.start(bt)+h[len(k):]


def before(bt,h):
    return op.e(bt)+h[len(sf.start(bt)):]


class Front(s.Translator):
    def __init__(self,bt,*,check=True):
        super().__init__(bt,self.resolve,check=check)

    def resolve(self,bt,h):
        if h==border(bt):return border(not bt)
        if h<op.border(bt):return op.translate(h,bt)
        if h>border(bt):raise s.Missing(bt,h)
        def group(z):
            kin,children,v=z
            return (tuple(map(group,kin)),s.map_word(children,bt,self.head,self.move_small),
                    s.map_cnf(v,bt,self.move_small))
        g=sf.unpack(bt,after(bt,h))
        r=sf.build(not bt,tuple(map(group,g)))
        return before(not bt,r)

    @lru_cache(maxsize=32768)
    def head(self,h):
        if h<=op.border(self.bt):return op.translate(h,self.bt,check=self.check)
        if h>border(self.bt):raise s.Missing(self.bt,h)
        return super().head(h)


@lru_cache(maxsize=4)
def get(bt,check=True):return Front(bt,check=check)


def translate(z,bt=False,change=None,*,check=True):
    if z>border(bt):raise ValueError("超过指定字母段")
    if check:dc.least(bt,z)
    if z<=op.border(bt):return op.translate(z,bt,change,check=check)
    f=get(bt,check)
    if change is None:change=f.move_small
    out=s.map_word((z,),bt,lambda h:f.alphabet(h,change),change)[0]
    if check:dc.least(not bt,out)
    return out
