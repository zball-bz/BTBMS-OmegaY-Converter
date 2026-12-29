"""内层可回到外层首名。见 j_crossing_names.md。"""

from functools import lru_cache
from math import inf

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize

from . import j_branching_names as base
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
from .j_named_child import _role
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
        if not out:
            saved = visible
        out.append((q, _parse(x + 1, t, saved)))
    return tuple(out)


emit = base.emit


class _Stack(base._Stack):
    def __init__(self, source):
        super().__init__(source)
        self.paid = {}
        self.context = set()

    def _move(self, r, w):
        self.paid = {a + w if a >= r else a: k for a, k in self.paid.items()}
        super()._move(r, w)

    def _close(self, cost, node=None):
        # 复合标上的实际历史价格可以在更深层被再次看见。
        f = self.frames[-1]
        a = self.W[f][0][1]
        g = self.W[f][-1][0]
        super()._close(cost)
        if g != unary._at(a, 1):
            self.paid[a] = cost, emit(max(self.ids) + 1, node)

    def _take(self, i, prior, final):
        level = len(self.frames)
        if (
            not final
            or level not in self.context
            or prior == (0, -1)
            or self.lower.get(level)
        ):
            return super()._take(i, prior, final)
        h = self.W[-1][-1][0]
        u = next(
            (
                a
                for a in self.history[i]
                if max(self.bases[i], wy.root(h) + 1) <= a <= self.live[i]
            ),
            self.live[i],
        )
        if not wy.degree(h):
            lower = max(self.bases[i], h[0][1])
            u = next(
                (
                    j
                    for j in self.history[i]
                    if lower <= j < u and self.masks[i].get(j, (-1, -1)) > prior
                ),
                u,
            )
        old = self.W[-1]
        self.W[-1] += ((successor(self.W[u], u, h), u),)
        if u != self.live[i]:
            try:
                _decode(self.W)
            except ValueError:
                self.W[-1] = old
                many._append(self, i, prior, final)

    def _end(self, i, s, first):
        if s != inf and s > i:
            self._open_inner(i, (1, s), first)
            return _mixed(self.W[:-2], self.original[s])
        return super()._end(i, s, first)

    def _word(self, i, cost, first, closing=False):
        _, s = cost
        if s != inf and s > i:
            self._open_inner(i, cost, first)
            self._shift_first()
            f = self.frames[-1]
            if closing and self.W[f][0][1] + 1 == f:
                self.frames.pop()
            else:
                self._close(cost)
            return
        return super()._word(i, cost, first, closing)

    def _open_inner(self, i, cost, first, node=None):
        s = int(cost[1])
        if first:
            a = rec._select(self, i, cost)
            g = unary._at(a, 1)
        else:
            a, g = many._choose(self, i, cost, False)
        k = inf if i <= s else self.original[s + 1]
        if a < k < inf:
            stop = self._root(s + 1, cost)
            k = next(
                (
                    a0
                    for a0 in self.history[s + 1]
                    if max(self.bases[s + 1], k) <= a0 < stop
                    and self.paid.get(a0, ((-1, -1), ()))
                    >= (cost, emit(max(self.ids) + 1, node))
                ),
                max(k, stop),
            )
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

    def sequence(self, entries, *, terminal=True, first_bare=False, resume=None):
        previous = (0, -1)
        skip = 0
        if resume:
            # 已经收过相同的整段前缀。按实际地址恢复其末端。
            skip, (previous, mark, want) = resume
            f = self.frames[-1]
            x = f - 1
            p = self.pending_origins[-1]
            if 0 <= p < x and self.W[p][-1][0] == self.W[x][-1][0]:
                y = _mixed(self.W[:-2], p)
                gap = len(y) - 1 - p
                self.W = list(wy.rows(wy.step(y, 1, check=False)[:-2], check=False))
                mark = wy.moved(mark, p, gap)
                self.pivot = p + gap
                self.W[-1] = tuple((h, j) for h, j in self.W[-1] if h <= mark)
            else:
                self.W[-1] = self.W[-1][:1] + tuple(
                    (h, j) for h, j in self.W[f - 1][1:] if h <= mark
                )
            if want:
                self.lower[len(self.frames)] = True
        inside = bool(self.frames)
        for j, (name, node) in enumerate(entries):
            if j < skip or not j and first_bare:
                continue
            i = self.ids.index(name)
            last = j + 1 == len(entries)
            end = last and terminal
            before = (
                previous,
                self.W[-1][-1][0],
                self.lower.get(len(self.frames), False),
            )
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
            if j and (
                previous == (1, inf)
                or len(self.frames) in self.context
                or isinstance(node, tuple)
                and node[0][0] > name
            ):
                h, u = self.W[-1][-1]
                a = wy.root(h)
                if (
                    len(h) == 2
                    and not wy.degree(h)
                    and a < u
                    and (a in self.history[i] or a < self.bases[i])
                    and a not in self.masks[i]
                ):
                    self.masks[i][a] = (0, -1)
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
                self._open_inner(i, previous, j == 0, node)
                self.pending_origins.append(getattr(self, "pivot", -1))
                if hasattr(self, "pivot"):
                    del self.pivot
                restore0 = self.pending_origins[-1]
                resume = None
                if (
                    j
                    and (
                        len(node) > j
                        or len(node) == j
                        and not end
                        and restore0 < 0
                        and isinstance(node[-1][1], tuple)
                    )
                    and node[:j] == entries[:j]
                    and name < entries[0][0]
                ):
                    resume = j, before
                if self.ids.index(node[0][0]) > i and not resume:
                    self.context.add(len(self.frames))
                result = self.sequence(node, terminal=end, resume=resume)
                self.context.discard(len(self.frames))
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
                    self._close(previous, node)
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
    d = len(h)
    _need(
        d >= 1
        and h[:-1] == (((x, ()), (x, ())),) * (d - 1)
        and h[-1]
        and h[-1][0] == (x, ()),
        "需以双宿主前缀及多名头结束",
    )
    fields = _parse(x + d - 1, (((x + d - 1, ()),) + h[-1][1:],), ids)
    _need(isinstance(fields, tuple) and fields, "末高度至少需要一枚旧名")
    if all(v is None for _, v in fields):
        return heads.invert(t)
    head = t[:-1] + (((p, trees.height(x, d, fields[0][0])),),)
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


def _grow(t, y, bound, supplement=None):
    x = len(t) - 1
    p, h = t[-1][0]
    d, q, _ = trees.key(x, h)
    visible = tuple(r for r in _path(t) if r <= q)
    left = bound

    def base(height):
        prefix = (((x, ()), (x, ())),) * (d - 1)
        return t[:-1] + (((p, prefix + (((x, ()),) + height[0][1:],)),),)

    class Found(Exception):
        pass

    def fits(term):
        try:
            v = invert(term)
        except (ValueError, ArithmeticError, IndexError, KeyError):
            return False
        if v == y:
            raise Found(term)
        if v < y and supplement is not None:
            full = supplement(term)
            if full is not None:
                raise Found(full)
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
        # 同层候选继续按刚付的名字下降。下一层仍可访问本层第一名。
        save = path[: path.index(first) + 1] if first is not None else path
        c = unit
        while first is not None:
            left -= 1
            _need(left >= 0, "超过旧名试读界")
            path = path[: path.index(first) + 1]

            def inner(g):
                return w((c + ((first, g),),))

            b = ()
            if fits(inner((((u + 1, ()),),))):
                b = digit(inner, u + 1, save)
            c += ((first, b),)
            first = next(
                (s for s in reversed(path) if fits(w((c + ((s, ()),),)))), None
            )
        return (c,)

    try:
        return base(digit(base, x + d - 1, visible, q))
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
        if d >= 1 and 0 <= s < inf:
            try:
                target = _grow(t, y, n)
                if invert(target) == y:
                    return target
            except (ValueError, ArithmeticError, IndexError, KeyError):
                continue
    raise ValueError("超出试读界")
