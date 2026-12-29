"""从原生取支独立检验严格递增候选。半整数偏移的返回值放大 2 倍。"""

from __future__ import annotations

from collections import Counter
from random import Random

from .positive_checks import entries, sample
from .positive_triangle import Triangle, bt_standard, gr, raw, w


def offset(f, v, n):
    """j 给出 B[j]=V 或 B[j]<V<B[j+1]，分别返回 2(j−n) 和 2(j−n)+1。"""
    if v >= f or v < gr.step(f, 0):
        raise ValueError("该支不在零支至母项的半开段中")
    lo, hi = 0, n + 1
    while gr.step(f, hi) <= v:
        lo, hi = hi, 2 * hi
    while hi > lo + 1:
        i = (hi + lo) // 2
        if gr.step(f, i) <= v:
            lo = i
        else:
            hi = i
    return 2 * (lo - n) + int(gr.step(f, lo) != v)


def insert(f, v):
    """从一次 BT 操作中插入完整的第一份。v 可有额外后缀。"""
    pre = f[:-1]
    u = f[-1][:-1]
    r, (d, t) = f[-1][-1]
    x = len(pre)
    if v[:x] != pre:
        raise ValueError("已读取的外列并非公共前缀")
    if t:
        if t != (((x, gr.BARE),),) or v[x][: len(u)] != u:
            raise ValueError("不具备单裸宿主的重复形式")
        return pre + (u + ((r, (d, ())),) + v[x][len(u) :],) + v[x + 1 :]
    if d:
        raise ValueError("末笔纯正次为另一类原生步")
    m = x - r
    rem = gr.rest(f[r], r, u, x)
    return pre + (u + gr._copy((rem,), r, m)[0],) + gr._copy(v[r + 1 :], r, m)


def check(y, indices=(2, 3), *, native=False):
    """独立计算两边的真支。特殊尾增加一的母项不在这一核验域。"""
    q = Triangle.from_y(y)
    if q.tip:
        return None
    if not indices:
        raise ValueError("至少指定一个正支号")
    first = None
    f = q.form()
    if native:
        assert bt_standard(gr.decode(f))
    former, old, status = None, -1, []
    for n in indices:
        if n < 2 or n <= old:
            raise ValueError("支号需严格递增且至少为 2")
        a = raw.step(q.a, n)
        assert all(all(c) for c in a)
        v = Triangle(a).form()
        if native:
            assert bt_standard(gr.decode(v))
            assert w.encode(w.step(y, n)) == a
        e = offset(f, v, n)
        if former is not None:
            assert former < v and e == first, (y, old, n, first, e)
            for _ in range(old, n):
                former = insert(f, former)
            status.append(v == former)
        else:
            first = e
        former, old = v, n
    return first, tuple(status)


def audit(words, indices=(2, 3), native=False):
    stats = Counter()
    for y in words:
        stats["total"] += 1
        t = check(y, indices, native=native)
        if t is None:
            stats["tip"] += 1
            continue
        e, flags = t
        stats["eligible"] += 1
        stats["offset × 2", e] += 1
        stats["single" if all(flags) else "other"] += 1
    return stats


def enum(a=3, length=5, cap=0, native=0, *indices):
    return audit(entries((1, a), length, cap), indices or (2, 3), native)


def random(a=3, length=12, count=100, seed=724, *indices):
    rng = Random(seed)
    words = dict.fromkeys(
        y for _ in range(count) for y in sample(rng, a, length, rng.randrange(4))
    )
    return audit(words, indices or (2, 3))


if __name__ == "__main__":
    import sys

    op, *args = sys.argv[1:]
    print({"enum": enum, "random": random}[op](*map(int, args)))
