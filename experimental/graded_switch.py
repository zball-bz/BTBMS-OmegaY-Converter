"""双裸实头末位的许可。逐个检查弱区名分界和最后两裸的切换。"""

from collections import Counter

from full import double_code as dc
from full import template_weak as tw
from low.native_bt import show_bt

from .domain_checks import extend


def accepts(f):
    try:
        dc.least(True, f[1:])
    except (ValueError, IndexError):
        return False
    return True


def end(code):
    c = code[-1]
    if not c or isinstance(c, tw.Weak) or not c[-1][1]:
        return c
    return end(c[-1][1])


def replace(code, n):
    a = code[-1]
    if isinstance(a, tw.Weak):
        t = ((a.parent, ()), (0, ())) if n is None else tw.Weak(a.parent, ((),) * n)
        return code[:-1] + (t,)
    p, h = a[-1]
    return code[:-1] + (a[:-1] + ((p, replace(h, n)),),)


def inspect(t, st):
    code = tw.code(t)
    e = end(code)
    if not isinstance(e, tw.Weak) or e.name != ((),) or not e.parent:
        return
    others = sorted(set(list(tw.names(code))[:-1]))
    data = tw.relabel(
        code, {e.name: e.name} | {w: ((),) * (2 * i + 2) for i, w in enumerate(others)}
    )
    vals = []
    for n in [*range(1, len(others) * 2 + 2), None]:
        v = replace(data, n)
        u = tw.build(v)
        ok = accepts(u)
        if ok and tw.code(u) != v:
            raise ArithmeticError(("压名未复原", show_bt(u)))
        vals.append(ok)
    if (
        vals != sorted(vals, reverse=True)
        or vals[-1] != vals[-2]
        or any(vals[i] != vals[i + 1] for i in range(0, len(vals) - 2, 2))
    ):
        raise ArithmeticError((show_bt(t), others, vals, show_bt(u)))
    st["tested"] += 1
    st["real"] += int(vals[-1])
    st["threshold"] += int(vals[0] != vals[-1])
    st["weak_names"] += len(others)
    st["inner"] += int(isinstance(code[-1], tuple))


def grow(t, n):
    """只扩充已经通过最小支撑判据的真前缀。"""
    if not n:
        return
    for a in extend(t):
        if a[1] != dc.HEAD or (len(a) > 2 and a[-1][0][0] == 0):
            continue
        yield a
        if accepts(a):
            yield from grow(a, n - 1)


def audit(n=5):
    st = Counter()
    for t in grow(((), dc.HEAD), n):
        inspect(t, st)
        st["total"] += 1
    return st


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
