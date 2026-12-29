"""对角上端点的首个非空高度带，见 pure_degree.md。"""
from __future__ import annotations

from full import grades
from low.native_bt import bt_step
from .cnf_upper import left


def group_limit(exponents):
    """返回最高次数，及每一列最多可有多少枚这样的纯槽。"""
    if not exponents or exponents[0] == 0 or any(a < b for a,b in zip(exponents,exponents[1:])):
        raise ValueError("输入需为含正次项的弱降指数串")
    d = exponents[0]
    return d, exponents[:-1].count(d)


def pure(code, d, count):
    for column in code:
        if sum(e == d for _, (e, _) in column) > count:
            return False
        for _, (e, body) in column:
            if e > d or (e == d and body) or not pure(body, d, count):
                return False
    return True


def test():
    import random
    import itertools
    rng = random.Random(170331)
    seen = set()
    tests = 0
    for l in range(1, 5):
        for values in itertools.combinations_with_replacement(range(4), l):
            if not values[-1]:
                continue
            vec = values[::-1]
            d, count = group_limit(vec)
            root = left(vec)
            for _ in range(50):
                u = root
                for depth in range(16):
                    g = grades.encode(u, check=False)
                    assert pure(g, d, count), (vec, u)
                    seen.add(g)
                    if not u or len(repr(g)) > 4500:
                        break
                    n = rng.choices(range(3), weights=(5, 4, 2))[0]
                    v = bt_step(u, n)
                    assert grades.encode(v, check=False) == grades.step(g, n)
                    tests += 1
                    u = v
    print(f"通过 {tests} 次原生取支，遇到 {len(seen)} 个不同项。")


if __name__ == "__main__":
    test()
