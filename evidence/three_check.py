"""枚举三位候选，在完整次序中检查原生标准性、严格性、回读及地址末界。"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from experimental import three_digits as td
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import show_bt


def _test(args):
    n, lo, hi, native, diag = args
    if diag:
        from experimental import all_degrees
    previous = td.predict((1, n)) if lo == 1 else td.predict((1, n, lo - 1))
    c = Counter()
    for u in range(lo, hi + 1):
        y = 1, n, u
        b = td.predict(y)
        if not previous < b < td.predict((1, n + 1)):
            raise AssertionError(("次序", y, show_bt(b)))
        if td.invert(b) != y:
            raise AssertionError(("逆向", y, show_bt(b)))
        if native and not (wy.standard(y) and bt_standard(b)):
            raise AssertionError(("标准性", y, show_bt(b)))
        if diag:
            other = all_degrees.predict(y, check=False)
            if other != b:
                raise AssertionError(("另一算法", y, show_bt(b), show_bt(other)))
            c["cross"] += 1
        c["pairs"] += 1
        previous = b
    return c


def run(nmax=10, jobs=1, native=True, diag=False):
    if nmax < 1 or jobs < 1:
        raise ValueError("界必须为正")
    chunks = []
    for n in range(1, nmax + 1):
        z = td.maximum(n)
        if wy.standard((1, n, z + 1)) or not wy.standard((1, n, z)):
            raise AssertionError(("界", n, z))
        if td.invert(td.predict((1, n))) != (1, n):
            raise AssertionError(("二位", n))
        for lo in range(1, z + 1, 96):
            chunks.append((n, lo, min(z, lo + 95), native, diag))
    c = Counter()
    with ProcessPoolExecutor(jobs) as pool:
        for part in pool.map(_test, chunks):
            c += part
    return dict(c)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--nmax", type=int, default=10)
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument(
        "--fast", action="store_false", dest="native", help="只核对上下界、次序和回读"
    )
    p.add_argument("--diag", action="store_true", help="另用高次定价器逐项核对")
    print(run(**vars(p.parse_args())))
