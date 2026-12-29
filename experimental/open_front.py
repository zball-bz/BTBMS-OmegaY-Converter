"""闭高度以后第一个自返头，以及它之前的全部字母。"""
from __future__ import annotations
from functools import lru_cache
from full import double_code as dc, template_self as s, strong as st
from . import closed_front as closed

DZ=closed.rows.Y_THETA
DB=closed.rows.B_THETA
EY=DZ[:-1]+(17,)
EB=(DB[0],((1,(((2,()),(1,())),)),))
FY=EY+(8,)
FB=EB+(((1,()),)*3,)


def d(bt):return DB if bt else DZ
def e(bt):return EB if bt else EY
def border(bt):return FB if bt else FY


def resolve(bt,h):
    if h<d(bt):return closed.translate(h,bt)
    if h==border(bt):return border(not bt)
    raise s.Missing(bt,h)


class Front(s.Translator):
    def __init__(self,bt,*,check=True):
        super().__init__(bt,resolve,check=check)

    @lru_cache(maxsize=32768)
    def head(self,h):
        if h<d(self.bt):return closed.translate(h,self.bt,check=self.check)
        if h>border(self.bt):raise s.Missing(self.bt,h)
        return super().head(h)


@lru_cache(maxsize=4)
def get(bt,check=True):return Front(bt,check=check)


def translate(z,bt=False,change=None,*,check=True):
    """从 a 到 F 的闭字母段。"""
    if z>border(bt):raise ValueError("仅取首个自返头以前或该头本身")
    if check:dc.least(bt,z)
    if z<d(bt):return closed.translate(z,bt,change,check=check)
    f=get(bt,check)
    if change is None:change=f.move_small
    out=s.map_word((z,),bt,lambda h:f.alphabet(h,change),change)[0]
    if check:dc.least(not bt,out)
    return out
