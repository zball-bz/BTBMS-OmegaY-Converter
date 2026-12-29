"""把双裸字母内部的 ε 叶先做有限换名，再进行直接读表。候选代码。"""

from __future__ import annotations

from functools import lru_cache

from full import blocks, strong
from full import double_code as dc
from full import normal_y as ny
from full import template_rebase as tr
from full import template_weak as tb
from full import template_y_weak as ty
from full import template_y_weak_epsilon as ep
from full import weak_y as wy
from full.embedding import bt_standard

from . import fan_dynamic as dyn
from . import fan_epsilon as fe
from .chain_lift import _plant


def shell(d, side):
    op = tb if side == "bt" else ty
    g = tb.strong_letter(d) if side == "bt" else ty.code(strong.BASE + d, check=False)
    return op.relabel(g, {v: ep.cnf(v, side) for v in set(op.names(g))})


def install(g, side, values):
    a = ep.build(g, side, values)
    return a[1:] if side == "bt" else a[2:]


def finite(g, side, offset=0):
    letters = ep.support(g, side)
    return {x: ep.epsilon(offset + i, side) for i, x in enumerate(letters)}


def matched(d, bt, offset=0, *, check=False):
    side, other = ("bt", "y") if bt else ("y", "bt")
    g = shell(d, side)
    xs = ep.support(g, side)
    primary = install(g, side, finite(g, side, offset))
    t = dc.decode(bt, (primary,))
    y = dyn.convert(t) if bt else dyn.probe_digits(ny.normalize(t))
    if check:
        b, v = (t, y) if bt else (y, ny.normalize(t))
        if dyn.probe_digits(v) != b or dyn.checked(b) != v:
            raise dyn.Unknown("有限字母往返不一致")
    word = dc.encode(not bt, strong.form(y) if bt else y)
    if len(word) != 1:
        raise dyn.Unknown(("单字母产生的块数", len(word)))
    h = shell(word[0], other)
    support = ep.support(h, other)
    ref = tuple(ep.epsilon(offset + i, other) for i in range(len(xs)))
    if support != ref:
        raise dyn.Unknown(("单字母支撑不一致", ref, support))
    return ep.relabel(h, other, dict(zip(support, xs)))


@lru_cache(maxsize=4096)
def convert(t, bt=True):
    if bt and not bt_standard(t):
        raise ValueError("需要标准 BT")
    if not bt and not wy.standard(t):
        raise ValueError("需要标准 Y")
    side, other = ("bt", "y") if bt else ("y", "bt")

    def rec(w):
        if w >= t:
            raise dyn.Unknown("支撑未严格降低")
        return convert(w, bt)

    if not (
        fe.is_epsilon(t) if bt else bool(t) and 1 not in t[1:] and fe.log_y(t) == t
    ):
        g = ep.cnf(t, side)
        return ep.restore_cnf(g, other, {z: rec(z) for z in set(ep.leaves(g))})
    out = []
    for d in dc.encode(bt, t if bt else strong.form(t)):
        h = matched(d, bt)
        vals = {z: rec(z) for z in ep.support(h, other)}
        out.append(install(h, other, vals))
    u = dc.decode(not bt, tuple(out))
    return ny.normalize(u) if bt else u


def test():
    for js in ((0,), (3,), (8, 2), (4, 4, 0), (9, 4, 4, 1)):
        t = blocks.pack_bt([ep.epsilon(j, "bt") for j in js])
        b = ((), ((0, _plant(1, 2, t)),))
        (d,) = tr.encode(b)
        y = convert(b)
        assert y == dyn.convert(b)
        assert convert(y, False) == b
        a = matched(d, True, check=True)
        assert a == matched(d, True, offset=2)
        print("叶下标", js, "词长", len(y))
    for z in (
        "(0)(1^(2,1))",
        "(0)(1^(2,1))(2^(3,2))(3^(4,1),3)",
        "(0)(1^(2,1),1)",
        "(0)(1^(2,1),1,1)",
    ):
        b = dyn.parse_bt(z)
        y = convert(b)
        assert convert(y, False) == b


if __name__ == "__main__":
    test()
