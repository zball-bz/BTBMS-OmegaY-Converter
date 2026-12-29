"""直接树、右路幂和 Veblen 闭包的最优切口。见 direct_closure.md。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from full import blocks, interior, weak_y as wy, ordinal_y as oy
from full.embedding import bt_standard
from full.closed_fees import canonical
from full.cross import _first
from low.native_bt import bt_step
from . import direct_bounds as db, direct_interior as di, fan_epsilon as eps
from . import dclose_ops as op


@dataclass(frozen=True)
class Pair:
    y:tuple
    b:tuple

    def at(self,bt=False):return self.b if bt else self.y

    def add(self,c):
        return Pair(blocks.add_y(self.y,c.y,check=False),
                    blocks.add_bt(self.b,c.b,check=False))

    def phi(self,v):
        return Pair(op.phi(False,self.y,v.y),op.phi(True,self.b,v.b))

    def gamma(self):
        return Pair(op.next_gamma(False,self.y),op.next_gamma(True,self.b))


@dataclass(frozen=True)
class Between:
    lower:Pair
    upper:Pair
    exact:bool
    gap:tuple|None=None

    def apply(self,fn):
        a=fn(self.lower)
        return Between(a,a if self.exact else fn(self.upper),self.exact,self.gap)


ZERO=Pair((),())
ONE=Pair((1,),((),))


def hit(x):return Between(x,x,True)


def endpoint(g):
    return Pair(g.y(),g.bt())


def install(g,bt,x):
    if x==interior.high(bt,g):return x
    if bt:return interior.construct(True,g,x)
    clean=tuple(z for u in oy.components(x)for z in canonical(u))
    return g.yp(clean,raw=False)


def price(g,bt,x):
    # 先从实词读一份候选；任一检查失败可按同侧真支找首次覆盖。
    unit=()if bt else 1
    unit=(unit,)
    start=((),((0,()),))if bt else (1,2)
    try:
        z,_=interior.get(g,bt,x)
        if start<=z<x and (bt_standard if bt else wy.standard)(z):
            y=install(g,bt,z)
            if y<=x<install(g,bt,z+unit):return z,y==x
    except (ValueError,ArithmeticError,IndexError):
        pass
    step=bt_step if bt else wy.step
    u=interior.high(bt,g)
    while True:
        if u[-1:]==unit:
            u=u[:-1]
            q=install(g,bt,u)
            if q<=x:
                if not u<x:raise ArithmeticError("幂参数未严格下降")
                return u,q==x
        else:
            j=_first(lambda k: (w:=step(u,k))>=start and install(g,bt,w)>x)
            u=step(u,j)


def lift(g,a):
    b=endpoint(g)
    if a==b:return b
    return Pair(install(g,False,a.y),install(g,True,a.b))


def first(g,a,strict):
    """取最小的 φ_g 值，不低于 a。strict 表示要严格更大。"""
    t=op.floor(False,a.y,g.y)
    if t is None:return g.phi(ZERO)
    u=op.floor(True,a.b,g.b)
    if u is None:raise ArithmeticError("级别覆盖不一致")
    v=Pair(t,u)
    if not strict and g.phi(v)==a:return a
    return g.phi(v.add(ONE))


def vicinity(t,bt=False,*,check=True,anchors=()):
    """全域标准输入。非精确时，lower 为非达上确界，upper 为最小上项。"""
    x=tuple(t)
    if check and not (bt_standard if bt else wy.standard)(x):
        raise ValueError("输入须在完整标准域中")
    split=blocks.split_bt if bt else blocks.split_y

    def base_case(x):
        q=db.bounds(x,bt,check=False)
        u=Pair(q.above.y(),q.above.bt())
        if q.exact:return hit(u)
        g=di.Interior(q.above)
        cap=endpoint(g)
        if x==cap.at(bt):return hit(cap)
        if x>cap.at(bt):
            last=Pair(op.gamma_floor(False,cap.y),op.gamma_floor(True,cap.b))
            return Between(last.gamma(),u,False,(x,last,u))
        t,exact=price(g,bt,x)
        z=read(t)
        if not z.exact:
            if z.lower.at(bt)<(((),((0,()),))if bt else (1,2)):
                raise ArithmeticError("右路幂的下界过低")
            return z.apply(lambda a:lift(g,a))
        a=lift(g,z.lower)
        if exact:return hit(a)
        b=lift(g,z.lower.add(ONE))
        return Between(a.gamma(),b,False,(x,a,b))

    extra=tuple(sorted(set(anchors),key=lambda k:k.y))
    if check:
        prev=old=()
        for a in extra:
            if not (a.y>old and a.b>prev and wy.standard(a.y) and bt_standard(a.b)
                    and a.y and op.gamma_floor(True,a.b)==a.b
                    and op.gamma_floor(False,a.y)==a.y):
                raise ValueError("附加表须为严格保序的已知 Γ 点对")
            prev,old=a.b,a.y

    def gamma_case(x):
        before=after=None
        for a in extra:
            if x<a.at(bt):
                after=a;break
            if x==a.at(bt):return hit(a)
            before=a
        z=base_case(x)
        if z.exact:return z
        lo,hi=z.lower,z.upper
        if before and lo.at(bt)<=before.at(bt):lo=before.gamma()
        if after and after.at(bt)<hi.at(bt):hi=after
        return Between(lo,hi,False,z.gap)

    @lru_cache(maxsize=None)
    def read(x):
        if not x:return hit(ZERO)
        kids=split(x,check=False)
        if len(kids)>1:
            r=ZERO
            for s in kids:
                z=read(s)
                if not z.exact:return z.apply(r.add)
                r=r.add(z.lower)
            return hit(r)
        g,v=op.decode(bt,x)
        if g==x:return gamma_case(x)
        if not g<x or not v<x:raise ArithmeticError("Veblen 分解未下降")
        h=read(g)
        a=read(v)
        if h.exact:return a.apply(h.lower.phi)
        lo=first(h.lower,a.lower,a.exact)
        hi=first(h.upper,a.upper,a.exact)
        return Between(lo,hi,False,h.gap or a.gap)

    ans=read(x)
    if check:
        if ans.exact:
            if ans.lower.at(bt)!=x:raise ArithmeticError("恢复输入失败")
        elif not(ans.lower.at(bt)<=x<ans.upper.at(bt)):
            raise ArithmeticError("位置估计不含输入")
        for z in {ans.lower,ans.upper}:
            if not (bt_standard(z.b) and wy.standard(z.y)):
                raise ArithmeticError("所给端点未通过标准性")
    return ans


def translate(t,bt=False,*,check=True,anchors=()):
    t=tuple(t)
    info=vicinity(t,bt,check=check,anchors=anchors)
    if info.lower.at(bt)!=t:raise ValueError("输入在本类的两个已配端点之间")
    return info.lower.at(not bt)
