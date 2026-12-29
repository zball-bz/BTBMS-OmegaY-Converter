"""连续多个上父的读表和分支证明核对。见 anchor_chain.md。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from full import weak_y as wy
from low.native_bt import bt_step
from . import five_labels as five, query_price as qp
from .single_source import Strip
from .strong_anchors import embedded


@dataclass(frozen=True)
class Block:
    q: int
    t: tuple
    inherited: tuple

    @property
    def rows(self):
        return five.plan(self.t)

    @property
    def last(self):
        return self.rows[-1][0] if self.t else -1


@dataclass(frozen=True)
class Chain:
    word: tuple
    blocks: tuple
    width: int

    @property
    def last(self):
        return -2 if self.width else self.blocks[-1].last

    def raw(self):
        if self.width:
            head = five.read_branch(self.word[:len(self.word) - self.width + 1])
            extra = ((0, ()),) * (self.width - 1)
            return head[:-1] + (head[-1] + extra,)
        return five.read_branch(self.word)


def analyze(w):
    """检查标准性、真实父行、块内标志、历史价格上界和冷尾。"""
    w = tuple(w)
    y = Strip(w)
    qs = sorted(y.users)
    if not qs or qs[0] != 1 or not wy.standard(w):
        raise ValueError("需要从上父 1 开始的标准词")
    blocks = []
    keys, prices = (0,), ()
    width = 0
    for j, q in enumerate(qs):
        active = j == len(qs) - 1
        stop = len(w) - 1 if active else qs[j + 1]
        if y.parents[q + 1] != (q,) * (len(keys) + 1):
            raise ValueError("首点的父号不符")
        if y.keys[q + 1] != keys + (q,) or y.upper[q + 1] != q:
            raise ValueError("首点地址不符")
        if active and q + 2 < len(w) and y.upper[q + 2] == 0:
            x = q + 2
            width = len(w) - x
            stop = x
            active = False
            if y.keys[x] != keys + (q,):
                raise ValueError("冷尾首列不在最新的复合行上")
            for u in range(x + 1, len(w)):
                if y.keys[u] != y.keys[x] + tuple(range(x, u)):
                    raise ValueError("冷尾低行串不符")
                if y.parents[u] != (u - 1,) * len(y.keys[u]) or y.upper[u] != 0:
                    raise ValueError("冷尾不是连续单父链")
        local = []
        for u in range(q + 2, stop + 1):
            high = y.upper[u]
            if u == stop and not active:
                if high != 0 or y.keys[u] not in (keys, keys + (q,)):
                    raise ValueError("接缝没有恢复 0 处的高标")
                c = 4 if y.keys[u][-1] == q else 2
            else:
                if y.keys[u] == (0,):
                    c = int(high == 0)
                elif y.keys[u] == keys + (q,):
                    c = 4 if high == q else 2 + int(high == 0)
                else:
                    raise ValueError("不是本块的五种行型")
                if high != (-1, 0, -1, 0, q)[c]:
                    raise ValueError("高标父号不符")
            if y.parents[u][1:] != (q,) * (len(y.keys[u]) - 1):
                raise ValueError("复合行未直接付到本块上父")
            local.append((c, y.parents[u][0] - q + 1))
        t = five.tree(local)
        if any(c != 4 for c, sub in t):
            raise ValueError("本块有根不带 4")
        if not t and not (active and blocks and blocks[-1].last == 4 and len(blocks[-1].rows) == 1):
            raise ValueError("不合规定的空末块")
        if prices and t:
            h = five.code(t)
            if h > prices[-1] or active and h == prices[-1]:
                raise ValueError("本块超过了继承的上限")
        block = Block(q, t, prices)
        blocks.append(block)
        if not active and block.last == 4:
            keys += (q,)
            prices += (five.code(t),)
    return Chain(w, tuple(blocks), width)


def _shift(c, d):
    def move(h):
        return tuple(tuple((p + d, move(t)) for p, t in col) for col in h)
    return tuple((p + d, move(h)) for p, h in c)


def _fresh(w, rows, x):
    seed = w[:x] + (w[x] + 1,)
    a = analyze(seed)
    if a.last not in (1, 3, -2) or len(w) % x or len(w) < 2 * x:
        raise ValueError("新首根以前的接缝不属于开 0 的末位")
    r = a.raw()
    physical = wy.rows(seed)
    n = len(w) // x - 1
    visible = len(r) - 1
    out = [()]
    for i in range(n + 1):
        off, d = x * i, visible * i
        earlier = tuple(wy.moved(h, 0, k * x) for k in range(i) for h, p in physical[-1][:-1])
        for j in range(1, x + int(i < n)):
            old = physical[j] if j < x else physical[j][:-1]
            p = old[0][1] + off
            expected = tuple((h, p) for h in earlier) + tuple(
                (wy.moved(h, 0, off), v + off) for h, v in old
            )
            if rows[off + j] != expected:
                raise ValueError("移入新源后的实际低行串不符")
        if i < n or a.width > 1:
            out.extend(_shift(c, d) for c in r[1:-1])
            out.append(_shift(r[-1][:-1], d))
            continue
        if a.width == 1:
            out.extend(_shift(c, d) for c in five.read_branch(seed[:-1])[1:])
            continue
        out.extend(_shift(c, d) for c in r[1:-2])
        if a.blocks[-1].rows[-2][0] == 0:
            parent = r[-2][0][0] + d
            owner = d + x - 1

            def move_key(h):
                return tuple(
                    tuple((v + (owner - x if v >= x else d - x), ()) for v, _ in col)
                    for col in h
                )

            out.append(tuple((parent, move_key(h)) for u, h in r[-1][:-1]) + ((parent, ()),))
        else:
            out.append(_shift(five.read_branch(seed[:-1])[-1], d))
    return tuple(out)


def raw(w):
    """本族以及本族首次开新首根的正支。"""
    w = tuple(w)
    rows = wy.rows(w)
    fresh = {h[0][1] for row in rows for h, p in row if h[0][1]}
    return _fresh(w, rows, min(fresh)) if fresh else analyze(w).raw()


def predict(w):
    return qp.normalize(raw(w))


def check_branch(w, n, verify=False):
    if n < 1:
        raise ValueError("需要正支")
    a = analyze(w)
    r = a.raw()
    z = wy.step(a.word, n)
    v = raw(z)
    if a.last == -1:
        assert v == bt_step(r, n + 1)
        lo = hi = v
    elif a.last == 4:
        q = a.blocks[-1].q
        lo, hi = bt_step(r, n), bt_step(r, n + 1)
        off = (n - 1) * (len(r) - q - 1)
        embedded(lo, v, list(range(q)) + list(range(q + off, len(lo) + off)))
        cut = lo[:-1] + (lo[-1] + ((q, ()),),)
        embedded(v, bt_step(cut, n), tuple(range(len(v))))
    elif a.width > 1:
        lo, hi = bt_step(r, n), bt_step(r, n + 1)
        assert lo < v < hi and v == hi[:len(v)]
        embedded(lo, v, tuple(range(len(lo))))
        embedded(v, hi, tuple(range(len(v))))
    else:
        lo, hi = bt_step(r, n - 1), bt_step(r, n)
        assert lo < v <= hi and (a.width == 1 or v[:-1] == hi[:-1])
        embedded(lo, v, tuple(range(len(lo))))
        embedded(v, hi, tuple(range(len(v))))
    if verify:
        small, mid, high, top = (qp.normalize(b, verify=True) for b in (lo, v, hi, r))
        assert small <= mid <= high < top
    return z


def main(size=3, generations=3, branches=2, verify=1):
    seen = set()
    counts = Counter()

    def walk(w, d):
        if w in seen:
            return
        seen.add(w)
        a = analyze(w)
        for n in range(1, branches + 1):
            z = check_branch(w, n, verify)
            counts[a.last] += 1
            if d < generations and a.last in (-1, 0, 2, 4):
                walk(z, d + 1)

    for i in range(1, size + 1):
        for t in five.forests(i):
            if all(c == 4 for c, u in t):
                walk(five.word(t), 1)
    print("已核对", len(seen), "个不同上项，共", sum(counts.values()), "条支。")
    print("按末标统计，−1 为空末块，−2 为冷尾", dict(sorted(counts.items())))


if __name__ == "__main__":
    import sys
    main(*(int(x) for x in sys.argv[1:]))
