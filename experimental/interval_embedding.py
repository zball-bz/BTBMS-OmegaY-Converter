"""保留所有对角区间的全域嵌入。严格保序，有空隙，见 interval_embedding.md。"""

from __future__ import annotations

from dataclasses import dataclass
from full import weak_y as wy
from full.embedding import LIMIT, bt_standard
from low.native_bt import _copy, bt_step
from . import cnf_upper as cnf
from .strong_anchors import K


def _symbol(h, x):
    if not h:
        return (0, 0)
    if h[-1] == K(x, x)[0]:
        return (2 * len(h), 0)
    return (2 * len(h) - 1, h[-1][1][0])


def _height(letter, x):
    c, p = letter
    return K(x, x) * (c // 2) + (K(x, p) if c % 2 else ())


def _rise(v, z):
    while v and v[-1] < z:
        v = v[:-1]
    return v + (z,)


def _control(t, b, l):
    """第 0 列作公共根。Y 的第 i 列对应 BT 的 i+1 列。"""
    a, seam, root = wy.cut(t)
    if root < 0:
        return None
    x = len(t)
    ps = tuple(cnf.summary(c) for c in a)
    w = cnf._shift(cnf.price(max(seam[root:]), ps, l), 0, 1)
    v = ()
    for j, (p, h) in enumerate(b[-1]):
        u = _rise(v, _symbol(h, x))
        if u > w:
            k = 0
            while k < len(v) and v[k] == w[k]:
                k += 1
            q = b[-1][:j] + tuple((p, _height(z, x)) for z in w[k:])
            return b[:-1] + (q + ((root + 1, ()),),)
        v = u
    raise ValueError("当前表未覆盖所需的末位查询")


def _join(prefix, label):
    return prefix + _copy(label, 0, len(prefix))


def _least(predicate):
    if predicate(0):
        return 0
    lo, hi = 0, 1
    while not predicate(hi):
        lo, hi = hi, hi * 2
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if predicate(mid):
            hi = mid
        else:
            lo = mid
    return hi


@dataclass(frozen=True)
class Frame:
    word: tuple
    label: tuple
    history: tuple
    height: tuple

    def image(self):
        return _join(self.history, self.label)

    def control(self):
        return _control(self.word, self.label, self.height)

    def child(self, control, n):
        y = wy.step(self.word, n, check=False)
        b = self.label[:-1] if control is None else bt_step(control, n)
        assert len(b) == len(y) + 1 and b < self.label
        return Frame(y, b, _join(self.history, b), self.height)


def _root(l, n):
    y = wy.step(cnf.y_diagonal(l + (0,)), n)
    return Frame(y, cnf.bt_diagonal(l, len(y) + 1), (), l)


def _trace(y, l):
    upper = cnf.y_diagonal(l + (0,))
    n = _least(lambda j: wy.step(upper, j, check=False) >= y)
    f = _root(l, n)
    while y < f.word:
        c = f.control()
        k = _least(lambda j: wy.step(f.word, j, check=False) >= y)
        f = f.child(c, k)
    if f.word != y:
        raise ValueError("未到达输入词")
    return f


def embed(y):
    """区间首点按 CNF 上界，内部按真实下降历史编码。"""
    y = tuple(y)
    l = cnf.height(y)
    if not l:
        return ((),) * len(y)
    if y == cnf.y_diagonal(l):
        return cnf.left(l)
    return _trace(y, l).image()


def left(y):
    """严格下方像的序位上确界。直接后继返回前驱的像。"""
    y = tuple(y)
    l = cnf.height(y)
    if not y:
        return ()
    if y[-1] == 1:
        return embed(y[:-1])
    if y == cnf.y_diagonal(l):
        return cnf.left(l)
    f = _trace(y, l)
    return _join(f.history, f.control())


def _run(b, l):
    target = cnf.word(l)
    n = 0
    for i, c in enumerate(b[1:], 1):
        if not all(p == i - 1 for p, h in c):
            break
        if tuple(_symbol(h, i) for p, h in c) != target:
            break
        n += 1
    return n


def _block_sizes(b):
    q = [i for i, c in enumerate(b) if not c]
    if not q or q[0] != 0:
        raise ValueError("没有空根")
    return tuple(v - u for u, v in zip(q, q[1:] + [len(b)]))


def inverse(b):
    """有限像判定。用首段长度及各个独立块宽度还原支号，最后重算整个像。"""
    b = tuple(b)
    if not any(b):
        return (1,) * len(b)
    l = cnf.bt_height(b, check=False)
    if not l:
        raise ValueError("零层只接受独立空根")
    if b == cnf.left(l):
        return cnf.y_diagonal(l)
    z = _run(b, l)
    n = z - len(l) - int(z == len(b) - 1)
    if n < 1:
        raise ValueError("起始对角段过短")
    y = _root(l, n).word
    sizes = _block_sizes(b)
    for size in sizes[:-1]:
        x = len(y) - 1
        a = wy.bad_root(wy.encode(y)[-1])
        if a < 0:
            j, r = 0, size - len(y)
        else:
            j, r = divmod(size - len(y), x - a)
        if r or j < 0:
            raise ValueError("块宽不能由一次真实下降产生")
        y = wy.step(y, j)
    if embed(y) != b:
        raise ValueError("不在区间嵌入的像内")
    return y


def ceiling(b, *, check=True):
    """使 embed(y)≥b 的最小标准 y。默认先检查 b 为真正标准项。"""
    b = tuple(b)
    if b >= LIMIT or check and not bt_standard(b):
        raise ValueError("只接受题设初段的标准 BT 项")
    if not any(b):
        return (1,) * len(b)
    l = cnf.bt_height(b, check=False)
    if not l:
        raise ValueError("零层必须只有空根")
    floor = cnf.y_diagonal(l)
    if b <= cnf.left(l):
        return floor
    n = max(1, _run(b, l) - len(l) - 1)
    f = _root(l, n)
    if f.image() < b:
        n += 1
        f = _root(l, n)
    if n > 1:
        floor = _root(l, n - 1).word
    while True:
        if f.word[-1] == 1:
            if f.word[:-1] <= floor:
                return f.word
            nxt = f.child(None, 0)
            if nxt.image() < b:
                return f.word
            f = nxt
            continue
        c = f.control()
        if _join(f.history, c) <= b:
            return f.word

        def enough(j):
            w = wy.step(f.word, j, check=False)
            return w > floor and f.child(c, j).image() >= b

        j = _least(enough)
        if j:
            floor = max(floor, wy.step(f.word, j - 1, check=False))
        f = f.child(c, j)


def _terms(prefix, width, digit):
    yield prefix
    if len(prefix) == width:
        return
    for i in range(1, digit + 1):
        w = prefix + (i,)
        if not wy.standard(w):
            break
        yield from _terms(w, width, digit)


def main(width=4, digit=4, native=1):
    last = None
    count = 0
    for w in _terms((), width, digit):
        b, p = embed(w), left(w)
        assert inverse(b) == w and ceiling(b, check=False) == w
        if w and w[-1] > 1:
            assert ceiling(p, check=False) == w
        if last is not None:
            assert last < b and last <= p
        if native:
            assert bt_standard(b) and bt_standard(p)
        if w:
            assert cnf.bt_height(b, check=False) == cnf.height(w)
        count += 1
        last = b
    print("已核对", count, "个标准词的区间、次序、直接逆、左极限和最小覆盖。")


if __name__ == "__main__":
    import sys
    main(*(int(x) for x in sys.argv[1:]))
