"""任意合法 weak magma ω-Y 词的原生秩标准化。

依据 Phyrion1343 的地址、投影、分列和末孩子定理。这里实现带保护的
最短周期策略。短列按原生整数值作二分搜索，免去逐个倒推地址的分支。
"""

from __future__ import annotations

from dataclasses import dataclass

from . import weak_y as wy


@dataclass(frozen=True)
class Change:
    """列号从零起，cut 是投影落点，split 是额外分列的 (根, 末列)。"""

    root: int
    control: int
    excess: int
    cut: int
    keep_from: int
    split: tuple[int, int] | None
    spacer: bool
    after: tuple[int, ...]
    folded: bool = False


def _root(A,m):
    return next(a for a in range(m-1,-1,-1) if A[m][:a]==A[a])


def _latest(A, P, initial):
    """寻找靠右的局部越界。必须另外检查从短侧升一式的可达性。"""
    def upstream(f, m):
        if f==m:
            return True
        probe=f
        for j in range(f+1,m+1):
            a=_root(A,probe)
            forecast=wy._copy(P,A,A[j-probe+a],a,probe-a)
            if A[j]==forecast:
                if j==m:
                    return False
            elif A[j][::-1]<forecast[::-1]:
                probe=j
            else:
                return False
        return True

    for m in range(len(A)-2,initial[1],-1):
        a=_root(A,m)
        w=m-a
        for j in range(m+1,len(A)):
            predicted=wy._copy(P,A,A[j-w],a,w)
            if predicted!=A[j]:
                if A[j][::-1]>predicted[::-1]:
                    f=a+1+(j-a-1)%w
                    if upstream(f,m):
                        return (a,m,j)
                break
    return initial


def _virtual(nums,A,P):
    """只收回最后一整份虚拟副本。"""
    x=len(A)-1
    m=wy.bad_root(A[-1])
    if m<1 or x-m>m:
        return None
    w=x-m
    a=m-w
    if _root(A,m)!=a:
        return None
    G=wy._read(P[:m],nums[m]+1)
    if wy._copy(P,A,G,a,w)!=A[x]:
        return None
    if all(wy._copy(P,A,A[j-w],a,w)==A[j] for j in range(m+1,x)):
        return a,m,x
    return None

def _failure(A, P):
    """先找最早失败，再在该处取最小周期。"""
    if len(A) < 3:
        return None

    def bad_at(m):
        return next(a for a in range(m - 1, -1, -1) if A[m][:a] == A[a])

    def expected(i, a, m):
        return wy._copy(P, A, A[i - m + a], a, m - a)

    a, m = 0, 1
    for x in range(2, len(A)):
        bound = expected(x, a, m)
        if bound == A[x]:
            continue
        if A[x][::-1] < bound[::-1]:
            a, m = bad_at(x), x
            continue
        # 逐一检查可能比当前控制更短的返回。
        best = (m - a, m, a)
        for t in range(1, x):
            r = bad_at(t)
            if (t - r, -t) >= (best[0], -best[1]):
                continue
            if A[x][::-1] > expected(x, r, t)[::-1] and all(
                expected(i, r, t) == A[i] for i in range(t + 1, x)
            ):
                best = (t - r, t, r)
        return best[2], best[1], x
    return None


def _bottom(c):
    return next((i for i in range(len(c) - 1, -1, -1) if c[i]), -1)


def _through(A, p, threshold):
    """最后一棵超过门槛的直接孩子子树的末位。None 表示无穷门槛。"""
    if threshold is None:
        return -1
    k = next(
        (
            i
            for i in range(len(A) - 1, p, -1)
            if A[i][p] > threshold and _bottom(A[i]) == p
        ),
        -1,
    )
    if k < 0:
        return -1
    root = k
    while k + 1 < len(A) and A[k + 1][root]:
        k += 1
    return k


def _append(A, begin, prefix):
    """独立后段，所跳过的各列不被它使用。"""
    d = len(prefix) - begin
    result = list(prefix)
    for c in A[begin:]:
        older = c[: min(begin, len(prefix))] + ((),) * max(d, 0)
        private = tuple(wy.moved(h, begin, d) for h in c[begin:])
        result.append(older + private)
    return tuple(result)


def _restrict(A, P, i, h):
    return tuple(min(a, P[j].floor(h)) for j, a in enumerate(A[i]))


def _raise_last(A):
    nums = wy.decode(A)
    return wy.encode(nums[:-1] + (nums[-1] + 1,), check=False)[-1]


def _split_block(A, P, p, s, l):
    """在 p 后插一列，强孩子归入新根。除末点外全用精确搬移。"""
    B = list(A[: p + 1])
    B.append(A[p] + (s,))
    for i in range(p + 1, l):
        B.append(wy._copy(P, B, A[i], p, 1))

    k = wy.peak(A[l])
    q = wy.root(k)
    if (
        wy.bad_root(A[l]) == p
        and k <= s
        and wy.degree(k) == 0
        and _through(A, q, k) > l
    ):
        rest = tuple(wy.moved(h, p, 1) for h in A[l][p + 1 :])
        end = _restrict(A, P, p, k) + (k, k) + rest
    else:
        prev, _ = wy._seam(A[: l + 1], P)
        end = _raise_last(tuple(B) + (wy._copy(P, B, prev, p, 1),))
    B.append(end)
    return _append(A, l + 1, tuple(B))


def _project(nums, A, P, a, v, x):
    """数值是同一前缀所有合法末列的连续编号。移位保序，取最小上界。"""
    delta = v - a
    f = x - delta
    old = P[:f]

    def grow(i):
        return wy._copy(P, A, wy._read(old, i), a, delta)

    def covers(i):
        return grow(i)[::-1] >= A[x][::-1]

    low = nums[f]
    high = low + 1
    while not covers(high):
        low, high = high, high * 2
    while high > low + 1:
        mid = (high + low) // 2
        if covers(mid):
            high = mid
        else:
            low = mid
    U = wy._read(old, high)
    return U, grow(high - 1)


def _rewrite(nums, A, P, a, m, x, *, protect=True):
    width = m - a
    v = a + ((x - a - 1) // width) * width
    f = x - v + a
    H = A[m][a]
    if not H:
        return _append(A, v, A[:a]), f, v, None, False

    b = x
    while _bottom(A[b]) > a:
        b = _bottom(A[b])
    assert _bottom(A[b]) == a
    follows = x + 1 < len(A) and bool(A[x + 1][b])
    U, grown_previous = _project(nums, A, P, a, v, x)
    F = A[:f] + (U,)
    smaller = wy._read(P[:x], nums[x] - 1)
    inside = smaller != grown_previous
    k = wy.peak(U)
    q = wy.root(k)
    h = wy.peak(wy._read(P[:m], nums[m] + 1))
    g = wy.root(h)
    line = wy.bad_root(U) == a and k < h
    before = line and A[x][v] < k
    edge = line and inside and smaller[v] < k <= A[x][v]

    mask = h
    if a == g and wy.degree(h) > 0:
        mask = h[:-2] + (wy.END,) if len(h) > 2 else None
    e1 = _through(A, a, mask)
    e2 = _through(A, g, h) if g < a and wy.degree(h) == 0 else -1
    eq = _through(A, q, k) if line and wy.degree(k) == 0 else -1

    keep = follows or (inside and not (edge and eq > x))
    t = b if keep else x + 1
    if eq >= t and (before or (edge and keep and not follows and e1 <= x)):
        p, s, l = q, k, eq
    elif e2 >= t and any(c[a] >= h for c in A[t:]):
        p, s, l = g, h, e2
    else:
        p, s, l = a, mask, e1
    if l < t:
        return _append(A, t, F), f, t, None, False
    spacer = protect and p < q <= a and _through(A, q, k) >= x
    if spacer:
        F += (_restrict(A, P, a, H) + (H,) + ((),) * (len(F) - a - 1),)
    return _append(_split_block(A, P, p, s, l), p + 1, F), f, t, (p, l), spacer


def normalize(word, *, trace=None, shortcuts=True):
    """不设步数上限。可选 trace 为接收每次改写 Change 记录的函数。"""
    nums = tuple(word)
    budget=2048+64*len(nums) if shortcuts else 0
    while True:
        A, P = wy.packed(nums, False)
        site = _failure(A, P)
        if site is None:
            return nums
        speed=budget>0
        if speed:
            budget-=1
            virtual=_virtual(nums,A,P)
            if virtual is not None:
                a,m,x=virtual
                nums=nums[:m]+(nums[m]+1,)
                if trace is not None:
                    trace(Change(a,m,x,m,x+1,None,False,nums,True))
                continue
            site=_latest(A,P,site)
        after, f, t, split, spacer = _rewrite(nums, A, P, *site,protect=not speed)
        updated = wy.decode(after)
        if updated[:f] != nums[:f] or updated[f] <= nums[f]:
            raise ArithmeticError("投影落点未严格升高")
        if trace is not None:
            trace(Change(*site, f, t, split, spacer, updated))
        nums = updated
