"""重读已换实头的外层。Y 端普通算术用 2、3 切分，首锚加整片上界直接反投。

保留原有的字母内部换算与 BT 原生操作，以比较两份独立的 Y 外层计算。
"""

from __future__ import annotations

from collections import Counter
from functools import lru_cache
from itertools import chain

from full import double_code as dc
from full import graft_y as gy
from full import strong as st
from full import template_self as sf
from full import template_y_weak_epsilon as ep
from full import weak_y as w

from . import graded_letters as g
from . import outer_direct as direct
from . import outer_y_reverse as anchor


@lru_cache(maxsize=8192)
def cap(t):
    """在 2 后添一枚 4，旧物按首锚重号；最后一位取紧前数的像再升一。"""
    if t[:2] != st.BASE or len(t) < 3 or min(t[2:]) < 5:
        raise ValueError("需要非底全高段")
    u = t[:-1] + (t[-1] - 1,)
    source = w.encode(u, check=False)
    cols = [(), (anchor.L,), (anchor.L, anchor.B)]
    for c in source[2:]:
        q = anchor.B if c[1] >= anchor.B else anchor.L
        cols.append((anchor.L, q) + tuple(w.moved(a, 1, 1) for a in c[1:]))
    v = w.decode(tuple(cols))[2:]
    return v[:-1] + (v[-1] + 1,)


@lru_cache(maxsize=8192)
def encode(t):
    if not st.standard(t):
        raise ValueError("需要相对标准强词")
    i = t.index(4) if 4 in t else len(t)
    blocks = direct.chunks(t, 4, i)
    if i == 2:
        return blocks
    head = cap(t[:i])
    if blocks and head < blocks[0]:
        return blocks
    return (head,) + blocks


@lru_cache(maxsize=8192)
def least(d):
    t = st.BASE + d
    A, P = w.packed(t, False)
    if not st._internal(t, A, P):
        raise ValueError("块内返回失败")
    S, J, u = anchor.material(d)
    if not st.standard(J) or not st.standard(u + d):
        raise ValueError(("最大材料未通过实际接入", d, S, J, u))
    return u


@lru_cache(maxsize=8192)
def decode(letters):
    if not letters:
        return st.BASE
    begin = least(letters[0])
    skip = int(begin != st.BASE and cap(begin) == letters[0])
    t = begin + tuple(chain.from_iterable(letters[skip:]))
    if not st.standard(t) or encode(t) != letters:
        raise ValueError("首锚反读未通过")
    return t


def node_y(d):
    start = d[0]
    i = d.index(start + 1) if start + 1 in d else len(d)
    body = (1,) + tuple(x - start + 1 for x in d[i:])
    e = direct.expand(direct.thin_log(body))
    f, kids = gy.children(d[:i])
    return dc.Node(f, tuple(map(node_y, kids)), e)


def pack_y(a):
    out = a.head
    for b in a.children:
        out = gy.star(out, pack_y(b))
    t = direct.thin(direct.cnf(a.exponent))
    return out + tuple(out[0] - 1 + x for x in t[1:])


class RecordFront(g.Front):
    """BT 的实际自返头，反向只写 Y 记录，在最后一次读数。"""

    def __init__(self):
        super().__init__(True, check=True)
        self.counts = Counter()

    def resolve(self, bt, h):
        from . import graded_record_write as writer

        if not bt or h >= g.BT:
            raise ValueError("自返头不在当前 BT 分段内")
        a = g._decode(h)
        t = g.inflate(a)
        if g.deflate(t) != a:
            raise ArithmeticError("实表反演不一致")
        letters = g.bread(g._encode(t))
        m = max((sf.index(True, v) + 1 for v in sf.leaves(True, h)), default=0)
        crossed = tuple(self.tree(z, m) for z in letters)
        y = writer.write(crossed)
        if g.yread(y) != crossed:
            raise ArithmeticError("严格记录反演不一致")
        self.counts["self"] += 1
        self.counts["positions"] += len(y)
        return y


class Outer:
    def __init__(self, bt, *, records=False):
        self.bt = bt
        self.front = RecordFront() if records and bt else g.get(bt, True)
        self.calls = Counter()
        self.value = lru_cache(maxsize=8192)(self._value)

    def _value(self, x):
        if not x:
            return ()
        self.calls["value"] += 1
        a = ep.cnf(x, "bt") if self.bt else direct.cnf(x)
        if not isinstance(a, ep.Atom):
            v = ep.rename_cnf(a, {e: self.value(e) for e in set(ep.leaves(a))})
            return direct.expand(v) if self.bt else ep.restore_cnf(v, "bt")
        self.calls["epsilon"] += 1
        w0 = dc.encode(True, x) if self.bt else encode(direct.strong(x))

        def lower(e):
            if e >= x:
                raise ArithmeticError("原生严格支撑未下降")
            return self.value(e)

        def walk(a):
            self.calls["heads"] += 1
            head = self.front.alphabet(a.head, lower)
            return dc.Node(
                head, tuple(walk(q) for q in a.children), self.value(a.exponent)
            )

        if self.bt:
            w1 = tuple(pack_y(walk(dc.tree(True, d))) for d in w0)
            return direct.crown(decode(w1))
        else:
            w1 = tuple(dc.pack(True, walk(node_y(d))) for d in w0)
            return dc.decode(True, w1)


def check(y, b, fy, fb, st):
    z = fy.value(y)
    if z != b:
        raise ArithmeticError(("alternative Y", y, b, z))
    u = fb.value(b)
    if u != y:
        raise ArithmeticError(("alternative BT", u, b, y))
    c = direct.cnf(y)
    if c != ep.cnf(y, "y") or direct.expand(c) != y:
        raise ArithmeticError("普通分解或重装不符")
    for atom in set(ep.leaves(c)):
        t = direct.strong(atom)
        letters = encode(t)
        if letters != dc.encode(False, t) or decode(letters) != t:
            raise ArithmeticError("Y 首帽的直接重装与原分列不符")
        for d in letters:
            h = node_y(d)
            if h != dc.tree(False, d) or pack_y(h) != d:
                raise ArithmeticError("双裸树与实际字母不符")
            if least(d) != dc.least(False, d):
                raise ArithmeticError("按首锚与弱区读出的最小前缀不符")
            st["blocks"] += 1
    st["terms"] += 1


def verify(items, records=True):
    fy, fb = Outer(False), Outer(True, records=records)
    st = Counter()
    for y, b in items:
        try:
            check(y, b, fy, fb, st)
        except Exception:
            import sys

            print("failed", y, file=sys.stderr, flush=True)
            raise
    return st, fy.calls, fb.calls, getattr(fb.front, "counts", {})


def from_y(items):
    return verify((y, g.predict(y)) for y in items)


def from_bt(items):
    return verify((g.invert(b), b) for b in items)


def words(d=5, n=500, width=9, seed=811):
    from .high_slice_checks import cases

    return from_y(cases(d, width, n, seed, False))


def table(d=3, n=150, seed=85, atoms=14):
    from .grade_gap_checks import raw

    return from_bt(raw(d, n, seed, atoms))


def small(n=5, m=8):
    from .all_y_checks import tree

    return from_y(tree((), n, m))


def split_check(a, n=6, maximum=11):
    from .all_y_checks import tree

    if a < 1 or a > maximum or n < 2:
        raise ValueError
    return from_y(tree((1, a), n, maximum))


def audit(y, b):
    """加核一次实际结果。外层普通算术、首字母锚、末款恢复采用不同实现。"""
    st, fy, fb, pieces = verify([(tuple(y), tuple(b))], records=True)
    from full import grade_order_y as record

    from . import grade_gap_colours as colour
    from . import grade_gap_marks as marker
    from . import grade_pair as pair

    info = colour.colours(b, verify=True)
    used = pair.levels(record.encode(y))
    if info.records != used:
        raise ArithmeticError("BT 公用路径给出的记录次数不符")
    ban = tuple(marker.blocked(y))
    if info.marks != set(ban):
        raise ArithmeticError("升档分界在两侧不一致")
    return dict(
        outer_y="matched",
        outer_bt="matched",
        letter_blocks=st["blocks"],
        record_heads=pieces["self"],
        record_positions=pieces["positions"],
        records=sorted(used),
        amounts=sorted(info.bt),
        barriers=ban,
        proof="experimental/outer_alternative.md",
    )


if __name__ == "__main__":
    import sys

    name, *args = sys.argv[1:]
    print(
        {"split": split_check, "words": words, "table": table, "small": small}[name](
            *map(int, args)
        )
    )
