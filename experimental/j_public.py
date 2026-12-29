"""纯 J 树前缀，末列多父的逆向候选。见 j_public.md。"""

from itertools import groupby

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize

from .chain_probe import _delta, _direct
from .j_exterior import _copy_once, _early, _mixed, _path
from .j_exterior import inverse as one_parent
from .j_forest import _charge, _code, _levels
from .j_prices import _auxiliary, _body, _decode, _inside, _rows
from .reverse_open import _need
from .shift_y import concatenate, following


def _read(c, x, final):
    p = c[0][0]
    if final and c == _charge(x, p):
        return p, 0, (), 0, "J"
    n = 0
    while n < len(c) and c[n][1] == _delta(x):
        n += 1
    names = []
    for _, h in c[n:]:
        if (
            len(h) != 1
            or len(h[0]) != 2
            or h[0][0] != (x, ())
            or h[0][1][1]
            or h[0][1][0] >= x
        ):
            break
        names.append(h[0][1][0])
    _need(not names or final, "中间组的带名费用尚未处理")
    end = len(c)
    while end > n + len(names) and not c[end - 1][1]:
        end -= 1
    inside = tuple(_inside(h, x) for _, h in c[n + len(names) : end])
    _need(all(t and bt_standard(t) for t in inside), "内部森林没有通过原生检验")
    bodies = tuple(_body(t, inverse(t)) for t in inside)
    return p, n, bodies, len(c) - end, tuple(names)


def _advance(W, n, bodies, bare, first, final):
    # 已有向阶段根 a+n·w 直付到一次标的主列。若还要继续，最后装入空词占位。
    _auxiliary(W)
    v = _decode(W)
    if not final or bare:
        bodies = bodies + ((),)
    z = concatenate(v[:-1], v[-1], bodies)
    if final and not bare:
        return z
    count = bare - int(final) - int(first and n == 0 and len(bodies) == 1)
    _need(count >= 0, "本段的裸槽数不足以换父")
    return wy.step(z, count, check=False)


def _finish(y, a, n, q, earlier, names, bodies, bare):
    """从已经换父的上盖付末组。一枚 Δ 终结，或若干早名后可以再有闭段。"""
    w = len(y) - 1 - a
    b = a + n * w
    target = names[0] if names else None
    _need(all(s in earlier for s in names), "末名不在已开出的首父链")
    final = len(names) == 1 and not bodies and not bare
    if final and target == 0:
        W = list(wy.rows(wy.step(y, n, check=False), check=False))
        _direct(W, b, wy.extend((), b, 1))
        return _mixed(W, 3)
    if not names:
        b -= w
    g = wy.extend((), b, 1)
    W = list(wy.rows(wy.step(y, n + int(bool(names)), check=False), check=False))
    x = len(W) - 1
    coords = {s: b + w + r for s, r in earlier.items()}
    exposed = bool(names) and target <= q
    if exposed and (final or target < q):
        s = target if final else min(r for r in earlier if r > target)
        dest = coords[s]
        stop = wy.extend(g, dest, 0)
    else:
        dest = x
        stop = g
    j = next((j for j, (h, p) in enumerate(W[-1]) if h == stop), None)
    _need(j is not None, "终端恢复行不在本份末列中")
    W[-1] = W[-1][: j + 1]
    _direct(W, dest, g)
    if not names:
        return _mixed(W, x)
    if final:
        return _mixed(W, coords[target])
    remaining = names[int(exposed) :]
    for i, s in enumerate(remaining):
        done = i + 1 == len(remaining) and not bodies and not bare
        v = _mixed(W, 3 if done and not s else coords[s])
        if done:
            return v
        if not i:
            v, D = _copy_once(W, 3)
            coords = {r: j + D for r, j in coords.items()}
        gap, _ = following(v[:-2], v[-2])
        W = list(wy.rows(v + gap, check=False))
    _auxiliary(W)
    t = _decode(W)
    raw = concatenate(t[:-1], t[-1], bodies + (((),) if bare else ()))
    if not bare:
        return raw
    u = wy.step(raw, bare - 1, check=False)
    return u if q else u[:-1] + (u[-1] - 1,)


def inverse(t):
    """输入标准 BT。仅尝试文中的语法，返回候选标准 Y。"""
    _need(bt_standard(t), "需要上界以内的标准 BT 项")
    if not t or not t[-1]:
        return one_parent(t)
    x = len(t) - 1
    groups = tuple(tuple(g) for _, g in groupby(t[-1], key=lambda pair: pair[0]))
    if len(groups) == 1:
        return one_parent(t)
    p = groups[0][0][0]
    top = t[:-1] + (_charge(x, p),)
    _need(bt_standard(top), "无纯树上盖")
    levels = _levels(top)
    path = _path(top)
    parents = tuple(g[0][0] for g in groups)
    _need(
        all(a in path for a in parents)
        and all(q > r for q, r in zip(parents, parents[1:])),
        "各父须沿同一条首父链向根退回",
    )
    _need(levels[-1] >= 2, "多父的首个付款点不能是空根")
    earlier = {0: 0}
    for q in path[1:]:
        # 费用指向当前阶段的锚，首父链上的其它位置用相对号。
        earlier[q] = _early(levels, 3, 0, q) - 3 - (len(_code(levels)) - 4)
    y, a = (), -1
    for k, c in enumerate(groups):
        final = k + 1 == len(groups)
        current, n, bodies, bare, kind = _read(c, x, final)
        if k == 0:
            W, _, _ = _rows(levels, p, n, 0)
            a = W[-1][-1][1]
        else:
            if kind == "J":
                return normalize(y)
            if final and (kind or not bodies and not bare):
                return normalize(_finish(y, a, n, current, earlier, kind, bodies, bare))
            width = len(y) - 1 - a
            W = list(wy.rows(wy.step(y, n, check=False), check=False))
            a += n * width
            _direct(W, a, wy.extend((), a, 1))
        z = _advance(W, n, bodies, bare, k == 0, final)
        if final:
            return normalize(z)
        W = list(wy.rows(z, check=False))
        lam = W[-1][-1][0]
        a = wy.root(lam)
        _need(lam == wy.extend((), a, 0), "换父位置不是根的底行")
        q = groups[k + 1][0][0]
        W[-1] = W[-1][:-1] + ((lam, a + earlier[q]),)
        if k == 0 and levels[-1] == 2 and n == 0 and not bodies and bare == 1:
            # 深度一的非叶有两个实际位置。只付一裸时用前一位置 6。
            mate = max(j for j in range(a + 1, len(z) - 1) if z[j] == 6)
            W[-1] = ((W[-1][0][0], mate), W[-1][-1])
            if x == p + 1:
                W.pop(-2)
        _direct(W, a, wy.extend((), a, 2))
        y = _decode(W)
    raise AssertionError("末列必须有付款组")
