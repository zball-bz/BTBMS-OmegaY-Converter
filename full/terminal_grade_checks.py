"""穷举有界的有序表，逐编辑核对末列的最高强度及旧名位置。"""
from collections import Counter
from itertools import product

from low.static_norm import (
    check, change, latest, parents, rows, shortest, winner,
)

UNIT = ((),)
TWO = UNIT + UNIT
HEIGHTS = ((), (1,), (2,))


def prefix(levels):
    header = []
    for j in range(levels + 1):
        p = 2*j
        header.append(((p-2, ()), (p-2, ())) if p else ())
        header.append(((p, (20-j,)),))
    return tuple(header)


def options(j, levels):
    # 第一笔指宿主时只能用裸槽，旧名只在第二笔出现。
    owner = 2*levels
    first = [(owner, ()), *product(range(owner+2, j), HEIGHTS)]
    for p, h in first:
        yield ((p, h),)
        if not h:
            for q in range(0, owner, 2):
                yield ((p, h), (q, ()))
        for q, k in product(range(owner+2, p+1), HEIGHTS):
            if q < p or k <= h:
                yield ((p, h), (q, k))


def tables(g, levels, remaining):
    for col in options(len(g), levels):
        t = g + (col,)
        A = rows(t)
        if not check(A) or parents(A) != t:
            continue
        if A[-1][2*levels] != UNIT or any(A[-1][2*j] not in (UNIT, TWO)
                                         for j in range(levels)):
            continue
        yield A
        if remaining > 1:
            yield from tables(t, levels, remaining-1)


def tip(A, real):
    j, k = winner(A[-1])
    return min(j, real), k


def verify(width=4):
    counts = Counter()
    for levels in (1, 2):
        header = prefix(levels)
        real = len(header)
        for A in tables(header, levels, width):
            counts["tables"] += 1
            start = tip(A, real)
            for scan in (latest, shortest):
                B = A
                while gate := scan(B):
                    if gate[0] < real:
                        raise AssertionError(("虚根失败", A, gate))
                    tr = []
                    at_end = gate[3] == len(B)-1
                    B = change(B, gate, tr)
                    record = tr[0]
                    counts[record[1]] += 1
                    if "split" in record:
                        counts["split"] += 1
                    if at_end and "minimal" in record:
                        counts["minimal-at-end"] += 1
                    if not check(B) or tip(B, real) != start:
                        raise AssertionError((scan.__name__, A, B, gate, record))
    # 在末列进行分列修正，需要较长的可见后缀。
    h = prefix(2)
    tail = (
        ((4, ()),), ((6, ()),), ((7, (1,)),), ((8, ()), (7, ())),
        ((9, (2,)), (9, ())), ((9, (1,)), (9, ())), ((9, ()), (9, ())),
    )
    A = rows(h + tail)
    start = tip(A, len(h))
    gate = latest(A)
    tr = []
    B = change(A, gate, tr)
    if not (check(A) and check(B) and "split" in tr[0]
            and tr[0][4] == len(A)-1 and tip(B, len(h)) == start):
        raise AssertionError(("分列", A, B, tr))
    print(dict(counts), "另核对了末端分列")


if __name__ == "__main__":
    verify()
