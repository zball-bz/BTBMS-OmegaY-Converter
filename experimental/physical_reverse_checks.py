"""从尚未验证有原像的实费表开始，检验同额回返和每一根升序办理的时刻。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from experimental import graded_letters_caps as c
from experimental import graded_static as g
from experimental import pulse_caps as p
from experimental.move_caps import _end, _first
from low.native_bt import _copy, _key, show_bt


class Outside(ValueError):
    pass


def require(flag, code):
    if not flag:
        raise Outside(code)


@dataclass
class Node:
    x: int
    c: tuple
    cum: tuple
    body: tuple
    mark: tuple | None
    pure: tuple | None
    path: tuple

    def first(self, W, equal=False):
        return next(
            (i for i, s in enumerate(self.cum) if s > W or equal and s == W),
            len(self.c),
        )

    def send(self, W, equal=False):
        j = self.first(W, equal)
        return self.c[j][0] if j < len(self.c) else -1

    def tail(self, W):
        return _key((self.c[self.first(W) :],), self.x)

    def key(self):
        return _key(self.body, self.x)


def height_shape(h, z):
    d = 0
    while d < len(h) and h[d] == ((z, ()), (z, ())):
        d += 1
    T = h[d:]
    if not T:
        return
    require(T[0] and T[0][0] == (z, ()), "first inner root")
    bound = T[0][1][0] if len(T[0]) > 1 else -1
    require(bound < z, "first exterior")

    def inspect(v, direct):
        for C in v:
            require(C, "inner empty")
            for k, (u, H) in enumerate(C):
                if u <= z + d:
                    require(
                        u <= bound or (direct and not k and u == z and not H), "shape"
                    )
                if H:
                    inspect(H, False)

    inspect(T, True)


def cells(t, stack=(), paths=()):
    last = {}
    line = []
    for i, C in enumerate(t):
        z = len(stack)
        if not z:
            require(not C, "root")
            paths = g.names.ROOT
        else:
            require(bool(C), "empty")
            require(all(0 <= u < z for u, _ in C), "payer")
            require(all(u >= v for u, v in zip(C, C[1:])), "column")
            h = C[0][0]
            if i:
                require(h in line or h == z - i - 1, "preorder")
                line = line[: line.index(h) + 1] if h in line else []
            else:
                require(h == z - 1, "inner root")
            paths = g.append(paths, C)
        w = tuple(p.weights(C, z))
        body = t[i + 1 : _end(t, i + 1, z)]
        flag = g.line(C, z)
        active = paths[z]
        node = Node(
            z,
            C,
            w,
            body,
            flag.mark if active else None,
            c.pure_top(t, i, z, flag) if active and flag.open else None,
            paths,
        )
        if z:
            u = C[0][0]
            k = _key((C,) + body, z)
            if u in last:
                require(k <= last[u], "siblings")
            last[u] = k
        line.append(z)
        yield node, stack
        stack += (node,)
        for _, h in C:
            if h:
                height_shape(h, z)
                yield from cells(h, stack, paths)


def b_test(v, stack, st):
    for i, ((u, _), W) in enumerate(zip(v.c, v.cum)):
        r = v.c[i + 1][0] if i + 1 < len(v.c) else -1
        if u == r:
            continue
        q = u
        while q >= 0:
            x = stack[q]
            m = x.send(W)
            require(m >= r, "path")
            if m == r:
                require(_key((v.c[i + 1 :],), v.x) <= x.tail(W), "suffix")
                break
            q = m
        st["paid"] += 1


def returns(v, stack):
    for i, ((u, _), W) in enumerate(zip(v.c, v.cum)):
        r = v.c[i + 1][0] if i + 1 < len(v.c) else -1
        if u == r:
            continue
        Z = _key((v.c[i + 1 :],), v.x)
        x0 = v
        while u > r:
            x = stack[u]
            if x.tail(W) == Z:
                while x0.c[0][0] > u:
                    x0 = stack[x0.c[0][0]]
                require(x0.c[0][0] == u, "source")
                f = p._force(x0.c, u, x0.x)
                late = any(not c.earlier(h, u) for h in W)
                yield x, W, i, late, v.c[0][0] == u or f > W or late
            u = x.send(W, W > p.BASE)


def check_root(v, st, post):
    if not v.path[v.x]:
        return
    z = v.x
    V = (v.c,) + v.body
    if v.mark:
        u, fee, R = v.mark
        if R:
            require(
                v.body
                and c.target(fee, u, R, z, z + 1, True)
                <= v.body[0]
                <= c.target(fee, u, R, z, z + 1),
                "minimum",
            )
            st["minima"] += 1
        if v.body:
            require(p._force(v.body[0], z, z + 1) <= fee, "cap")
    if v.pure:
        require(p._force(v.body[0], z, z + 1) == v.pure, "pure")
        if len(v.body) > 1 and v.body[1][0][0] == z + 1:
            require(p.price(v.body[1][0][1], z + 2) <= v.pure[0], "pure-child")
    if post:
        return
    for s in g.local_list(V, 0, z):
        R = g.port(v.c, z, s)
        if R is None or s == v.pure:
            continue
        j = p._high(V, 1, z, s, z)
        A = V[1:j]
        require(g.cover(A, z, s, v.path) == A, "fixed")
        if j == len(V) or V[j] != c.target(s, z, R, z, z + j):
            continue
        k = p._high(V, j + 1, z + j, s, z)
        U = _copy(V[j + 1 : k], z + j, 1 - j)
        L = g.close(_first(U, z)[0], v.path)
        require(g.cover(L, z, s, v.path) <= A, "project")
        st["projects"] += 1


def scan(t, st, stage="start", bare=False):
    rows = tuple(cells(t))
    for v, stack in rows:
        b_test(v, stack, st)
    for v, stack in rows:
        if stage != "native":
            check_root(v, st, stage == "top")
        for x, Q, i, late, needed in returns(v, stack):
            if not x.x and Q <= p.BASE and not bare:
                continue
            if stage != "native":
                if not needed:
                    continue
                if x.pure == Q or x.mark and x.mark[1] == Q:
                    continue
                if (
                    stage == "start"
                    and x.path[x.x]
                    and not late
                    and g.port(x.c, x.x, Q) != None
                ):
                    continue
            elif v.c[i][0] != x.x:
                a = v.c[i][0]
                while a > x.x:
                    a = stack[a].send(Q)
                if a != x.x:
                    continue
            st["returns"] += 1
            if v.body and not v.key() < x.key():
                raise Outside(("body", stage, x.x, v.x, i))


def reverse(t, st, verify=True):
    from full.embedding import bt_standard

    scan(t, st)
    V = g.post(t, True)
    scan(V, st, "top")
    B = g.wave(V, None, True)
    scan(B, st, "native")
    if verify:
        assert g.upper(B) == t
        try:
            scan(B, Counter(), "native", True)
        except Outside:
            st["external"] += 1
        else:
            assert bt_standard(B)
            st["real"] += 1
    st["words"] += 1
    return B


def audit(d=2, n=160, seed=865, mode=0):
    from experimental.graded_preledger import cases
    from full.embedding import bt_standard

    st = Counter()
    for b in cases(d, n, seed, mode):
        if not b or not all(b[1:]) or not bt_standard(b):
            continue
        try:
            t = g.upper(b)
            assert reverse(t, st) == b
        except Exception:
            print("failure", show_bt(b), flush=True)
            raise
    return dict(st)


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
