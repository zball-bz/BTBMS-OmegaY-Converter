"""严格下降的未标分段。最小收费、正反读法以及逐支双向检验见 ordered_arms.md。"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step
from low.static_norm import rise
from . import query_price as qp
from .single_source import LOW, ONE, Strip
from .single_forest import _from_edges, edges, forests, hot, prune, tariff
from .strong_anchors import F, K, Q, embedded


@dataclass(frozen=True)
class Arm:
    depth: int
    forest: tuple
    exit_at: int = 1

    def low_nodes(self):
        return tuple((p, False) for p in edges(self.forest))


def chain(depth):
    """含 depth 点的一条单链，返回康托尔正规森林。"""
    out = ()
    for _ in range(depth):
        out = (out,)
    return out


def unary(u, offset=0):
    """单行森林换成局部零基 BT 表，可选在 offset 处接续。"""
    return tuple(
        () if p == 0 else ((offset + p - 1, ()),) for p in (edges(u) if u else ())
    )


def height(h, x):
    """把只含裸槽的局部表作为闭高度装入宿主 x。"""
    return tuple(
        tuple((p + x + 1, ()) for p, _ in c) if c else ((x, ()),) for c in h
    )


def least(a):
    """ε₀·(s−1) 加上非空单行森林中严格排在 U 以前的序型。"""
    h = []
    for _ in range(a.depth - 1):
        p = len(h)
        h.extend(((), ((p, ()), (p, ()))))
    u = a.forest
    return tuple(h) + unary(u if any(u) else u[1:], len(h))


def one_depth(a):
    """只在所有段的 s 固定时最小。混合链长可失败。"""
    h = chain(a.depth + 1)
    u = a.forest
    for tree in u if any(u) else u[1:]:
        h = rise(h, tree)
    return unary(h)


def _tail_tariff(arms, tail):
    h = sum((chain(a.depth) for a in arms), ())
    for tree in tail:
        h = rise(h, tree)
    return unary(tariff(h))


def _fees(arms, tail, price):
    vals = tuple(price(a) for a in arms)
    if tail:
        vals += (_tail_tariff(arms, tail),)
    if any(not t or any(h for c in t for p, h in c) for t in vals):
        raise ValueError("复核接口只收非空、只含裸槽的局部表")
    return vals


def plan(arms, tail=()):
    """从列 3 开始依次记类型、原底父、所在段。"""
    keys = tuple((a.depth, a.forest) for a in arms)
    if not (arms or tail) or any(a <= b for a, b in zip(keys, keys[1:])):
        raise ValueError("分段的链长、森林二元组须严格下降")
    out = []
    for j, a in enumerate(arms):
        s = a.depth
        if not 1 <= a.exit_at < s:
            raise ValueError("出枝深度应在 1 与标记链长减 1 之间")
        start = 3 + len(out)
        for r in range(s):
            out.append(("hot", start + r - 1 if r else 2, j))
        for p, marked in a.low_nodes():
            out.append(("outer" if marked else "low", start + s - 1 + p, j))
        out.append(("stop", start + a.exit_at - 1, j))
    if tail:
        pp = edges(tail)
        if len(pp) < 2 or arms and tail >= chain(arms[-1].depth + 1):
            raise ValueError("纯标尾至少两点，有未标段时深度不能超过末段链长")
        start = 2 + len(out)
        for p in pp:
            out.append(("hot", start + p if p else 2, len(arms)))
    return tuple(out)


def word(arms, tail=()):
    w = list(LOW)
    increment = {"low": 1, "outer": 2, "stop": 3, "hot": 5}
    for kind, p, j in plan(arms, tail):
        w.append(w[p] + increment[kind])
    if not tail:
        w[-1] += 2
    return tuple(w)


def _blocks(arms, tail, price, n):
    """n=0 为上表，n>0 时为按供应点收费所得的原表。"""
    rows = plan(arms, tail)
    fees = _fees(arms, tail, price)
    g = list(Q)
    for i in range(n + 1):
        off = i * (len(rows) + 1)
        q = off + 1
        for pos, (kind, p, j) in enumerate(rows, 3):
            x, p = pos + off, p + off
            assert x == len(g)
            final = pos == len(rows) + 2
            if kind == "hot" and not final:
                if n and i == n and pos == len(rows) + 1:
                    h = _tail_tariff(arms, prune(tail)) + ((),)
                    a = ((q, height(fees[-1], x)),) * n if h <= fees[-1] else ()
                    g.append(((p, K(x, 0)),) + a + ((q, height(h, x)),))
                else:
                    g.append(hot(p, q, x))
                continue
            if kind == "outer":
                g.append(((p, K(x, 0)), (0, ())))
                continue
            if kind == "low":
                last = n and i == n and pos == len(rows) + 1
                g.append(((p, () if last else K(x, 0)),))
                continue
            c = ((p, K(x, 0)),)
            if not n and final:
                g.append(c + ((1, height(fees[-1] + ((),), x)),))
                break
            if n and i == n and final:
                break
            if fees[j] <= fees[-1]:
                c += ((q, height(fees[-1], x)),) * i
            c += ((q, height(fees[j], x)),)
            if final:
                g.append(c + ((0, K(x, 0)), (0, ())))
                g.append(F(x + 1, x, 0))
            else:
                g.append(c)
    return tuple(g)


def image(arms, tail=(), price=least):
    return _blocks(arms, tail, price, 0)


def template(arms, n, tail=(), price=least):
    if n < 1:
        raise ValueError("需要正支")
    return _blocks(arms, tail, price, n)


def _parse_depths(heights):
    stack = [0]
    pp = []
    for d in heights:
        if d < 1 or d > len(stack):
            raise ValueError("森林的先序深度跳跃")
        pp.append(stack[d - 1])
        stack[d:] = [len(pp)]
    return _from_edges(pp)


def _parse_word(w):
    if tuple(w[:3]) != LOW:
        raise ValueError("开头不符")
    arms = []
    i = 3
    while i < len(w):
        start = i
        while i < len(w) and w[i] == 8 + 5 * (i - start + 1):
            i += 1
        s = i - start
        base = 8 + 5 * s
        if s < 2 or i >= len(w) or w[i] != base + 1:
            i = start
            break
        start = i
        while i < len(w) and w[i] > base:
            i += 1
        if i == len(w):
            raise ValueError("未读到出枝点")
        u = _parse_depths(x - base for x in w[start:i])
        r = (w[i] - (13 if i + 1 == len(w) else 11)) // 5
        arms.append(Arm(s, u, r))
        i += 1
    tail = _parse_depths((x - 8) // 5 for x in w[i:]) if i < len(w) else ()
    if word(arms, tail) != tuple(w):
        raise ValueError("出枝或末位不符")
    return tuple(arms), tail


def to_BT(w):
    """用最小收费自动识别全部链长及出枝点。"""
    return image(*_parse_word(w))


def from_BT(b):
    """按第一父反读并核对全部槽。仅用于本文公式的像。"""
    if tuple(b[:3]) != Q or any(not c for c in b[3:]):
        raise ValueError("起点不符或有空列")
    arms = []
    i = 3
    while i < len(b):
        start = i
        while i < len(b) and len(b[i]) != 1:
            i += 1
        if i == len(b):
            i = start
            break
        s = i - start
        root = i - 1
        pp = []
        while i < len(b) and len(b[i]) == 1:
            pp.append(b[i][0][0] - root)
            i += 1
        if i == len(b):
            raise ValueError("未读到出枝列")
        arms.append(Arm(s, _from_edges(pp), b[i][0][0] - start + 1))
        i += 1
    tail = ()
    if i < len(b):
        tail = _from_edges(tuple(0 if c[0][0] == 2 else c[0][0] - i + 1 for c in b[i:]))
    if image(arms, tail) != tuple(b):
        raise ValueError("各槽与本族的收费不符")
    return word(arms, tail)


def _check_rows(w, n, rows, fees):
    """先核对原生行，再沿每一行找到直付点重新收费。"""
    period = len(rows) + 1
    stops = {x: fees[j] for x, (kind, p, j) in enumerate(rows, 3) if kind == "stop"}
    y = Strip(w)
    assert wy.standard(w) and y.n == 1 + (n + 1) * period + (n == 0)
    for i in range(n + 1):
        off = period * i
        q = 1 + off
        keys = (0,) + tuple(1 + period * k for k in range(i + 1))
        assert y.upper[q + 1] == q and y.keys[q + 1] == keys
        assert y.parents[q + 1] == (q,) * len(keys)
        for pos, (kind, p, j) in enumerate(rows, 3):
            x = pos + off
            if x == y.n:
                break
            if kind in ("low", "outer"):
                assert y.upper[x] == (0 if kind == "outer" else -1)
                assert y.keys[x] == (0,)
                assert y.parents[x] == (p + off,)
            else:
                assert y.keys[x] == keys and y.parents[x] == (p + off,) + (q,) * (i + 1)
                if n and pos == period + 1:
                    assert y.upper[x] == 0
                elif kind == "hot" or not n and x == y.n - 1:
                    assert y.upper[x] == q
                else:
                    assert y.upper[x] == -1

    def charge(x, q):
        z = y._direct(x, q)
        if z - q + 1 in stops:
            return stops[z - q + 1]
        return unary(y._quote(x, q))

    g = [()]
    for x in range(1, y.n):
        c = []

        def put(p, h):
            while c and c[-1][0] == p and c[-1][1] < h:
                c.pop()
            c.append((p, h))

        put(y.parents[x][0], K(x, 0) if y._active(x) else ())
        for i, q in enumerate(y.keys[x][1:], 1):
            if y.upper[x] != q:
                put(y.parents[x][i], height(charge(x, q), x))
        q = y.upper[x]
        if q >= 0:
            if q == 0 and x not in y.users:
                put(q, ())
            elif y.warm[x if q else x + 1]:
                put(q, K(x, 0))
                put(q, ())
            else:
                put(q, height(charge(x, q) + ((),), x))
        g.append(tuple(c))
    return tuple(g)


def check(arms, nmax=2, tail=(), price=least):
    rows = plan(arms, tail)
    w = word(arms, tail)
    b = image(arms, tail, price)
    fees = _fees(arms, tail, price)
    assert wy.standard(w) and bt_standard(b)
    assert _check_rows(w, 0, rows, fees) == b
    if price is least:
        assert to_BT(w) == b and from_BT(b) == w
    bad = next((j for j, h in enumerate(fees[:-1]) if h <= fees[-1]), None)
    d = len(rows) + 1
    for n in range(1, nmax + 1):
        z = wy.step(w, n)
        raw = template(arms, n, tail, price)
        assert _check_rows(z, n, rows, fees) == raw
        norm = qp.normalize(raw, verify=True)
        assert bt_standard(norm)
        if bad is None:
            lo = bt_step(b, n)
            off = d * (n - 1)
            raised = lo[:-1] + (lo[-1] + ((0, ()),),)
            assert bt_standard(raised) and raised > lo
            embedded(raised, raw, [0] + list(range(1 + off, len(lo) + off)))
            cut = lo[:-1] + (lo[-1] + ((1, ()),),)
            hi = bt_step(b, n + 1)
            assert cut[:-1] == hi[:-1] and cut[-1][:-1] == hi[-1][:-1]
            assert hi[-1][-1][0] == 1 and hi[-1][-1][1]
            bound = bt_step(cut, n)
            embedded(raw, bound, tuple(range(len(raw))))
            assert lo < norm < hi
        else:
            x = next(i for i, t in enumerate(rows, 3) if t[0] == "stop" and t[-1] == bad)
            shifted = b[:x] + (b[x][:1] + ((1, height(fees[-1], x)),) * n + b[x][1:],)
            assert bt_standard(shifted) and shifted > b
            off = n * d
            embedded(shifted, raw, [0] + list(range(1 + off, len(shifted) + off)))
            assert norm >= shifted
    return bad is None


def main(width=4, branches=2):
    all_trees = sorted(t for r in range(1, width + 1) for t in forests(r))
    count = 0
    for i, (b, a) in enumerate(combinations(all_trees, 2)):
        s = 2 + i % 3
        r = 1 + (i // 3) % (s - 1)
        pair = (Arm(s, a, r), Arm(s, b, 1))
        assert check(pair, branches)
        assert check(pair, branches, price=one_depth)
        assert not check(pair, branches, price=lambda _: ONE)
        assert not check(pair, branches, price=lambda t: ONE if t == pair[0] else ONE + ONE)
        count += 4
    for i, t in enumerate(all_trees):
        s = 2 + i % 3
        r = 1 + (i // 3) % (s - 1)
        a = Arm(s, t, r)
        pair = (Arm(s + 2, ONE), a)
        assert check(pair, branches)
        assert check(pair, branches, chain(s))
        assert check(pair, branches, chain(s), one_depth) == (one_depth(a) > _tail_tariff(pair, chain(s)))
        count += 3
        tails = {chain(s) * (1 + i % 3), (chain(s - 1) * 2,)}
        if len(edges(t)) > 1 and t < chain(s + 1):
            tails.add(t)
        for tail in tails:
            assert check((), branches, tail)
            assert check((a,), branches, tail)
            assert not check((a,), branches, tail, lambda _: ONE)
            count += 3
    for m in range(1, min(6, len(all_trees)) + 1):
        arms = tuple(Arm(3, a) for a in reversed(all_trees[:m]))
        assert check(arms, branches)
        count += 1
    print("已核对", count, "组收费，共", count * branches, "个正支。")


if __name__ == "__main__":
    import sys
    main(*(int(s) for s in sys.argv[1:]))
