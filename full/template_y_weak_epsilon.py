"""把 Y 或 BT 的弱区名字继续拆成以 ε 为叶的普通康托尔正规式。"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cmp_to_key, lru_cache
from experimental import fan_epsilon as fe
from full import blocks, strong as st, ordinal_y as oy, weak_y as wy
from full.embedding import bt_standard, LIMIT
from full.normal_y import normalize
if __package__:
    from . import template_weak as bt, template_y_weak as yy
else:
    import template_weak as bt, template_y_weak as yy


@dataclass(frozen=True)
class Atom:
    name: object


def _ops(side):
    if side == "bt":
        return bt
    if side == "y":
        return yy
    raise ValueError("侧别须为 y 或 bt")


def compare_cnf(x, y):
    if isinstance(x, Atom) and isinstance(y, Atom):
        return int(x.name > y.name) - int(x.name < y.name)
    a = (x,) if isinstance(x, Atom) else x
    b = (y,) if isinstance(y, Atom) else y
    for u, v in zip(a, b):
        c = compare_cnf(u, v)
        if c:
            return c
    return int(len(a) > len(b)) - int(len(a) < len(b))


def valid_cnf(t):
    if isinstance(t, Atom):
        return True
    return (isinstance(t, tuple)
            and not (len(t) == 1 and isinstance(t[0], Atom))
            and all(valid_cnf(x) for x in t)
            and all(compare_cnf(x, y) >= 0 for x, y in zip(t, t[1:])))


def leaves(t):
    if isinstance(t, Atom):
        yield t.name
    else:
        for a in t:
            yield from leaves(a)


def rename_cnf(t, mapping):
    if isinstance(t, Atom):
        return Atom(mapping[t.name])
    return tuple(rename_cnf(x, mapping) for x in t)


@lru_cache(maxsize=16384)
def cnf(v, side):
    """v 是该侧的普通标准序数。空元组表示零，其余元组列出幂指数。"""
    _ops(side)
    pieces = blocks.split_y if side == "y" else blocks.split_bt
    exps = []
    for t in pieces(v, check=False):
        if side == "y":
            thin = oy.thin(t)
            # 此处 t 已是标准分量。若取对数的原词就是薄化本身，
            # 它的规范形必为 t，不必再逐次投影同一个高位词。
            a = t if oy._log_digits(thin) == thin else fe.log_y(t)
        else:
            a = fe.log_bt(t, check=False)
        if a == t:
            exps.append(Atom(t))
        else:
            if a > t:
                raise ArithmeticError("ω 对数未下降")
            exps.append(cnf(a, side))
    return exps[0] if len(exps) == 1 and isinstance(exps[0], Atom) else tuple(exps)


def restore_cnf(t, side, mapping=None):
    """按同一组 ε 名字重装，或用 mapping 给新 ε 名。"""
    _ops(side)
    if isinstance(t, Atom):
        return t.name if mapping is None else mapping[t.name]
    out = []
    for z in t:
        v = restore_cnf(z, side, mapping)
        if isinstance(z, Atom):
            out.append(v)
        else:
            out.append(oy.exp_omega(v) if side == "y" else fe.exp_bt(v, check=False))
    join = blocks.pack_y if side == "y" else blocks.pack_bt
    return join(out)


def code(t, side):
    """只用于该侧表示 ε 数的项。Y 用相对强词，BT 用原生单根表。"""
    op = _ops(side)
    if side == "y":
        if len(t) < 3 or not st.standard(t):
            raise ValueError("需要非平凡的相对标准强词")
    elif not bt_standard(t) or not fe.is_epsilon(t):
        raise ValueError("需要真标准 BT 的 ε 数")
    g = op.code(t)
    return op.relabel(g, {v: cnf(v, side) for v in set(op.names(g))})


def support(g, side):
    return tuple(sorted({z for v in _ops(side).names(g) for z in leaves(v)}))


def relabel(g, side, mapping):
    op = _ops(side)
    return op.relabel(g, {v: rename_cnf(v, mapping) for v in set(op.names(g))})


def _ranked(side, *words):
    op = _ops(side)
    vs = {v for g in words for v in op.names(g)}
    if () in vs or not all(map(valid_cnf, vs)):
        raise ValueError("弱区须有非零的标准 ε 叶正规式")
    tab = {v: j for j, v in enumerate(sorted(vs, key=cmp_to_key(compare_cnf)), 1)}
    return tuple(op.relabel(g, tab) for g in words)


def admissible(g, side):
    op = _ops(side)
    try:
        h, = _ranked(side, g)
    except ValueError:
        return False
    if side == "y":
        return len(g) > 2 and op.admissible(h)
    if any(isinstance(a, bt.Weak) and a.parent == 0 for a in h):
        return False
    return len(g) > 1 and op.admissible(h)


def compare(g, h, side):
    return _ops(side).compare(*_ranked(side, g, h))


def epsilon(j, side):
    if type(j) is not int or j < 0:
        raise ValueError("下标须为自然数")
    _ops(side)
    if side == "y":
        return normalize(st.BASE + (4,)*(j+1))
    return fe.ROOT + fe.STRONG*(j+1)


def finite_leaves(g, side):
    return {x: epsilon(j, side) for j, x in enumerate(support(g, side))}


def _is_epsilon(v, side):
    if side == "y":
        return bool(v and wy.standard(v) and 1 not in v[1:] and fe.log_y(v) == v)
    return bt_standard(v) and fe.is_epsilon(v)


def build(g, side, mapping=None):
    op = _ops(side)
    words = {v: restore_cnf(v, side, mapping) for v in set(op.names(g))}
    return op.build(op.relabel(g, words))


def realize(g, side, mapping=None, *, check=True):
    """只比较 ε 叶与整项的字面式，拒绝时不对整项强行归一化。"""
    if check and not admissible(g, side):
        raise ValueError("有限实现不合格")
    xs = support(g, side)
    vs = xs if mapping is None else tuple(mapping[x] for x in xs)
    if any(x >= y for x, y in zip(vs, vs[1:])):
        raise ValueError("ε 叶替换必须严格保序")
    if check and not all(_is_epsilon(v, side) for v in vs):
        raise ValueError("给定字母不是标准 ε 数")
    t = build(g, side, mapping)
    if side == "bt" and t >= LIMIT:
        raise ValueError("装回越过 BT 上界")
    if vs:
        marker = st.form(vs[-1], check=False) if side == "y" else vs[-1]
        if marker >= t:
            raise ValueError("整项没有严格覆盖最大的 ε 叶")
    return t
