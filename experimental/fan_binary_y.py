"""从 Y 端只求二行等级上界，用有限层反写作独立核对。见 fan_binary_y.md。"""

from __future__ import annotations

from functools import lru_cache

from full import blocks, cross
from full import normal_y as ny
from full import ordinal_y as oy
from full import weak_y as wy
from full.veblen_decode import _strong

from . import fan_binary as f
from . import fan_epsilon as ep
from .tree_degree_y import is_epsilon


def _node(u, i, m):
    j = i + 1
    g = [()] + [f.ZERO] * m
    k = [()] + [f.ZERO] * (m - 1)
    large = (1,)
    prev = m + 1
    while j < len(u) and u[j] > u[i] + 1:
        h = u[j] - u[i] - 1
        if h > prev:
            return None
        prev = h
        rec = _node(u, j, h)
        if rec is None:
            return None
        child, w = rec
        j = child.end
        width = f.normal([tuple(reversed(child.g[: min(h, m) + 1]))])
        if h > m:
            g[m] = f.jump(m, g[m], child.g[h], width, child.k[m])
        else:
            g[h] = f.add(h, g[h], width)
        for r in range(min(h, m)):
            k[r] = f.maximum(r, k[r], f.maximum(r, child.k[r], child.g[r]))
        large = max(large, w, key=ny.normalize)
    start = j
    while j < len(u) and u[j] > u[i]:
        j += 1
    unit = (1,) + tuple(t + 1 - u[i] for t in u[start:j])
    g[0] = oy.log_omega(unit)
    return f.Node(tuple(g), tuple(k), j), max(large, unit, key=ny.normalize)


def frame_y(y):
    t = oy.thin(y)
    while True:
        u = _strong(t)
        if 4 not in u:
            return None
        p = len(u) - 1 - u[::-1].index(4)
        data = _node(u, p, 1)
        if data is None:
            return None
        item, w = data
        if item.end != len(u):
            raise ArithmeticError("未读完整棵末树")
        v = ny.normalize(w)
        if v > y:
            raise ArithmeticError("弱实参越过原词")
        if v == y:
            if len(w) >= len(u):
                raise ArithmeticError("参数未缩短")
            t = w
            continue
        if f.support(1, 0, item.g[1]) >= y:
            raise ArithmeticError("参数未下降")
        return item.g[1]


def _attempt(g, y):
    if f.support(1, 0, g) >= y:
        return None
    bottom = f.value_y(g, ())
    if bottom >= y:
        return () if bottom == y else None
    if f.value_y(g, y) == y:
        return None
    t = y
    while t:
        if t[-1] == 1:
            t = t[:-1]
        else:
            j = cross._first(
                lambda i, t=t: f.value_y(g, wy.step(t, i, check=False)) >= y
            )
            t = wy.step(t, j, check=False)
        a = f.value_y(g, t)
        if a <= y:
            return t if a == y else None
    return None


def _digits(total):
    if total == 0:
        yield ()
    for k in range(5, total + 1):
        for v in _digits(total - k):
            yield (k,) + v


def _proposals():
    n = 0
    while True:
        for tail in _digits(n):
            data = _node((4,) + tail, 0, 1)
            if data is not None:
                yield data[0].g[1]
        n += 1


@lru_cache(maxsize=16384)
def _degree(y, max_guesses):
    first = frame_y(y)
    if first is None:
        return None
    v = _attempt(first, y)
    if v is not None:
        return first, v
    seen = {first}
    for i, g in enumerate(_proposals()):
        if max_guesses is not None and i >= max_guesses:
            raise TimeoutError("有限层逆写备用枚举达到指定预算")
        if g in seen:
            continue
        seen.add(g)
        if f.compare(1, g, first) >= 0:
            continue
        t = _attempt(g, y)
        if t is not None:
            return g, t
    raise ArithmeticError("未找到有限层等级")


def degree_y(y, *, check=True, max_guesses=None):
    y = tuple(y)
    if check and (not wy.standard(y) or not is_epsilon(y)):
        raise ValueError("需要标准 ε 数")
    g = _degree(y, max_guesses)
    if check and g is not None:
        h, t = g
        if t >= y or f.value_y(h, t) != y:
            raise ArithmeticError("闭式程序重建失败")
    return g


class Unresolved(ValueError):
    pass


def reduce_to_points(bt, term, resolve=None, *, max_guesses=None):
    """仅对剩余点询问 resolve。假设条件见 fan_binary_y.md。"""
    original = tuple(term)
    if not (f.emb.bt_standard(original) if bt else wy.standard(original)):
        raise ValueError("需要标准项")
    used = {}

    @lru_cache(maxsize=32768)
    def translate(t):
        if not t:
            return ()
        parts = (blocks.split_bt if bt else blocks.split_y)(t, check=False)
        if len(parts) > 1:
            return (blocks.pack_y if bt else blocks.pack_bt)(
                tuple(translate(a) for a in parts)
            )
        d = ep.log_bt(t, check=False) if bt else ep.log_y(t)
        if d < t:
            return (
                oy.exp_omega(translate(d))
                if bt
                else ep.exp_bt(translate(d), check=False)
            )
        g = f.degree_bt(t) if bt else degree_y(t, check=False, max_guesses=max_guesses)
        if g is None:
            if resolve is None:
                raise Unresolved(t)
            used[t] = resolve(t)
            return used[t]
        h, u = g
        if u >= t or f.support(1, 0, h) >= t:
            raise ArithmeticError("支撑或下标未下降")
        grade = f.map_degree(h, translate)
        return (f.value_y if bt else f.value_bt)(grade, translate(u))

    answer = translate(original)
    if not (wy.standard(answer) if bt else f.emb.bt_standard(answer)):
        raise ArithmeticError("输出未通过标准性")
    return answer, tuple(sorted(used.items()))


def test():
    from low import bridge

    for y in (
        (1, 2, 4),
        (1, 2, 4, 7, 10),
        (1, 2, 4, 7, 10, 13),
        (1, 2, 4, 7, 11, 16, 22),
        (1, 2, 4, 7, 10, 13, 7, 10, 12, 15, 18, 21),
        (1, 2, 4, 8),
        (1, 3),
    ):
        b = bridge.to_BT(y)
        g = f.degree_bt(b)
        t = degree_y(y, max_guesses=0)
        if g is None:
            assert t is None
        else:
            assert t == (f.map_degree(g[0], bridge.from_BT), bridge.from_BT(g[1]))
        assert reduce_to_points(True, b, bridge.from_BT, max_guesses=0)[0] == y
        assert reduce_to_points(False, y, bridge.to_BT, max_guesses=0)[0] == b
        print(y, "outer" if t is None else "read")


if __name__ == "__main__":
    test()
