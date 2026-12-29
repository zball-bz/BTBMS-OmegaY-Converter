"""分叉树的真实覆盖。只在末点需要时才露出下一层组。"""

from __future__ import annotations

from dataclasses import dataclass

from experimental.fork_forest import attach, one
from experimental.fork_forest_cover import State, o, word, write
from experimental.fork_tree import ForkTree, form, pack_y
from full import grades as gr
from full import raw_steps as raw
from full import weak_y as w


@dataclass(frozen=True)
class Held:
    p: int
    q: object
    count: int

    def remap(self, c, k):
        return Held(self.p + k if self.p >= c else self.p, self.q, self.count)


def width(t, d):
    if isinstance(t, Held):
        return t.count
    return sum(u.q.span(d) + u.count - 1 + width(u.kids, d) for u in t)


def carried(pending, c, n):
    out = list(pending)
    delta = len(pending) - c
    for j in range(1, n + 1):
        out.extend(
            v.remap(c, j * delta) if isinstance(v, Held) else v for v in pending[c:]
        )
    return tuple(out)


def closing(c, p, q, g):
    v = q.q(p)[-1]
    if q.tail:
        v = w.moved(v, p + 1, g - p - q.m)
    return c[:p] + (one(p, q.r + 1),) + c[p + 1 :] + (v,)


@dataclass
class TreeState(State):
    @classmethod
    def make(cls, z: ForkTree):
        return cls(z.d, ((),), form(z.d, z.roots), (0,), {}, (z.roots,), (None,))

    def complete(self):
        order = []
        a = []
        for i, c in enumerate(self.a):
            p = len(a)
            order.append(p)

            def grow(h):
                return (
                    tuple((k, order[v], r) for k, v, r in h[:-1]) + (w.END,)
                    if h
                    else ()
                )

            vals = {j: grow(h) for j, h in zip(order, c)}
            a.append(tuple(vals.get(k, ()) for k in range(p)))
            t = self.pending[i]
            if isinstance(t, Held):
                head = closing(a[p], order[t.p], t.q, p)
                a.extend(head + ((),) * j for j in range(t.count))
            else:
                pack_y(a, p, self.d, t)
        return tuple(a)

    def audit(self, count):
        assert len(self.a) == len(self.pos) == len(self.pending) == len(self.cold)
        for i, t in enumerate(self.pending):
            p = self.pos[i]
            if isinstance(t, Held):
                root = self.pos[t.p]
                q = t.q
                tail = (((root, (q.r, ())),) if q.r > q.h else ()) + ((root, gr.BARE),)
                u = tuple(
                    q.charge(self.d, x, p, root) + tail
                    for x in range(p + 1, p + t.count + 1)
                )
            else:
                u = gr._move(form(self.d, t)[1:], lambda x, p=p: p + x)
            assert self.f[p + 1 : p + 1 + len(u)] == u
            if i + 1 < len(self.pos):
                assert p + len(u) < self.pos[i + 1]
            else:
                assert p + len(u) + 1 == len(self.f)
            count["private"] += len(u)
        if self.pos:
            # 父类核对所有公用点的费用和查询封闭；去掉末位未开段
            k = self.pos[-1] + 1
            State(
                self.d,
                self.a,
                self.f[:k],
                self.pos,
                self.types,
                (((), ()),) * len(self.a),
                self.cold,
            ).check(count)
        else:
            assert not self.f

    def full(self, n, count, cert, limit):
        t = self.pending[-1]
        d = self.d
        a = list(self.a)
        u = self.pos[-1]
        stubs = []
        wordset = []
        while True:
            root = len(a) - 1
            end = t[-1]
            q = end.q
            older = t[:-1]
            if not end.kids:
                break
            count["expose"] += 1
            stubs.append(u)
            g = u + width(older, d) + 1
            if not q.high(d):
                stubs.append(g)
            u = g + end.count - int(q.high(d))
            take = q.q(root)
            a.extend(a[root] + (one(root, d + 1),) + take[:j] for j in range(q.m))
            a.append(a[root] + (one(root, q.r),) + take)
            wordset.append((q, older, end.count))
            t = end.kids
        # 真支只打开末叶，外面所有未打开的整树仍有两侧的原位置。
        attach(a, root, d, (q,))
        a = raw.step(a, n)
        wordset.extend([(q, older, end.count)] * (n + 1))
        todo = [
            v.m - 1 + int(v.high(d) and i + 1 < len(wordset))
            for i, (v, _, _) in enumerate(wordset)
        ]
        r = n + int(q.high(d)) + sum(bool(k) for k in todo)
        f = gr.step(self.f, r)
        span = len(self.f) - u - 1
        assert len(f) == u + span * (r + 1)
        for i in range(r + 1):
            p = u + i * span
            stubs.append(p)
            if not q.high(d):
                stubs.append(p + span - end.count)
        slots = tuple(stubs)
        pending = list(self.pending[:-1])
        tags = self.types.copy()
        unit = q.span(d)
        ptr = 0
        for (v, older0, count0), k in zip(wordset, todo):
            tags[len(pending)] = v
            r0 = len(pending)
            pending.extend((older0,) + ((),) * v.m)
            if count0 > 1:
                pending[-1] = Held(r0, v, count0 - 1)
            if k:
                p, g = slots[ptr : ptr + 2]
                endpt = slots[-1]
                gap = endpt - g
                if limit and gap * k + endpt > limit:
                    raise OverflowError
                beta = v.tail if v.high(d) else v.tail[:-1]
                W = (o.named(p, d),) + word((v.h,) * int(v.h > 0) + beta)
                f = write(f[: endpt + 1], g, W, k, cert)
                slots = (
                    slots[: ptr + 2]
                    + tuple(g + gap * j for j in range(1, k + 1))
                    + tuple(x + gap * k for x in slots[ptr + 2 : -unit])
                )
                count["replace"] += 1
            ptr += v.m + 1
        assert ptr == len(slots)
        return TreeState(
            d,
            a,
            f[: slots[-1] + end.count],
            self.pos[:-1] + slots,
            tags,
            tuple(pending),
            (None,) * len(a),
        )

    def ordinary(self, n, cert):
        x = len(self.a) - 1
        c = w.bad_root(self.a[x])
        a = raw.step(self.a, n)
        keep = {k: t for k, t in self.types.items() if k < x}
        if c < 0 or n == 0:
            pos = self.pos[:-1]
            end = pos[-1] + 1 + width(self.pending[x - 1], self.d) if pos else 0
            return TreeState(
                self.d, a, self.f[:end], pos, keep, self.pending[:-1], self.cold[:-1]
            )
        g = self.pos[c]
        dx = self.pos[-1] - g
        pos = self.pos[:-1] + tuple(
            p + j * dx for j in range(1, n + 1) for p in self.pos[c:-1]
        )
        tags = {
            **keep,
            **{
                k + j * (x - c): q
                for j in range(1, n + 1)
                for k, q in keep.items()
                if k >= c
            },
        }
        state = TreeState(
            self.d,
            a,
            (),
            pos,
            tags,
            carried(self.pending[:-1], c, n),
            (None,) * len(a),
        )
        self.features()
        state.features()
        W = ()
        for j in range(n):
            r = c + j * (x - c)
            y = r + (x - c)
            W1 = max(state.price(h, y) for h in a[y][r:y])

            def lower(p, j=j):
                return (0, p[1] - j * dx) if not p[0] and p[1] >= g + j * dx else p

            W = max(W, tuple((k, gr._move(b, lower)) for k, b in W1))
        assert W < self.price(self.a[x][c], x)
        f = write(self.f, g, W, n, cert)
        state.f = f[: pos[-1] + 1 + width(state.pending[-1], self.d)]
        return state

    def activate(self, n, h):
        g = len(self.a) - 1
        end = closing(self.a[g], h.p, h.q, g)
        assert w.bad_root(end) == h.p
        a = raw.step(self.a + (end,), n)
        f = gr.step(self.f, n)
        c = h.p
        dx = len(self.f) - 1 - self.pos[c]
        pos = self.pos + tuple(
            u + j * dx for j in range(1, n + 1) for u in self.pos[c:]
        )
        roles = self.types | {
            k + j * (g + 1 - c): q
            for j in range(1, n + 1)
            for k, q in self.types.items()
            if k >= c
        }
        pending = self.pending[:-1] + (
            (Held(c, h.q, h.count - 1) if h.count > 1 else ()),
        )
        return TreeState(
            self.d, a, f, pos, roles, carried(pending, c, n), (None,) * len(a)
        )

    def move(self, n, count, cert=False, limit=16000):
        if isinstance(self.pending[-1], Held):
            count["unseal"] += 1
            return self.activate(n, self.pending[-1])
        if self.pending[-1]:
            count["open"] += 1
            return self.full(n, count, cert, limit)
        count["plain"] += 1
        return self.ordinary(n, cert)
