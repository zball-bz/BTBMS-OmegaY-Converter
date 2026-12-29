"""从完整初段中读出第一枚外名，或卸下一整段闭材料。见 closed_fees.md。"""
from __future__ import annotations

from functools import lru_cache

from experimental import v_static
from experimental.ledge_v_port import D, R
from full import graft_y, ordinal_y as oy, weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _copy


def check(d):
    if type(d) is not int or d<1:
        raise ValueError("这里的档号 d 必须为正整数")


def root(bt,d):
    check(d)
    return R(d) if bt else (1,d+3,d+4,2,d+5,d+8,d+10)


def after(bt,d):
    check(d)
    return v_static.bound(d) if bt else v_static.point(d)


def first(bt,d):
    check(d)
    return D(d,((),())) if bt else (1,d+3,d+4,2,d+5,d+8)


def orbit(bt,d,n):
    check(d)
    if type(n) is not int or n<0:
        raise ValueError("支号应为非负整数")
    if bt:
        b=first(True,d)
        for _ in range(n):b=D(d,b)
        return b
    return (1,d+3,d+4)+tuple(a+i*(d+7) for i in range(n+1) for a in (2,d+5,d+8))


def build_bt(d,b):
    check(d)
    if b>=root(True,d):
        raise ValueError("材料已到达第一外名")
    return D(d,b if any(b)else((),)+b)


@lru_cache(maxsize=8192)
def canonical(t):
    thin=oy.thin(t)
    if graft_y.thin_standard(thin):return thin
    return graft_y.thin_power(oy.log_omega(thin))


def build_y(d,y):
    check(d)
    if y>=root(False,d):
        raise ValueError("材料已到达第一外名")
    if not y:return (1,d+3)
    a=tuple(k+d+7 for z in oy.components(y) for k in canonical(z))
    return (1,d+3,d+4,2,d+5)+a


def build(bt,d,material):
    return (build_bt if bt else build_y)(d,tuple(material))


def from_bt(d,t):
    p,h=t[1][0]
    block=h[d:]
    if p or not block or block[0]!=((1,()),):
        raise ArithmeticError("首槽没有预期的闭材料")
    b=_copy(tuple(() if c==((1,()),)else c for c in block),d+2,-(d+2))
    if not any(b):b=b[:-1]
    return b


def from_y(d,t):
    if t<first(False,d):return ()
    u=d+8
    j=next((i for i in range(5,len(t))if t[i]<u),len(t))
    z=tuple(v-u+1 for v in t[5:j])
    if not oy.is_thin(z):raise ArithmeticError("闭高度下的材料应为薄森林")
    return normalize(z)


def floor(bt,d,t,*,validate=True):
    """仅用于已检查的标准 t，(1,d+3) ≤ t < 七位词或相应的 BT 半开区间。"""
    s=(from_bt if bt else from_y)(d,t)
    if not s<t or not s<root(bt,d):
        raise ArithmeticError("闭材料没有严格下降")
    b=build(bt,d,s)
    if validate:
        unit=() if bt else 1
        if not (bt_standard if bt else wy.standard)(s) or not b<=t<build(bt,d,s+(unit,)):
            raise ArithmeticError("没有命中所取的闭材料区间")
    return s,b==t


class Shared:
    """有一枚先付 K 的版本，见 experimental/shared_lower.md。"""

    @staticmethod
    def origin(d):
        if type(d) is not int or d<0:raise ValueError("共享行需要非负次数")
        a=d+3
        h=1+(d+2)*(d+3)*(d+7)//6
        m=d+5
        n=m+h
        u=n+h-2*d
        return (1,a,h),(2,m,n,u)

    @staticmethod
    def root(bt,d):
        if type(d) is not int or d<0:raise ValueError("共享行需要非负次数")
        if bt:
            z=R(d)
            return ((),z[-1]*2)
        left,right=Shared.origin(d)
        return left+(left[-1]+1,)+right+(right[-1]+2,)

    @staticmethod
    def first(bt,d):
        return Shared.orbit(bt,d,0)

    @staticmethod
    def orbit(bt,d,n):
        if type(d) is not int or d<0:raise ValueError("共享行需要非负次数")
        if type(n) is not int or n<0:raise ValueError("需要非负整数")
        if bt:
            z=((),)
            for _ in range(n+1):z=Shared.build(bt,d,z)
            return z
        left,right=Shared.origin(d)
        r=right[-1]-1
        return left+(left[-1]+1,)+tuple(v+i*r for i in range(n+1) for v in right)

    @staticmethod
    def build(bt,d,s):
        if s>=Shared.root(bt,d):raise ValueError("材料已到达第二枚外名")
        if bt:
            weak=D(d,s if any(s) else ((),)+s)
            return (),R(d)[-1]+weak[-1]
        left,right=Shared.origin(d)
        if not s:return left
        tail=tuple(v+right[-1]-1 for z in oy.components(s) for v in canonical(z))
        return left+(left[-1]+1,)+right[:-1]+tail

    @staticmethod
    def floor(bt,d,t,*,validate=True):
        if bt:
            s=from_bt(d,((),t[1][1:]))
        elif t<Shared.first(bt,d):
            s=()
        else:
            u=Shared.origin(d)[-1][-1]
            j=next((i for i in range(7,len(t))if t[i]<u),len(t))
            z=tuple(v-u+1 for v in t[7:j])
            if not oy.is_thin(z):raise ArithmeticError("共享行下的材料应为薄森林")
            s=normalize(z)
        if not s<t or not s<Shared.root(bt,d):
            raise ArithmeticError("共享行的闭材料没有严格下降")
        b=Shared.build(bt,d,s)
        if validate:
            u=() if bt else 1
            if not (bt_standard if bt else wy.standard)(s) or not b<=t<Shared.build(bt,d,s+(u,)):
                raise ArithmeticError("未命中共享行的闭材料区间")
        return s,b==t
