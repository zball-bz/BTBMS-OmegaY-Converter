"""在单槽树末列内，旧名可以同时向右延长和向下递归。见 j_branching_names.md。"""

from copy import deepcopy
from functools import lru_cache
from math import inf

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize

from . import j_following_names as follow
from . import j_many_names as many
from . import j_nested_names as nested
from . import j_open_heads as heads
from . import j_open_lists as lists
from . import j_open_trees as trees
from . import j_recursive_names as rec
from . import j_unary as unary
from .chain_probe import _direct
from .j_exterior import _mixed, _path
from .j_grade_names import _crop
from .j_named_child import _role
from .j_named_forest import _transport
from .j_prices import _decode
from .reverse_all import successor
from .reverse_open import _need


def _parse(x, h, visible):
    if not h:
        return None
    if h == (((x, ()),),):
        return -1
    if h == (((x, ()), (x, ())),):
        return inf
    _need(
        len(h) == 1 and len(h[0]) >= 2 and h[0][0] == (x, ()),
        "本层需一列，以一枚裸宿主开头",
    )
    out = []
    for q, t in h[0][1:]:
        _need(q in visible, "旧名没有沿本层首父路弱降")
        visible = visible[: visible.index(q) + 1]
        out.append((q, _parse(x + 1, t, visible)))
    return tuple(out)


def emit(x, node):
    """None 是裸，-1 是单宿主，inf 是双宿主，其余是 (旧名,内价) 的元组。"""
    if node is None:
        return ()
    if node in (-1, inf):
        return trees.height(x, 1, node)
    return (((x, ()),) + tuple((q, emit(x + 1, t)) for q, t in node),)


class _Stack(trees._Writer):
    def __init__(self, source):
        super().__init__(source.book)
        self.__dict__.update(deepcopy(source.__dict__))
        self.frames = []
        self.inherited = self.cost.copy()
        self.lower = {}
        self.pending_origins = []

    def _move(self, r, w):
        bases = self.bases.copy()
        self.inherited = {a + w if a >= r else a: v for a, v in self.inherited.items()}
        for i, f in enumerate(self.frames):
            if f > r:
                self.frames[i] += w
        self.pending_origins = [j + w if j > r else j for j in self.pending_origins]
        if getattr(self, "pivot", -1) > r:
            self.pivot += w
        super()._move(r, w)
        if self.operation == "initial":
            for i in bases:
                if any(a < r for a in self.masks[i]):
                    self.bases[i] = bases[i]

    def _cost(self, node):
        if node in (-1, inf):
            return 1, node
        r = self.ids.index(node[0][0])
        if len(node) == 1 and node[0][1] is None:
            return 1, r
        return 1, r + 1 + max(self.book)

    def _close(self, cost):
        f = self.frames.pop()
        y = _decode(self.W)
        a = self.W[f][0][1]
        g = self.W[f][-1][0]
        m = len(y)
        self.W.append(wy.rows(y + (2 * y[f] - y[a] - 1,), check=False)[-1])
        if a + 1 < f:
            self.W = list(_transport(self.W, a, m, f))
        elif not hasattr(self, "pivot"):
            self.pivot = a
        self.W[-1] = self.W[-1][:-1]
        if g == unary._at(a, 1):
            saved = self.cost.get(a)
            self.cost[a] = cost
            follow._move(self, a, m - a, "renew")
            if saved is None:
                del self.cost[a]
            else:
                self.cost[a] = saved
        else:
            self._move(a, m - a)

    def _take(self, i, prior, final):
        h = self.W[-1][-1][0]
        skipped = self.lower.pop(len(self.frames), False)
        if skipped:
            row = heads._row(self, i, final)
            self.W[-1] += (row,)
            if not final:
                a = wy.root(row[0])
                if a < row[1] and a not in self.masks[i]:
                    self.masks[i][a] = (0, -1)
        elif final and (wy.degree(h) or len(h) == 2 and prior == (1, inf)):
            u = next(
                (
                    u
                    for u in self.history[i]
                    if max(self.bases[i], wy.root(h) + 1) <= u <= self.live[i]
                ),
                self.live[i],
            )
            old = self.W[-1]
            self.W[-1] += ((successor(self.W[u], u, h), u),)
            if u != self.live[i]:
                try:
                    _decode(self.W)
                except ValueError:
                    self.W[-1] = old
                    many._append(self, i, prior, final)
        else:
            many._append(self, i, prior, final)

    def _same_high(self):
        if not hasattr(self, "pivot") or self.pivot >= len(self.W):
            return False
        h = self.W[-1][-1][0]
        return wy.degree(h) > 0 and self.W[self.pivot][-1][0] == h

    def _end(self, i, s, first):
        if s == inf and self._same_high():
            _direct(self.W, len(self.W) - 1, self.W[-1][-1][0])
            return _mixed(self.W, self.pivot)
        if not first:
            h, j = self.W[-1][-1]
            a = wy.root(h)
            if (
                len(h) == 2
                and not wy.degree(h)
                and a < j
                and a in self.history[i]
                and a not in self.masks[i]
            ):
                self.masks[i][a] = (0, -1)
        if first:
            return rec._last(
                self, self.ids, i, (1, s if s in (-1, inf) else self.ids[s], ())
            )
        return follow._last(self, s, i)

    def _word(self, i, cost, first, closing=False):
        _, s = cost
        a, g = many._choose(self, i, cost, first)
        if s == -1:
            used = self.masks[i].get(a) == cost or (
                self.frames and self.inherited.get(a) == cost and a == self.live[i]
            )
            if used:
                self.lower[len(self.frames)] = True
            if not used:
                self.frames.append(unary._point(self.W, a, g))
                if closing and self.frames[-1] == a + 1:
                    self.frames.pop()
                else:
                    self._close(cost)
            return
        v = self.live[s] if s != inf else inf
        h = self.W[-1][-1][0]
        if v < a and self.masks[i].get(a) != cost:
            self.frames.append(unary._point(self.W, a, g))
            _mixed(self.W, v)
            self._shift_first()
            f = self.frames[-1]
            if closing and self.W[f][0][1] + 1 == f:
                self.frames.pop()
            else:
                self._close(cost)
        elif v >= a and g == unary._at(a, 1) and _role(self.W, len(self.W) - 1, a) > 1:
            u, m = nested._probe(self.W, a, 1)
            stop = g if v == inf else wy.extend(g, v + m - a, 0)
            self.W = _crop(u, stop, unary._at(m))
            follow._move(self, a, m - a, "turn", 1)
        elif v > a:
            target = g if v == inf else wy.extend(g, v, 0)
            if target > h:
                nested._lift(self.W, target)

    def _open_inner(self, i, cost, first):
        s = int(cost[1])
        if first:
            a = rec._select(self, i, cost)
            g = unary._at(a, 1)
        else:
            a, g = many._choose(self, i, cost, False)
        k = inf if i == s else self.original[s + 1]
        if a < k < inf:
            k = max(k, self._root(s + 1, cost))
        if first or (
            g == unary._at(a, 1) and k > a and _role(self.W, len(self.W) - 1, a) > 1
        ):
            rec._advance(self, a, 1, k)
        elif k <= a:
            _direct(self.W, a, g)
        else:
            target = g if k == inf else wy.extend(g, k, 0)
            if target > self.W[-1][-1][0]:
                nested._lift(self.W, target)
            _direct(self.W, len(self.W) - 1 if k == inf else k, g)
        self.frames.append(len(self.W) - 1)
        _mixed(self.W, self.live[s])

    def sequence(self, entries, *, terminal=True, first_bare=False):
        previous = (0, -1)
        inside = bool(self.frames)
        for j, (name, node) in enumerate(entries):
            if not j and first_bare:
                continue
            i = self.ids.index(name)
            last = j + 1 == len(entries)
            end = last and terminal
            if j:
                self._take(i, previous, end and node is None)
            if node is None:
                if end:
                    return _decode(self.W)
                if inside and last and wy.degree(self.W[-1][-1][0]):
                    follow._payment(self)
                    continue
                if wy.degree(self.W[-1][-1][0]) and not hasattr(self, "pivot"):
                    self.pivot = len(self.W) - 1
                follow._next(self)
                continue
            previous = self._cost(node)
            if node in (-1, inf) or (len(node) == 1 and node[0][1] is None):
                if end:
                    return self._end(i, previous[1], j == 0)
                self._word(i, previous, j == 0, inside and last)
                if inside and last and node == inf:
                    if self._same_high():
                        _direct(self.W, len(self.W) - 1, self.W[-1][-1][0])
                        _mixed(self.W, self.pivot)
                    else:
                        unary._complete(self.W)
                    self._shift_first()
            else:
                self._open_inner(i, previous, j == 0)
                self.pending_origins.append(getattr(self, "pivot", -1))
                if hasattr(self, "pivot"):
                    del self.pivot
                result = self.sequence(node, terminal=end)
                self.lower.pop(len(self.frames), None)
                restore = self.pending_origins.pop()
                if hasattr(self, "pivot"):
                    del self.pivot
                if restore >= 0:
                    self.pivot = restore
                if end:
                    return result
                f = self.frames[-1]
                if inside and last and self.W[f][0][1] + 1 == f:
                    self.frames.pop()
                else:
                    self._close(previous)
        if terminal:
            raise ValueError("需要非空终点")
        return None


@lru_cache(maxsize=8192)
def invert(t):
    """单根、非根各一槽，末槽的所有旧名可以递归付款。"""
    _need(
        len(t) > 1 and all(len(c) == 1 for c in t[1:]) and bt_standard(t),
        "须为单根单槽真标准表",
    )
    x = len(t) - 1
    p, h = t[-1][0]
    ids = _path(t)
    fields = _parse(x, h, ids)
    _need(isinstance(fields, tuple) and fields, "末高度至少需要一枚旧名")
    if all(v is None for _, v in fields):
        return heads.invert(t)
    head = t[:-1] + (((p, trees.height(x, 1, fields[0][0])),),)
    bare = fields[0][1] is None
    if bare:
        top = max(trees.key(i, c[0][1])[2] for i, c in enumerate(head[1:], 1)) + ((),)
        state = _Stack(trees._build(lists._term(head, (top,)), lists._Capture))
    else:
        state = _Stack(nested._start(head))
    state.ids = ids
    y = normalize(state.sequence(fields, first_bare=bare))
    _need(wy.standard(y), "输出未通过原生标准性")
    return y


def _grow(t, y, bound):
    x = len(t) - 1
    p, h = t[-1][0]
    _, q, _ = trees.key(x, h)
    visible = tuple(r for r in _path(t) if r <= q)
    left = bound

    def base(height):
        return t[:-1] + (((p, height),),)

    class Found(Exception):
        pass

    def fits(term):
        try:
            v = invert(term)
        except (ValueError, ArithmeticError, IndexError, KeyError):
            return False
        if v == y:
            raise Found(term)
        return v < y

    def digit(w, u, path, first=None):
        nonlocal left
        unit = ((u, ()),)
        if first is None:
            if fits(w((unit + unit,))):
                return (unit + unit,)
            first = next(
                (r for r in reversed(path) if fits(w((unit + ((r, ()),),)))), None
            )
        c = unit
        while first is not None:
            left -= 1
            _need(left >= 0, "超过旧名试读界")
            path = path[: path.index(first) + 1]

            def inner(g):
                return w((c + ((first, g),),))

            b = ()
            if fits(inner((((u + 1, ()),),))):
                b = digit(inner, u + 1, path)
            c += ((first, b),)
            first = next(
                (s for s in reversed(path) if fits(w((c + ((s, ()),),)))), None
            )
        return (c,)

    try:
        return base(digit(base, x, visible, q))
    except Found as done:
        return done.args[0]


def predict(y, *, max_nodes=None):
    y = tuple(y)
    _need(len(y) > 1 and wy.standard(y) and 1 not in y[1:], "须为非平凡单根标准 Y")
    book = trees._bodies(y, max_nodes)
    D = y[1] - 2
    n = sum(y) if max_nodes is None else max_nodes
    t = ((),)
    for _ in range(n):
        for z in trees._choices(t, book, D):
            try:
                v = trees._encode(z)
            except (ValueError, ArithmeticError, IndexError, KeyError):
                continue
            if v <= y:
                t = z
                break
        else:
            raise ValueError("缺少下一外列")
        x = len(t) - 1
        d, s, _ = trees.key(x, t[-1][0][1])
        if d == 1 and 0 <= s < inf:
            target = _grow(t, y, n)
            if invert(target) == y:
                return target
    raise ValueError("超出试读界")
