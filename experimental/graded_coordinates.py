"""保护轮的全局比较坐标。改动只涉及轮次选择，物理表仍用原父号。"""

from __future__ import annotations

from bisect import bisect_right
from functools import lru_cache

from . import pulse_caps as pc


def remap(h, transform):
    if not h:
        return h
    return tuple(
        tuple(
            ((kind, index if kind else transform(index)), remap(t, transform))
            for (kind, index), t in c
        )
        for c in h
    )


@lru_cache(maxsize=16384)
def encode(h, bases):
    """同一层的序号从本层森林开头算起。第一层含 0 号空根。"""

    def locate(index):
        level = bisect_right(bases, index) - 1
        return level, index - bases[level]

    return remap(h, locate)


@lru_cache(maxsize=16384)
def decode(h, bases):
    """引用当前栈未经过的支位时，这个键不在本次的局部表里。"""

    def locate(name):
        level, index = name
        if level >= len(bases):
            raise LookupError
        n = bases[level] + index
        if level + 1 < len(bases) and n >= bases[level + 1]:
            raise LookupError
        return n

    try:
        return remap(h, locate)
    except LookupError:
        return None


def local(key, bases):
    out = []
    for h in key:
        x = decode(h, bases)
        if x is None:
            return None
        out.append(x)
    return tuple(out)


def available(t, base=1, bases=(0,)):
    """收全体列的实际累计前缀。未活动的多余键在该处不触发改写。"""
    for q, c in enumerate(t, base):
        for a in pc.weights(c, q):
            v = tuple(encode(h, bases) for h in a)
            for i in range(1, len(v) + 1):
                yield v[:i]
        for _, h in c:
            if h:
                yield from available(h, q + 1, bases + (q + 1,))
