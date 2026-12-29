"""直接对角后反复挂入弱项的标准读法与取参数。与 direct_power 的秩证明合用。"""
from __future__ import annotations

from functools import lru_cache

from experimental import cnf_upper as cn, direct_power as dp, fan_epsilon as eps
from full import blocks, weak_y as wy, ordinal_y as oy
from full.closed_fees import canonical
from full.normal_y import normalize
from full.embedding import bt_standard
from low.native_bt import _copy


def high(bt,v):
    if bt:
        return cn.left(v)+(((1,()),(0,())),)
    a=cn.y_diagonal(v)
    s=dp.seed(v)
    return a+(a[-1]+1,)+s[1:]+(s[-1]+2,)


def make_y(v,t):
    q=cn.y_diagonal(v)
    if not any(i>1 for i in t):return q[:-1]+(q[-1],)*len(t)
    if t==(1,2):return q+(q[-1]+1,)
    s=dp.seed(v)
    return q+(q[-1]+1,)+s[1:-1]+tuple(i+s[-1]-1 for c in oy.components(t)for i in canonical(c))


def make_bt(v,t):
    return dp.bpower(v,(eps.log_bt(c,check=False)for c in blocks.split_bt(t,check=False)),check=False)


def build(bt,v,t):
    t=tuple(t)
    if not t or t>=high(bt,v):raise ValueError("需要小于对角换父项的正下标")
    return (make_bt if bt else make_y)(v,t)


def _y(v,t):
    a=cn.y_diagonal(v)
    if t<a+(a[-1]+1,):
        i=len(a)-1
        while i<len(t) and t[i]==a[-1]:i+=1
        return (1,)*(i-len(a)+1)
    s=dp.seed(v)
    mid=a+(a[-1]+1,)+s[1:]+(s[-1]+1,s[-1])
    if t<mid:return (1,2)
    i=len(mid)-3
    j=next((j for j in range(i,len(t))if t[j]<s[-1]),len(t))
    z=tuple(x-s[-1]+1 for x in t[i:j])
    if not oy.is_thin(z):raise ArithmeticError(("对角参数不是薄森林",v,t,z))
    return normalize(z)


def _b(v,t):
    i=1
    units=[]
    while i<len(t)and t[i]==dp.terminal(v,0,i):
        j=next((j for j in range(i+1,len(t)) if not t[j] or t[j][0][0]==0),len(t))
        piece=_copy(tuple(()if col==((i,()),)else col for col in t[i+1:j]),0,-i-1)
        units.append(eps.exp_bt(piece,check=False))
        i=j
    return blocks.pack_bt(units)


@lru_cache(maxsize=4096)
def floor(bt,v,t):
    """仅供 v 正首、D(v) ≤ t < high(v) 的本侧标准输入调用。"""
    a=(_b if bt else _y)(v,t)
    if not a or not a<t:raise ArithmeticError(("对角幂参数应严格下降",v,t,a))
    same=build(bt,v,a)
    next_=build(bt,v,a+((),) if bt else a+(1,))
    if not same<=t<next_:raise ArithmeticError(("对角幂区间未命中",v,t,a,same,next_))
    return a,t==same
