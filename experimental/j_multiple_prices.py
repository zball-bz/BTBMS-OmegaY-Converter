"""每枚旧名可付任意多个双宿主，末尾再允许一个单宿主。见 j_multiple_prices.md。"""

from functools import lru_cache
from math import inf

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize

from . import j_crossing_names as names
from . import j_following_names as follow
from . import j_nested_names as nested
from . import j_open_lists as lists
from . import j_open_trees as trees
from . import j_recursive_names as rec
from . import j_unary as unary
from .chain_probe import _direct
from .j_exterior import _mixed, _path
from .j_grade_names import _crop
from .j_named_child import _role
from .j_prices import _decode
from .reverse_open import _need


class _Writer(names._Stack):
    def _higher(self, i, cost, first, last):
        d, s = cost
        if d == 1:
            if last:
                return self._end(i, s, first)
            return self._word(i, cost, first)
        h, j = self.W[-1][-1]
        a = next(
            (
                r
                for k, _ in self.W[j]
                for r in (wy.root(k),)
                if len(k) == 2
                and not wy.degree(k)
                and k >= h
                and r >= self.bases[i]
                and self.masks[i].get(r, (-1, -1)) >= cost
            ),
            j,
        )
        g = unary._at(a, d)
        if s == -1:
            nested._lift(self.W, unary._at(a))
            if last:
                _direct(self.W, a, g)
                return _decode(self.W)
            if self.masks[i].get(a) == cost:
                self.lower[len(self.frames)] = True
            else:
                self.frames.append(unary._point(self.W, a, g))
                self._close(cost)
            return
        if last:
            rec._advance(self, a, d, inf)
            p = getattr(self, "pivot", len(self.W) - 2)
            return _mixed(self.W, p)
        if _role(self.W, len(self.W) - 1, a) > d:
            u, m = nested._probe(self.W, a, d)
            self.W = _crop(u, g, unary._at(m))
            follow._move(self, a, m - a, "turn", d)
        elif g > h:
            nested._lift(self.W, g)

    def row(self, fields):
        previous = (0, -1)
        for j, (i, fee) in enumerate(fields):
            last = j + 1 == len(fields)
            if j:
                self._take(i, previous, last and fee is None)
            if fee is None:
                if last:
                    return _decode(self.W)
                if j:
                    if wy.degree(self.W[-1][-1][0]) and not hasattr(self, "pivot"):
                        self.pivot = len(self.W) - 1
                    follow._next(self)
                continue
            h, u = self.W[-1][-1]
            a = wy.root(h)
            if (
                j
                and len(h) == 2
                and not wy.degree(h)
                and a < u
                and (a in self.history[i] or a < self.bases[i])
                and a not in self.masks[i]
            ):
                self.masks[i][a] = (0, -1)
            previous = fee
            r = self._higher(i, fee, j == 0, last)
            if last:
                return r
        raise ValueError("无终结名")


def _structure(t):
    x = len(t) - 1
    _need(x > 0 and not t[0] and all(len(c) == 1 for c in t[1:]), "只处理单槽")
    p, h = t[-1][0]
    g = len(h)
    _need(
        h
        and h[:-1] == (((x, ()),) * 2,) * (g - 1)
        and len(h[-1]) >= 2
        and h[-1][0] == (x, ()),
        "头不兼容",
    )
    slots = h[-1][1:]
    path = _path(t)
    seq = []
    for q, H in slots:
        key = unary._key(x + g, H) if H else None
        _need(key is None or key[1] in (-1, inf), "费用仅限横排双宿主或追加单宿主")
        seq.append((path.index(q), key))
    return t[:-1] + (((p, trees.height(x, g, slots[0][0])),),), seq, path


def _run(t, specialist):
    head, fields, path = _structure(t)
    if fields[0][1] is None:
        top = max(trees.key(j, c[0][1])[2] for j, c in enumerate(head[1:], 1)) + ((),)
        s = specialist(trees._build(lists._term(head, (top,)), lists._Capture))
    else:
        s = specialist(nested._start(head))
    s.ids = path
    return s.row(fields)


def raw(t):
    return _run(t, _Writer)


@lru_cache(maxsize=16384)
def invert(t):
    _need(bt_standard(t), "须给真标准表")
    _, fields, _ = _structure(t)
    if not any(key for _, key in fields):
        return names.invert(t)
    if len(fields) == 1:
        return nested.invert(t)
    y = normalize(raw(t))
    _need(wy.standard(y), "输出未通过标准性")
    return y


def _grow(t, y, bound, D):
    x = len(t) - 1
    p, h = t[-1][0]
    g, q, _ = trees.key(x, h)
    path = tuple(s for s in _path(t) if s <= q)
    row = ((x, ()),)
    pre = (((x, ()),) * 2,) * (g - 1)
    for _ in range(bound):
        for i in reversed(path):
            for c in range(2 * D, -1, -1):
                fee = (
                    trees.height(x + g, (c + 1) // 2, inf if c % 2 == 0 else -1)
                    if c
                    else ()
                )
                z = t[:-1] + (((p, pre + (row + ((i, fee),),)),),)
                try:
                    v = invert(z)
                except (ValueError, ArithmeticError, IndexError, KeyError):
                    continue
                if v == y:
                    return z
                if v < y:
                    break
            else:
                continue
            row += ((i, fee),)
            path = path[: path.index(i) + 1]
            break
        else:
            return None
    return None


def predict(y, *, max_nodes=None):
    y = tuple(y)
    _need(len(y) > 1 and wy.standard(y) and 1 not in y[1:], "须给单根标准词")
    D = y[1] - 2
    n = sum(y) if max_nodes is None else max_nodes
    book = trees._bodies(y, max_nodes)
    t = ((),)
    for _ in range(n):
        for w in trees._choices(t, book, D):
            try:
                v = trees._encode(w)
            except (ValueError, ArithmeticError, IndexError, KeyError):
                continue
            if v <= y:
                t = w
                break
        else:
            raise ValueError("缺少可尝试的外前缀")
        x = len(t) - 1
        d, s, _ = trees.key(x, t[-1][0][1])
        if d >= 1 and 0 <= s < inf:
            v = _grow(t, y, n, D)
            if v is not None:
                return v
    raise ValueError("尝试过多")
