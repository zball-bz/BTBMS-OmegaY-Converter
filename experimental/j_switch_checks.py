"""第一组含早名的末列。只核对原生语法和构造成功。"""

from full import weak_y as wy
from full.embedding import bt_standard

from .chain_probe import _delta, _one
from .j_branch_checks import _cores
from .j_exterior import _charge_name, _path
from .j_forest import _block, _charge, _code, _levels
from .j_switch import inverse


def examples():
    for b in _cores(5):
        d = _levels(b)
        if d[-1] < 2 or _code(d)[-2] != _block(d[-1])[1]:
            continue
        x = len(d)
        path = _path(b)
        p = path[-1]
        D = _delta(x)
        I = _one(x)
        J = _charge(x, p)[0][1]
        endings = ((), I, I + I, D, J) + tuple(_charge_name(x, s) for s in path)
        for s in path:
            for q in path[:-1]:
                for n in (0, 1):
                    for h in endings:
                        t = b[:-1] + (
                            ((p, D),) * n + ((p, _charge_name(x, s)), (q, h)),
                        )
                        if bt_standard(t):
                            yield t


def audit():
    n = 0
    for t in examples():
        assert wy.standard(inverse(t))
        n += 1
    return n


if __name__ == "__main__":
    print(audit())
