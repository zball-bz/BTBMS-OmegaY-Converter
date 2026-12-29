"""核对同胞的原生支和双方独立读回。"""

from full import weak_y as wy

from . import j_sibling_series as series


def audit(size=5, maximum=5):
    vals = {}
    for x in range(2, size + 1):
        for q in range(x):
            _, y, *_ = series._data(x, q)
            for n in range(maximum + 1):
                t, v = series.pair(x, q, n)
                assert series.invert(t) == v and series.predict(v) == t
                if n:
                    if q == x - 1:
                        assert v == wy.step(y, n)
                    elif not q:
                        assert wy.step(y, n - 1) < v < wy.step(y, n)
                    else:
                        assert wy.step(y, n) < v < wy.step(y, n + 1)
                vals[t] = v
    last = ()
    for t in sorted(vals):
        assert last < vals[t]
        last = vals[t]
    return len(vals)


if __name__ == "__main__":
    print(audit())
