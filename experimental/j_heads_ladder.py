"""同一根的重复旧名。两个高度的原生步与显式数值。见 j_open_heads.md。"""

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step, parse_bt

from . import j_open_heads as heads

U = parse_bt("(0)(1^(2,1^(3)))")
V = (1, 3, 8, 9, 2, 5, 13, 21, 23, 5)
S = (1, 2, 5, 13, 21, 23, 5)


def block(j):
    b = 2 ** (j + 1)
    return b, 2 * b + 1, 4 * b + j + 5, 6 * b + 2 * j + 9, 7 * b + 2 * j + 9


def pair(r):
    if type(r) is not int or r < 2:
        raise ValueError("需要至少两枚旧名")
    g = ((), ((0, heads.height(1, 1, (0,) * r)),))
    y = (1, 3, 8, 9) + tuple(i for j in range(r) for i in block(j))
    return g, y


def audit(n=12):
    assert bt_standard(U) and wy.standard(V) and normalize(S) == V
    for r in range(2, n + 1):
        g, y = pair(r)
        assert bt_step(U, r) == g
        assert wy.step(V, r - 1) == y
        raw = wy.step(S, r - 1, check=False)
        assert normalize(raw) == y
        head, names, _ = heads._parse(g)
        assert heads._stage(head, names)[0] == raw
        assert heads.invert(g) == y and heads.predict(y) == g
    return n - 1


if __name__ == "__main__":
    print(audit())
