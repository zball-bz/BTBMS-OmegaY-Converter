"""外层插入与根内下降的共尾性冲突。见 root_obstruction.md。"""

from full import double_code as dc
from full import strong as st
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step, parse_bt

from . import diagonal_lift as dl
from . import high_roots as arm


def lift(t, bt):
    code = dc.encode(bt, t)
    assert len(code) == 1
    z = (dl.put_bt if bt else dl.put_y)(code[0], 1)
    return dc.decode(bt, (z,))


D = parse_bt("(0)(1^(2,2))")
P = parse_bt("(0)(1^(2,2),1^(2,2))")
U = (1, 2, 5, 13, 21, 25)
V = (1, 2, 5, 15, 50, 85, 96)


def shifted(n):
    assert n >= 1
    return (
        (1, 2, 5)
        + tuple(x + 80 * i for i in range(n - 1) for x in (15, 50, 85))
        + ((94 + 80 * (n - 2),) if n > 1 else ())
        + (15, 25, 27)
    )


def audit(N=16):
    assert lift(D, True) == P and lift(U, False) == V
    first = bt_step(P, 1)
    for n in range(1, N + 1):
        b = bt_step(D, n)
        term = ((), P[-1][:1] + b[-1])
        assert bt_standard(term) and term < first
        revised = lift(b, True)
        assert bt_step(P, n - 1) < revised < bt_step(P, n)
        assert bt_standard(revised)
        y = arm.start(0, [n]).raw()
        z = shifted(n)
        assert st.standard(z) and lift(y, False) == z
        if n >= 2:
            assert wy.step(V, n - 2, check=False) < z < wy.step(V, n - 1, check=False)
    return N


if __name__ == "__main__":
    print(audit())
