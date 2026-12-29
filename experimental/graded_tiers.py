"""按连续公用底边分层的第二种调度。物理附高及动作本身不改变。"""

from __future__ import annotations

from functools import lru_cache
from typing import NamedTuple

from . import graded_coordinates as co
from . import graded_letters_caps as g
from . import pulse_caps as pc


class Frame(NamedTuple):
    name: tuple | None
    older: tuple
    path: tuple


ROOT = (Frame((0, 0), (), (((0, 0), 0),)),)


def push(states, c, active, start):
    """S 的父链只需保留公用祖先。跨入另一层或从非公用挂点重开则从 0 数。"""
    q = len(states)
    u = c[0][0]
    w = states[u]
    trail = w.path
    if not active:
        return states + (Frame(None, trail, trail),)
    l, a = trail[-1][0]
    if u < start or w.name is None:
        tag=(l+1,0)
    elif c[0][1] or (len(c)>=2 and c[1][0]==u):
        tag=(l,a+1)
    else:
        # 只给底父一裸。此后对非空查询先跳过该父，沿用其低层坐标。
        tag=(l,a)
        trail=trail[:-1]
    return states + (Frame(tag, trail, trail + ((tag, q),)),)


@lru_cache(maxsize=8192)
def lookup(H, links, back):
    table = dict(links)
    if not back:
        table = {r: v for v, r in links}
    try:
        return tuple(co.remap(h, table.__getitem__) for h in H)
    except KeyError as e:
        if not back:
            raise ArithmeticError(("foreign", e, H, links))
        return None


def fee(H, node):
    return lookup(H, node.older, False)


def real(H, node):
    return lookup(H, node.older, True)


def has(c, positions):
    for i, (p, h) in enumerate(c):
        if h or i >= 2:
            return positions[p].name is not None
    return False


def keys(f, st=ROOT, start=0):
    """收所有公用列的实付非空前缀和虚拟纯界。"""
    for c in f:
        z = len(st)
        active = has(c, st)
        st = push(st, c, active, start)
        if active:
            for v in pc.weights(c, z):
                a = fee(v, st[z])
                for j in range(1, len(a) + 1):
                    yield a[:j]
                    d, h = g.split(a[j - 1])
                    if h and len(h[0]) >= 2:
                        yield pc.raise_grade(a[: j - 1], g.L(d + 1))
        for _, h in c:
            if h:
                yield from keys(h, st, z + 1)


def wave(f, S, H, N, start, back, read):
    out = []
    base = len(S)
    i = 0
    z = f
    while i < len(z):
        c = z[i]
        q = base + i
        r = read(c, q, S)
        N = push(N, c, r is not None, start)
        v = (
            tuple((p, wave(h, S + (r,), H, N, q + 1, back, read)) for p, h in c)
            if any(h for p, h in c)
            else c
        )
        out.append(v)
        S += (r if not back or c == v else read(v, q, S),)
        if back and r is not None:
            s = real(H, N[q])
            if s is not None:
                z = g.action(z, i, q, s, r, S, back)
        i += 1
    z = tuple(out)
    if not back:
        for i in reversed(range(len(z))):
            q = base + i
            r = S[q]
            if r is None:
                continue
            s = real(H, N[q])
            if s is not None:
                if z[i] != f[i]:
                    r = read(z[i], q, S[:q])
                z = g.action(z, i, q, s, r, S, back)
    return z


def once(t, H, back, read):
    def root(t):
        s = real(H, ROOT[0])
        if s is None:
            return t
        return g.action(t, 0, 0, s, g.ROOT, (g.ROOT,), back)

    if back:
        t = root(t)
    z = ((),) + wave(t[1:], (g.ROOT,), H, ROOT, 0, back, read)
    return z if back else root(z)
