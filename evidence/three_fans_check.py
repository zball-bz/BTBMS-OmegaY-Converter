"""检查至多三位词和一步后裔。保留上界格与下一档的共同端点。"""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from experimental import three_digits as td
from experimental import three_fans as tf
from full import mass_y as wy
from full import weak_y as explicit
from full.embedding import bt_standard
from low.native_bt import bt_step


def _audit(job):
    n, begin, end, m, native, diag = job
    c = Counter()
    for i in range(begin, end):
        y = (1, n, i) if i else (1, n)
        b = td.predict(y)
        pr = pb = ()
        last = wy.step(y, m)
        for j in range(m + 1):
            s = wy.step(y, j)
            t = tf.branch(y, j)
            if not (tf.predict(s) == t and tf.invert(t) == s and s == last[: len(s)]):
                raise AssertionError(("回读", y, j, s, t))
            if j and y[-1] > 1:
                if not (pr < s < y and pb < t < b):
                    raise AssertionError(("递增", y, j))
                if i:
                    if not bt_step(b, j - 1) < t <= bt_step(b, j + 2):
                        raise AssertionError(("支界", y, j))
                    lower = td.predict((1, n, i - 1))
                    if not (
                        (s == (1, n, i - 1) and t == lower)
                        or (s > (1, n, i - 1) and t > lower)
                    ):
                        raise AssertionError(("共端", y, j))
                elif n > 2:
                    if not (
                        t <= bt_step(b, j - 1) and (j == 1 or bt_step(b, j - 2) < t)
                    ):
                        raise AssertionError(("二位支", y, j))
            if n <= 7 and j <= 5:
                if explicit.step(y, j) != s:
                    raise AssertionError(("原生支", y, j))
                c["same_as_explicit"] += 1
            if native and not (wy.standard(s) and bt_standard(t)):
                raise AssertionError(("标准性", y, j))
            if diag:
                from experimental.all_degrees import predict

                if t != predict(s, check=False):
                    raise AssertionError(("诊断器不同", y, j))
            pr = s
            pb = t
            c["cases"] += 1
    return c


def check(nmax=7, through=4, jobs=1, native=False, diag=False):
    if min(nmax, jobs) < 1 or through < 0:
        raise ValueError("参数越界")
    tasks = []
    for n in range(2, nmax + 1):
        stop = td.maximum(n) + 1
        for q in range(0, stop, 12):
            tasks.append((n, q, min(q + 12, stop), through, native, diag))
    c = Counter()
    with ProcessPoolExecutor(jobs) as pool:
        for r in pool.map(_audit, tasks):
            c += r
    return dict(c)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--nmax", type=int, default=7)
    p.add_argument("--through", type=int, default=4)
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument("--native", action="store_true")
    p.add_argument("--diag", action="store_true")
    print(check(**vars(p.parse_args())))
