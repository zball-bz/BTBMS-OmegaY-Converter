"""正号旧根的共同区间和两套原生步。"""

from itertools import combinations_with_replacement

from full import calibrated, strong
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step, parse_bt

from . import root_levels as lv
from . import root_public as pub
from . import root_release as rel
from . import strong_crown as crown


def check(P, p, k, amount=2, full=True):
    b = pub.Public(P, p, k)
    t = b.bt()
    y = b.raw()
    assert bt_standard(t) and strong.standard(y)
    assert pub.read_bt(t) == pub.read_raw(y) == (b, None, None)
    assert pub.to_y(t) == b.y()
    cases = {t: y}
    for n in range(amount):
        a, v = b.branch(n)
        assert bt_step(t, n) < a < bt_step(t, n + 1)
        assert wy.step(y, n, check=False) == v
        for arg in (
            None,
            lv.I,
            lv.I * 2,
            lv.I * 3,
            parse_bt("(0)(1)"),
            parse_bt("(0)(1,1)"),
        ):
            q = b.insert_bt(n, arg)
            w = b.insert_raw(n, rel.to_y(arg) if arg else None)
            assert strong.standard(w) and bt_standard(q)
            assert pub.read_raw(w)[:2] == (b, n)
            z = pub.to_y(q, check=False)
            assert z == crown.crown(w, check=False) and pub.to_bt(z, check=False) == q
            if full:
                assert wy.standard(z) and calibrated.compatible(z, q)
            cases[q] = w
    ys = [cases[q] for q in sorted(cases)]
    assert all(a < b for a, b in zip(ys, ys[1:]))
    return cases


def audit(grade=2, width=2, depth=2, copies=2, amount=2, *, full=True):
    whole = {}
    count = 0
    for n in range(1, width + 1):
        for seq in combinations_with_replacement(range(1, grade + 1), n):
            P = tuple(reversed(seq))
            for p in range(1, depth + 1):
                for k in range(1, copies + 1):
                    batch = check(P, p, k, amount, full)
                    count += 1
                    assert whole.keys().isdisjoint(batch)
                    whole.update(batch)
    ys = [whole[q] for q in sorted(whole)]
    assert all(a < b for a, b in zip(ys, ys[1:]))
    return count, len(whole)


if __name__ == "__main__":
    print(audit())
