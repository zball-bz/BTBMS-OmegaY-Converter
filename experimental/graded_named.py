"""只以实际次行父链的名次作全局键。相同早价在不同深度同时改写。"""

from __future__ import annotations

from functools import lru_cache

from . import graded_coordinates as co
from . import graded_letters_caps as g
from . import pulse_caps as pc

ROOT = ((0,),)


def next_chain(c, chains, active):
    if not active:
        return None
    p = c[0][0] if c[0][1] else c[1][0]
    prev = chains[p]
    if prev is None:
        raise ValueError(("nonpublic second payer", len(chains), p))
    return prev + (len(chains),)


@lru_cache(maxsize=65536)
def encode(h, early):
    if not h:
        return ()
    names = {z: i for i, z in enumerate(early)}
    return co.remap(h, names.__getitem__)


@lru_cache(maxsize=32768)
def local(key, early):
    try:
        return tuple(co.remap(h, early.__getitem__) for h in key)
    except IndexError:
        return None


def has(c, chains):
    for i, (p, h) in enumerate(c):
        if h or i == 2:
            return chains[p] is not None
    return False


def columns(t, chains=ROOT):
    for c in t:
        z = len(chains)
        path = next_chain(c, chains, has(c, chains))
        chains += (path,)
        if path:
            yield path, c
        for _, h in c:
            if h:
                yield from columns(h, chains)


def keys(t,chains=ROOT):
    for path, c in columns(t,chains):
        early = path[:-1]
        a = ()
        for _, v in c:
            a = pc.raise_grade(a, encode(pc.price(v, path[-1]), early))
            # 每个非空真前缀已经在某个更早的实际槽上恰好出现过。
            yield a
            d, h = g.split(a[-1])
            if h and len(h[0]) >= 2:
                yield pc.raise_grade(a[:-1], g.L(d + 1))


def wave(t, stack, H, chains, back, read):
    if not t:
        return t
    out = []
    base = len(stack)
    i = 0
    while i < len(t):
        z = len(stack)
        c = t[i]
        active = pc.active(c, stack)
        path = next_chain(c, chains, active)
        chains += (path,)
        if any(h for _, h in c):
            # 宿主本身没有向该高度内的供价。只传递活动性。
            sub = stack + (g.ROOT if active else None,)
            v = tuple(
                (p, wave(h, sub, H, chains, back, read) if h else h) for p, h in c
            )
        else:
            v = c
        out.append(v)
        # 正向在各内价改完时记账。逆向持有的是这个阶段的输入列。
        row = read(c if back else v, z, stack) if active else None
        stack += (row,)
        if back and path:
            key = local(H, path[:-1])
            if key is not None:
                t = g.action(t, i, z, key, row, stack, True)
        i += 1
    t = tuple(out)
    if not back:
        for i in reversed(range(len(t))):
            q = base + i
            if chains[q] is None:
                continue
            key = local(H, chains[q][:-1])
            if key is not None:
                t = g.action(t, i, q, key, stack[q], stack, False)
    return t


def once(t, H, back, read):
    key = local(H, ())
    if back and key is not None:
        t = g.action(t, 0, 0, key, g.ROOT, (g.ROOT,), True)
    z = ((),) + wave(t[1:], (g.ROOT,), H, ROOT, back, read)
    if not back and key is not None:
        z = g.action(z, 0, 0, key, g.ROOT, (g.ROOT,), False)
    return z
