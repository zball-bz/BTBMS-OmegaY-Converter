"""分档字母算法的独立复核。见 graded_letters.md 的实验边界。"""

from collections import Counter
from itertools import combinations_with_replacement
from random import Random
from time import perf_counter

from full import double_code as dc, template_self as ts, weak_y as w
from full.embedding import bt_standard
from low.native_bt import _prefix, _word, bt_step, parse_bt, show_bt
from . import graded_letters as a, graded_letters_caps as cap
from . import m_scale, positive_triangle as tri, ridge, stack_fee, v_pair

K = cap.K
I = cap.I


def L(z, k):
    return K(z, z) * k


def examples():
    cases = [
        "(0)(1^(2,2)(2,1),1^(2))(2^(3,2))",
        "(0)(1^(2,2))(2,2,2)(1^(4,1),1,1)(4^(5,1),4,1)",
        "(0)(1^(2,2)(2),1)(2^(3,1))(3)",
        "(0)(1^(2,2)(2),1^(2,1),1,1)",
        "(0)(1^(2,2)(2,2)(2))(1^(3,3)(3,3))(3^(4,4)(4,3^(6,3^(7,3))))",
        "(0)(1^(2,2)(2,2)(2,2),1^(2,2)(2,2)(2),1,1)(2^(3,2),2,1)(1^(4,4)(4,4))",
        "(0)(1^(2,2)(2,2),1^(2,2)(2,1))(2^(3,1^(4,4)(4,1),1^(4,4)(4),1^(4,1)),2)",
        "(0)(1^(2,2)(2,1),1^(2,2)(2,1))(2^(3,1))(3^(4,1^(5,1),1,1),3)",
    ]
    for txt in cases:
        b = parse_bt(txt)
        y = a.invert(b)
        assert a.predict(y) == b
    assert a.invert(parse_bt(cases[0])) == (
        1,
        4,
        5,
        2,
        6,
        9,
        17,
        13,
        5,
        16,
        26,
        61,
        54,
        82,
        93,
    )
    for h in [
        (4, 10, 33, 31, 106, 181, 192),
        (4, 10, 15, 27),
        (4, 10, 15, 28),
        (4, 10, 33, 53),
        (4, 10, 33, 55),
        (4, 11, 41, 67),
        (4, 11, 41, 70),
        (4, 11, 15, 24, 47, 110),
        (4, 10, 14, 24, 30, 9, 25, 39, 82, 105),
        (4, 11, 52, 407, 4598, 68649, 137299, 106024, 106025),
    ]:
        t = a.translate(h)
        assert a.translate(t, True) == h
    for y in [
        (1, 4, 10, 21, 37),
        (1, 4, 10, 22, 39),
        (1, 4, 10, 22, 40),
        (1, 4, 19, 106, 680),
        (1, 4, 18, 90, 494, 2936, 18624, 18625),
        (1, 3, 9, 24, 57),
    ]:
        b = a.predict(y)
        assert a.invert(b) == y and tri.Triangle.from_y(y).bt() == b
    return True


def families(d):
    yield ridge.pair(d)
    yield m_scale.standard(d), m_scale.mark(d)
    for k in range(1, d + 1):
        yield v_pair.point(d, k), v_pair.bound(d, k)
    for k in range(d + 1):
        z = stack_fee.StackFee(d, k)
        yield z.y(), z.bt()


def anchors(n=5):
    count = 0
    for d in range(n + 1):
        for y, b in families(d):
            assert a.predict(y) == b and a.invert(b) == y, (d, y, b)
            count += 1
    return count


def order(pairs):
    keys = sorted(pairs)
    for u, v in zip(keys, keys[1:]):
        assert pairs[u] < pairs[v], (u, v, pairs[u], pairs[v])


def actual(n=5, second=4, third=3, limit=100):
    """M 的实际支、二级支和三级支。仅对第三级应用实际原子数界。"""
    c = Counter()
    for d in range(n + 1):
        M = bt_step(a.B_TOP, d)
        seq = [M]
        for i in range(second + 1):
            b = bt_step(M, i)
            seq.append(b)
            for j in range(third + 1):
                t = bt_step(b, j)
                if len(tuple(_word(t))) <= limit:
                    seq.append(t)
        known = {}
        for v in seq:
            if v in known:
                continue
            y = a.invert(v)
            assert a.predict(y) == v
            known[v] = y
            c["ok"] += 1
            c["maxY"] = max(c["maxY"], len(y))
        order(known)
        print("d", d, c, flush=True)
    return c


def positive(first=4, depth=2):
    """按原始数字的上界枚举正三角，在未降帽的字母上逐笔对照。"""

    def grow(y, n):
        if not n:
            return
        for j in range(y[-1] + 1, tri.maximum(y) + 1):
            yield y + (j,)
            yield from grow(y + (j,), n - 1)

    c = Counter()
    for y in grow((1, first), depth):
        b = tri.Triangle.from_y(y).bt()
        h = dc.encode(False, ts.open_crown(y, check=False), check=False)[0]
        g = a.yread(h)
        raw = a._decode(a.bwrite(tuple(a.get(False).tree(t, 0) for t in g)))
        assert cap.inflate(b) == raw and cap.deflate(raw) == b, y
        assert a.ywrite(g) == h, y
        c["ok"] += 1
        if not c["ok"] % 5000:
            print(c, flush=True)
    return c


def maximum(h):
    """相对头内部的全部返回预报给出的下一位上限。"""
    A, P = w.packed((1, 2) + h + (1,), False)
    n = len(A) - 1
    best = None
    for m in range(3, n):
        for i in range(2, m):
            if A[m][:i] != A[i]:
                continue
            if any(
                A[k] != w._copy(P, A, A[k - m + i], i, m - i) for k in range(m + 1, n)
            ):
                continue
            value = w._save(P, w._copy(P, A, A[n - m + i], i, m - i))
            best = value if best is None else min(best, value)
    return best


def candidates(h, d):
    if d:
        top = maximum(h)
        if top is None:
            top = 2 * h[-1] + 1
        for i in range(8, top + 1):
            v = h + (i,)
            yield v
            yield from candidates(v, d - 1)


def headers(first=10, depth=2):
    c = Counter()
    seen = set()
    pairs = {}
    for h in candidates((4, first), depth):
        c["all"] += 1
        if not ts.stable(False, h):
            continue
        v = ts.rename(
            False,
            h,
            {q: ts.epsilon(False, j) for j, q in enumerate(ts.leaves(False, h))},
        )
        if v in seen:
            continue
        seen.add(v)
        x = a.translate(v)
        assert a.translate(x, True) == v
        if not ts.leaves(False, h):
            pairs[h] = x
            c["ordered"] += 1
        c["ok"] += 1
        if not c["ok"] % 2000:
            print(c, flush=True)
    order(pairs)
    return c


def fee(r, z, p, d, m=2):
    f = r.randrange(15)
    if f < 3:
        return ()
    k = r.choice((0, d, r.randrange(d + 1)))
    w = L(z, k)
    if f < 7:
        return w
    if f <= 8:
        return w + I(z) * r.randint(1, 3)
    u = r.choice((p, 0, r.randrange(p + 1)))
    if f <= 11 or m == 0:
        return w + K(z, u)
    # tail with external second payer, one or more optional interior fees
    a = z + k + 1
    opts = sorted(
        [fee(r, a, u, d, m - 1) for _ in range(r.randint(1, 3))], reverse=True
    )
    return w + (((z, ()),) + tuple((u, h) for h in opts),)


def lead(r, d):
    k = r.choice((d, r.randrange(d + 1)))
    u = r.choice(
        (
            L(1, d + 1),
            L(1, d) + I(1),
            L(1, d) + K(1, 0),
            L(1, d) + K(1, 0),
            L(1, d) + I(1) * r.randint(1, 3),
        )
    )
    yield u
    for i in range(r.randrange(4)):
        h = r.choice((fee(r, 1, 0, d), L(1, k), L(1, d) + K(1, 0), L(1, k) + I(1), ()))
        if h <= u:
            yield h
            u = h


def upper(d):
    return ((), ((0, L(1, d + 1) + I(1)),))


def lower(d):
    return ((), ((0, L(1, d) + I(1)),))


def corpus(d, n, seed):
    r = Random(seed)
    lo = lower(d)
    hi = upper(d)
    for it in range(n):
        for _ in range(24):
            fees = tuple(lead(r, d))
            b = ((), tuple((0, h) for h in fees))
            if lo <= b < hi and bt_standard(b):
                break
        else:
            continue
        yield b
        for _ in range(r.randrange(1, 5)):
            z = len(b)
            anc = [z - 1]
            while anc[-1]:
                anc.append(b[anc[-1]][0][0])
            for _ in range(24):
                p = r.choice([z - 1] * 2 + anc)
                c = ()
                for _ in range(r.randint(1, 3)):
                    h = sorted(
                        (
                            fee(r, z, p, d, r.randint(0, 1))
                            for _ in range(r.randint(1, 2))
                        ),
                        reverse=True,
                    )
                    c += tuple((p, u) for u in h)
                    if not p:
                        break
                    p = r.choice([i for i in anc if i < p])
                t = b + (c,)
                if bt_standard(t):
                    b = t
                    yield b
                    break
            else:
                break
        for _ in range(r.randint(1, 4)):
            b = bt_step(b, r.randrange(1, 4))
            m = len(tuple(_word(b)))
            if m > 60:
                b = _prefix(b, r.randint(20, 50))
            if lo <= b < hi:
                yield b


def universe(z, d):
    for k in range(d + 1):
        yield L(z, k)
        yield L(z, k) + I(z)
        for q in range(z):
            yield L(z, k) + K(z, q)
    yield L(z, d + 1)


def chargeblocks(z, d, m):
    pool = sorted(((u, h) for u in range(z) for h in universe(z, d)), reverse=True)
    for n in range(1, m + 1):
        for row in combinations_with_replacement(pool, n):
            yield row


def words(d, n1, n2):
    lo = lower(d)
    hi = upper(d)
    for c1 in chargeblocks(1, d, n1):
        b = ((), c1)
        if not (lo <= b < hi and bt_standard(b)):
            continue
        yield b
        for c2 in chargeblocks(2, d, n2):
            t = b + (c2,)
            if t < hi and bt_standard(t):
                yield t


def payments(source, limit):
    c = Counter()
    clock = perf_counter()
    paired = {}
    seen = set()
    for b in source:
        if b in seen or () in b[1:]:
            continue
        seen.add(b)
        try:
            body = cap.inflate(b)
            assert cap.deflate(body) == b
            c["hat"] += 1
            size = len(tuple(_word(body)))
            c["maxcap"] = max(c["maxcap"], size)
            if size <= limit:
                y = a.invert(b)
                assert a.predict(y) == b
                paired[b] = y
                c["ok"] += 1
                c["maxY"] = max(c["maxY"], len(y))
            if not c["hat"] % 500:
                print(c, round(perf_counter() - clock), flush=True)
        except Exception:
            print("FAIL", show_bt(b), flush=True)
            raise
    order(paired)
    return c


def random(d=1, n=400, seed=503, limit=64):
    return payments(corpus(d, n, seed), limit)


def small(d=1, n1=2, n2=2, limit=70):
    return payments(words(d, n1, n2), limit)


if __name__ == "__main__":
    import sys

    options = dict(
        examples=examples,
        anchors=anchors,
        actual=actual,
        positive=positive,
        headers=headers,
        random=random,
        small=small,
    )
    args = sys.argv[1:] or ["examples"]
    print(options[args[0]](*map(int, args[1:])))
