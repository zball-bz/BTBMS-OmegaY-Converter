"""ε 数的另一套标准词及根块算法。见 strong.md、template_caps.md。

全部下标从 0 起。Y 根置于实际位置 1，位置 0 不参加返回判据。
"""

from __future__ import annotations

from functools import lru_cache

from low.native_bt import _copy
from . import weak_y as wy, ordinal_y as oy
from .normal_y import _root, normalize
from .veblen_decode import _strong
from .cross import _first

BASE=(1,2)
BT_BASE=((),)
Y_U=BASE+(5,8,10)


def legal(r):
    return len(r)>=2 and r[:2]==BASE and all(type(n) is int and n>=4 for n in r[2:])


@lru_cache(maxsize=8192)
def standard(r):
    """相对标准，允许只有底的 (1,2)。"""
    if not legal(r):return False
    return _scan(r)


def _scan(r):
    if len(r)<4:return True
    table,P=wy.packed(r,False)
    a,m=1,2
    for j in range(3,len(r)):
        w=m-a
        bound=wy._copy(P,table,table[j-w],a,w)
        if table[j]==bound:continue
        if table[j][::-1]>bound[::-1]:return False
        a,m=_root(table,j),j
        if a<1:raise ArithmeticError('强词的返回根小于 1')
    return True


def descend(y):
    """输入为 ε 数。以标准种子的薄化为上盖。"""
    t=BASE+(y[1]+3,)
    while True:
        u=normalize(t)
        if u==y:return t
        if u<y:raise ArithmeticError('上盖未覆盖强词')
        if t[-1]==4:t=t[:-1]
        else:
            i=_first(lambda j,t=t: normalize(wy.step(t,j,check=False))>=y)
            t=wy.step(t,i,check=False)

@lru_cache(maxsize=16384)
def form(y, *, check=True):
    """标准 ε 数转相对标准强词，快捷读法未通过时自动从种子下降。"""
    if check and (not y or not wy.standard(y) or 1 in y[1:]):
        raise ValueError("需要标准 ε 数")
    v=oy.thin(y)
    if check and oy.log_omega(v)!=y:raise ValueError("输入不是 ε 数")
    t=_strong(v)
    if standard(t) and (not check or normalize(t)==y):return t
    t=descend(y)
    if not standard(t):raise ArithmeticError("强词未通过相对返回判据")
    return t


def roots_y(t):
    n=t[2] if len(t)>2 else 0
    for i in range(2,len(t)):
        if t[i]<=n:
            n=t[i]
            yield i


def roots_bt(t):
    for i in range(1,len(t)):
        if t[i][0][0]==0:yield i


def _slices(t,bt):
    cuts=tuple((roots_bt if bt else roots_y)(t))+(len(t),)
    for r,z in zip(cuts,cuts[1:]):
        yield r,_copy(t[r:z],1,1-r)if bt else t[r:z]


def pieces(t,*,bt=False):
    """BT 输入须为标准单根表，Y 输入须为相对标准强词。"""
    return tuple(x for _,x in _slices(t,bt))


def attach(t,d,*,bt=False):
    if bt:return t+_copy(d,1,len(t)-1)
    return t+d


def permits(prefix,d,*,bt=False):
    """已知某个不大的起点可接 d，只须比较最近的根块。"""
    if not d: return True
    seq=pieces(prefix,bt=bt)
    if not seq:raise ValueError("起点尚无根块")
    return seq[-1]>=d


def truncate(t,d,*,bt=False):
    """删去全部小于 d 的末块。只接受单根或相对标准强词。"""
    for r,v in _slices(t,bt):
        if v<d:return t[:r]
    return t


def floor_y(y,d,*,initial=Y_U):
    """d 为根块，在 initial 处已有标准实例。输入为标准 ε 数。"""
    if y<normalize(initial):return ()
    t=form(y,check=False)
    t=truncate(t,d)
    if t<=initial:return ()
    return normalize(t)


def floor_bt(b,d,*,initial):
    if b<initial:return ()
    b=truncate(b,d,bt=True)
    return b if b>initial else ()


def _internal(t, A, P):
    """只检查返回的两端都在根块内部的情形。"""
    for m in range(3,len(t)-1):
        for a in range(2,m):
            if A[m][:a]!=A[a]:continue
            for x in range(m+1,len(A)):
                f=x-m+a
                z=wy._copy(P,A,A[f],a,m-a)
                if z!=A[x]:
                    if z[::-1]<A[x][::-1]:return False
                    break
    return True


def _demand(A,P,m):
    """对控制根 1 的单次返回作逆投影。P 只用于目标位置的中间区。"""
    out=()
    columns,basis=wy.packed(BASE+(4,),False)
    source=list(columns[:2])
    fast=bool(P and not isinstance(P[0],wy.Profile))
    for j in range(m+1,len(A)):
        def test(n):
            c=wy._read(basis,n)
            return wy._copy(P,A,c,1,m-1)[::-1]
        dest=A[j][::-1]
        n=0
        if fast and not any(1<=p<m for h in A[j][m:] for p,d in wy.pairs(h)):
            old=A[j][:1]+tuple(wy.moved(h,m,1-m)for h in A[j][m:])
            try:
                exact=wy._save(basis,old,True)
                if exact>=4 and test(exact)==dest:n=exact
            except (ValueError,ArithmeticError):pass
        if not n:n=4+_first(lambda i:test(4+i)>=dest)
        out+=(n,)
        if test(n)!=dest:break
        if j+1<len(A):
            c=wy._read(basis,n)
            source.append(c)
            if fast:
                from .polynomial_y import Profile
                basis.append(Profile(source,BASE+out))
            else:basis.append(wy._profile(basis,c,n))
    return out


@lru_cache(maxsize=8192)
def demand_y(d):
    """单块 d 的最低词界；None 表示根块内部已经失败。"""
    t=BASE+d
    if not d or not legal(t) or any(x<=d[0] for x in d[1:]):
        raise ValueError("需要一个非空根块")
    A,P=wy.packed(t,False)
    if not _internal(t,A,P):return None
    return max(_demand(A,P,m)for m in range(2,len(t)))


def accepts(t,d):
    """t 为相对标准强词。只用词界及末块比较，不对完整拼接重新判断标准性。"""
    demand=demand_y(d)
    return (demand is not None and (t==BASE or permits(t,d)) and t[2:]+d>=demand)


def support_cut(d):
    """给出 S 的直接下界词。另要求 b(S)≥d，S 为底时省略末块检验。"""
    u=demand_y(d)
    if u is None:return None
    k=next(i for i in range(len(u)+1) if d>=u[i:])
    return BASE+u[:k]


def ceiling(t):
    """任意 (1,2,≥4,...) 词的最小相对标准上界。"""
    if not legal(t):raise ValueError('需要强词')
    if standard(t):return t
    # 第一个违反返回检验的位置 k。其最短标准上界不超过 k+1 位。
    for j in range(3,len(t)):
        if not standard(t[:j+1]):break
    for k in range(j-1,1,-1):
        large=t[:k]+(t[k]+1,)
        if standard(large):return large
    raise ArithmeticError('未能找出上界')


def least(d):
    z=support_cut(d)
    return None if z is None else ceiling(z)
