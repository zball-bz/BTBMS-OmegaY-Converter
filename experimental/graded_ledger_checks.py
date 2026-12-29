"""在两侧中间树上执行行检验。B 输入时不先生成 Y 的目标整数表。"""

from __future__ import annotations

from collections import Counter

from full import double_code as dc
from full import template_self as ts
from low.native_bt import _word, show_bt

from . import graded_letters as g
from . import graded_letters_caps as caps
from . import graded_letters_checks as src
from .graded_ledger import validate
from .graded_scope import Scope


def y(first=10, depth=2, both=0):
    st = Counter()
    for h in src.candidates((4, first), depth):
        if not ts.stable(False, h):
            continue
        try:
            dc.least(False, h)
        except ValueError:
            continue
        v = g.yread(h)
        try:
            if both:
                validate(v)
            Scope(st).apply(v)
        except Exception:
            print("FAIL", h, flush=True)
            raise
    return dict(st)


def table(t, size):
    h = g._encode(t)
    if dc.tree(True, h).head != h or not ts.stable(True, h):
        return
    names = ts.leaves(True, h)
    if names:
        h = ts.rename(True, h, {v: ts.epsilon(True, j) for j, v in enumerate(names)})
    f = caps.inflate(g._decode(h))
    if size and len(tuple(_word(f))) > size:
        return
    q = g.bread(g._encode(f))
    return tuple(g.get(True).tree(t, len(names)) for t in q)


def scan(words, size=300, both=0):
    st = Counter()
    seen = set()
    for b in words:
        if b in seen or () in b[1:]:
            continue
        seen.add(b)
        try:
            v = table(b, size)
            if not v:
                st["other"] += 1
                continue
            if both:
                validate(v)
            Scope(st).apply(v)
        except Exception:
            print("FAIL", show_bt(b), flush=True)
            raise
    return dict(st)


def b(d=2, n1=2, n2=2, size=300, both=0):
    return scan(src.words(d, n1, n2), size, both)


def random(d=3, count=240, seed=3421, size=300, both=0):
    return scan(src.corpus(d, count, seed), size, both)


if __name__ == "__main__":
    import sys

    cmd, *args = sys.argv[1:]
    print({"y": y, "b": b, "random": random}[cmd](*map(int, args)))
