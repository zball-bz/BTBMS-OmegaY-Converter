"""在多父 J/裸上盖的末笔依次下降，末高可引用先前的父。见同名说明。"""

from __future__ import annotations

from itertools import groupby

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from full.ordinal_y import thin

from . import mixed_parents as mp
from .chain_probe import _delta, _direct
from .j_exterior import _mixed, _path
from .j_grade_names import _crop
from .j_mixed_rows import _write
from .j_suffix import _mode
from .j_trees import price
from .reverse_open import _need


class _Locations(mp._Writer):
    def __init__(self, wrapper, x):
        super().__init__(wrapper, None)
        self.x = x
        self.positions = {0: 1}

    def tokens(self, p, r, ts, pos):
        # 同父的 renew 可以再变实际锚，早名仍取最后一次进入这个父时的点。
        if r and ts and mp._last(ts).x == self.x:
            self.positions[r] = p
        return super().tokens(p, r, ts, pos)


def _locate(b):
    f = mp._forest(b)
    split = next((j for j, t in enumerate(f) if t.groups[0].anchor == 0), len(f))
    w = _Locations(bool(split), len(b) - 1)
    if split:
        due = w.run(1, 0, f[:split], {})
        if due:
            w.root(*due)
    if split < len(f):
        due = w.tokens(0, 0, f[split:], {})
        if due:
            w.root(*due)
    u = mp.decode(w.W)
    _need(
        u[:2] == (1, 2) and wy.rows(u, check=False) == tuple(w.W),
        "上盖初始点或行父复写有误",
    )
    return u, w.positions


def _pack(b, levels, tail):
    """levels 最后一个数字给出尾高所在的次数。其余数字各代表一笔 L。"""
    x = len(b) - 1
    p = b[-1][-1][0]
    extra = tuple((p, _delta(x) * d) for d in levels[:-1])
    return b[:-1] + (b[-1][:-1] + extra + ((p, tail),),)


def _make(b, levels, q):
    x = len(b) - 1
    tail = _delta(x) * (levels[-1] - 1) + (((x, ()), (q, ())),)
    return _pack(b, levels, tail)


def _upper(t, d):
    x = len(t) - 1
    c = t[-1]
    p = c[-1][0]
    first = len(c) - 1
    while first:
        a, h = c[first - 1]
        if a != p or not h or h != _delta(x) * len(h):
            break
        first -= 1
    levels = tuple(len(h) for _, h in c[first:-1]) + (d,)
    _need(all(i >= j for i, j in zip(levels, levels[1:])), "双宿主的次数未按弱降排列")
    b = t[:-1] + (c[:first] + ((p, price(levels[0] + 1, x)),),)
    _need(bt_standard(b), "升回去的上盖并非真正标准式")
    return b, levels


def _phase(b, levels, q):
    u, pos = _locate(b)
    _need(q in pos and q in _path(b), "末名不在上盖首父链上")
    r = pos[q]
    root, _ = _mode(b, mp.invert(b))
    batches = tuple((d, len(tuple(c))) for d, c in groupby(levels))
    for i, (d, n) in enumerate(batches):
        h, a = wy.rows(u, check=False)[-1][-1]
        _need(h == wy.extend((), a, d + 1), "实锚的末标和所需次数不符")
        w = len(u) - 1 - a
        if i + 1 == len(batches):
            return u, root, a, w, r, d, n - 1
        u = _write(u, n, root, batches[i + 1][0] + 1)
        if r > a:
            r += n * w
    raise ValueError("末段不能为空")


def _open(b, levels, q):
    u, root, a, w, r, d, n = _phase(b, levels, q)
    if r <= a:
        p = _write(u, n, root, d)
        return list(wy.rows(p, check=False)), r

    t = a + n * w
    dest = r + (n + 1) * w
    g = wy.extend((), t, d)
    p = b[-1][-1][0]
    v = wy.step(u, n + 1, check=False)
    eta = wy.extend(g, dest, 0)
    in_row = (
        q <= p
        and q != b[-1][0][0]
        and any(h == eta for h, _ in wy.rows(v, check=False)[-1])
    )
    W = _crop(v, eta if in_row else g, wy.extend((), t + w, 0))
    if in_row:
        _direct(W, dest, g)
    elif q > p:
        _direct(W, len(W) - 1, g)
    return W, dest


def _encode(b, levels, q):
    W, dest = _open(b, levels, q)
    return normalize(_mixed(W, dest))


def pair(b, levels, q):
    """上盖的末笔 J_(d+1) 改成若干 L 和一笔 N(q)。levels 包含最后 N 所在的次数。"""
    levels = tuple(levels)
    _need(len(b) > 1 and b[-1] and bt_standard(b), "需要一个非平凡的标准上盖")
    _need(type(q) is int and q in _path(b), "没有这个末名")
    _need(
        levels
        and all(type(k) is int and k > 0 for k in levels)
        and all(i >= j for i, j in zip(levels, levels[1:])),
        "需要非空的弱降正次数串",
    )
    _need(b[-1][-1][1] == price(levels[0] + 1, len(b) - 1), "上盖末次数不符")
    t = _make(b, levels, q)
    _need(bt_standard(t), "所选末名在此处不合法")
    y = _encode(b, levels, q)
    _need(wy.standard(y), "生成词没有通过原生标准性检查")
    return t, y


def invert(t):
    """从标准 BT 读末尾的 N 高度及其前面的各档 L，生成候选标准 Y。"""
    t = tuple(t)
    x = len(t) - 1
    _need(x > 0 and t[-1] and bt_standard(t), "需要末列非空的标准 BT 表")
    _, h = t[-1][-1]
    _need(h and h[:-1] == _delta(x) * (len(h) - 1), "末笔没有以双宿主串开始")
    c = h[-1]
    _need(
        len(c) == 2 and c[0] == (x, ()) and not c[1][1] and c[1][0] < x,
        "末笔不以单一早名结束",
    )
    b, levels = _upper(t, len(h))
    return pair(b, levels, c[1][0])[1]


def _markers(y, rows):
    for i in range(1, len(rows) - 1):
        if not rows[i]:
            continue
        h, a = rows[i][-1]
        d = wy.degree(h)
        if (
            d
            and h == wy.extend((), a, d)
            and all(p == a for _, p in rows[i])
            and y[i + 1] >= 2 * y[i] - y[a]
        ):
            yield i, a, d


def _levels(v, rows, last):
    """last 是最终主列 F 的实位置。计算同一逻辑父上每一批的长度。"""
    h = rows[last][-1][0]
    t = wy.root(h)
    d = wy.degree(h)
    _need(d > 0 and len(h) == 2, "末主列没有正次自由标")
    jumps = _markers(v, rows)
    first = next(jumps, None)
    _need(first is not None, "没有主列入口")
    j, a, peak = first
    _need(j <= last and peak >= d, "入口已越过末主列或次数过低")
    k = j
    s = a
    m = peak
    out = ()
    for i, r, u in jumps:
        if i > last or m == d:
            break
        if u >= m:
            continue
        n, e = divmod(r - s, k - s)
        if n <= 0 or e:
            continue
        out += (m,) * n
        s, k, m = r, i, u
    n, e = divmod(t - s, k - s)
    _need(m == d and n >= 0 and e == 0, "末档没有对应的整批接缝")
    return out + (d,) * (n + 1), j, a, t + k - s


def _decode_heads(v, rows, last):
    """坐标 offset 对应第一档的实锚，end 对应最后一档再前进一份时的锚。"""
    levels, j, offset, end = _levels(v, rows, last)
    headers = [v[:j] + (v[j] + 1,)]
    if j == last and j >= 3:
        headers.append(v[: j - 2] + (v[j - 2] + 1, v[j] + 1))
    for header in headers:
        try:
            b = mp.predict(normalize(header))
            _need(
                b[-1] and b[-1][-1][1] == price(levels[0] + 1, len(b) - 1),
                "入口不是对应的上盖",
            )
            u, pos = _locate(b)
            a = wy.rows(u, check=False)[-1][-1][1]
            coords = {q: r - a + (end if r > a else offset) for q, r in pos.items()}
            yield b, levels, coords
        except (ValueError, IndexError, ArithmeticError, KeyError):
            continue


def _forms(y):
    """两个正当入口及一个虚根入口。末尾复写会排除选错的入口。"""
    i = next((j for j in range(1, len(y)) if y[j] == 2), None)
    _need(i is not None, "没有虚根入口")
    return dict.fromkeys(((1,) + y[i:], y, thin(y)))


def predict(y):
    """由实锚变化读各档长度，再查末名。完整复写不合就拒绝。"""
    y = tuple(y)
    _need(len(y) >= 5 and wy.standard(y), "需要标准 Y 词及完整末段")
    for v in _forms(y):
        try:
            rows = wy.rows(v, check=False)
            i = len(v) - 3
            _need(
                i > 1
                and rows[i]
                and len(rows[-1]) == 2
                and rows[-2]
                and rows[-2][0][1] == i
                and rows[-2][1:] == rows[i][1:]
                and rows[-1][0][1] == i + 1,
                "缺少末端两行混合孩子",
            )
            dest = rows[-1][1][1]
            for b, levels, coords in _decode_heads(v, rows, i):
                for q, r in coords.items():
                    if dest == r:
                        t = _make(b, levels, q)
                        if bt_standard(t) and invert(t) == y:
                            return t
        except (ValueError, IndexError, ArithmeticError, KeyError, StopIteration):
            continue
    raise ValueError("末段不能按任一有名分批公式读回")
