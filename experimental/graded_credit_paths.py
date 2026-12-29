"""核对收入向根回溯、所有有效触界及其外层末路。"""

from collections import Counter
from dataclasses import dataclass

from full import double_code as dc
from full import template_self as ts
from low.native_bt import _word, show_bt

from . import graded_letters as g
from . import graded_letters_caps as c
from . import graded_letters_checks as src
from . import graded_support
from . import pulse_caps as pc
from .graded_credit_trace import compulsory, prepare


@dataclass
class Entry:
    u: int
    level: object
    row: tuple
    money: tuple
    endings: dict


def response(old, source, q, W):
    first = source
    while True:
        u = old[source]
        j = next((i for i, a in enumerate(u.money) if a > W), None)
        if j is None or u.row[j][0] < q:
            raise ValueError(("no route", q, first, W, source, u.row))
        if u.row[j][0] == q:
            return u, j
        source = u.row[j][0]


def routes(T, old, is_host, st):
    level = object()
    for col in T:
        z = len(old)
        r = c.data(col, z)
        prev = None
        end = {}
        cash = tuple(pc.weights(col, z))
        node = Entry(z, level, r, cash, end)
        for i, (q, f) in enumerate(r):
            assert q < z
            if i and prev == q:
                assert r[i - 1][1] >= f
            if i + 1 != len(r) and r[i + 1][0] == q:
                prev = q
                continue
            j = i
            while j > 0 and r[j - 1][0] == q:
                j -= 1
            now = end[q] = (cash[i], r[i + 1 :])
            direct = node
            while direct.row[0][0] != q:
                direct = old[direct.row[0][0]]
                assert direct.u > q
            if j:
                p = r[j - 1][0]
                W = cash[j - 1]
                assert p > q
                last, k = response(old, p, q, W)
                assert r[j:] <= last.row[k:], ("suffix", q, r, W, last.row)
                assert now <= last.endings[q], ("amount", q, r, W, last.row)
                st["routes"] += 1
                if p in is_host:
                    assert W == pc.SINGLE
                    st["host"] += 1
                elif W == pc.SINGLE:
                    st["single"] += 1
                if r[j:] == last.row[k:]:
                    st["ties"] += 1
            assert now <= direct.endings[q], ("direct", r, direct.row)
            if cash[i] > pc.BASE:
                assert direct.level is old[q].level
                if direct.level is not node.level:
                    st["nested"] += 1
                st["high"] += 1
            prev = q
        old += (node,)
        for _, h in col:
            if h:
                routes(h, old, is_host + (z,), st)


def verify_cut(A, x, s, stack, st):
    """核对的不止首次触界。逐个复查所有内价和本层的全部触界。"""
    d, v = c.split(s[-1])
    pure = d and not v
    low = pc.raise_grade(s[:-1], c.ref(x, d - 1)) if pure else s
    assert c.through(A, x, s, stack) == A
    st["tests"] += 1

    def walk(T, stack, types):
        count = 0
        base = len(stack)
        prev = 0
        for i, r in enumerate(T):
            z = base + i
            sub = stack + (c.read(r, z, stack),)
            active = False
            assert prev == 0 or compulsory(T, stack[:base], i - 1)
            for j, ((p, h), w) in enumerate(zip(r, pc.weights(r, z))):
                relevant = p >= x and types[p - x]
                m = 0
                if relevant:
                    if low <= w <= s:
                        assert w == low, ("nonminimal", s, w, r, x)
                        m += 1
                        st["hits"] += 1
                        if pure:
                            st["pure"] += 1
                    if w > s:
                        active = True
                if h and h[0] != ((z, ()),):
                    hits = walk(h, sub, types + [False])
                    if hits:
                        st["inner_hits"] += 1
                    m += hits
                if m:
                    assert j + 1 == len(r), ("nonfinal", s, x, r, j)
                    if i + 1 < len(T):
                        assert compulsory(T, stack[:base], i), (
                            "nonobligatory",
                            s,
                            x,
                            i,
                            T,
                        )
                        st["copied"] += 1
                    count += m
            prev = count
            types.append(active)
            stack = sub
        return count

    hits = walk(A, stack, [True])
    if hits:
        st["positive_tests"] += 1
    if hits > 1:
        st["multiple"] += 1


def allkeys(T, base):
    for i, r in enumerate(T):
        z = base + i
        for (_, h), w in zip(r, pc.weights(r, z)):
            if w > pc.BASE:
                yield w
                d, t = c.split(w[-1])
                if t and len(t[0]) >= 2:
                    yield pc.raise_grade(w[:-1], c.L(d + 1))
            if h:
                yield from allkeys(h, z + 1)


def candidates(T, base, i, stack, st):
    r = stack[-1]
    if not r:
        return
    x = base + i
    k = i + 1
    if k == len(T) or T[k][0][0] != x:
        return
    stop = k
    while stop < len(T) and T[stop][0][0] >= x:
        stop += 1
    for s in set(allkeys(T[k:stop], x + 1)):
        h = s[-1]
        if not c.earlier(h, x):
            continue
        if not any(
            h < p.gamma and s == pc.raise_grade(p.P, h) for p in r.marks
        ) and not (
            r.open and s == pc.raise_grade(r.grade, h) and s != c.pure_top(T, i, x, r)
        ):
            continue
        assert all(c.earlier(w, x) for w in s)
        end = pc._high(T, k, x, s, base)
        if end > k:
            verify_cut(T[k:end], x, s, stack, st)


def verify(T, stack, st):
    base = len(stack)
    for i, r in enumerate(T):
        z = base + i
        stack += (c.read(r, z, stack) if z else c.ROOT,)
        candidates(T, base, i, stack, st)
        for _, h in r:
            if h:
                verify(h, stack, st)


def check(b, st, size=300, strict=True):
    h = g._encode(b)
    if dc.tree(True, h).head != h or not ts.stable(True, h):
        return
    t = prepare(b)
    if size and len(tuple(_word(t))) > size:
        return
    routes(t, (), (), st)
    if strict:
        verify(t, (), st)
    st["cases"] += 1


def run(d=2, n=200, seed=3519, size=300, strict=1):
    from itertools import chain

    st = Counter()
    seen = set()
    for b in chain(src.corpus(d, n, seed), graded_support.cases(d, n, seed)):
        if b in seen or () in b[1:]:
            continue
        seen.add(b)
        try:
            check(b, st, size, strict)
        except Exception:
            print("FAIL", show_bt(b), flush=True)
            raise
    return dict(st)


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))
