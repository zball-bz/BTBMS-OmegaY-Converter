"""直接三角矩阵、父链算法和巨大次数回读之间的交叉核验。"""

from full import polynomial_y as poly

from . import root_matrix as rm


def audit(limit=10):
    count = 0
    for k in range(1, limit + 1):
        for d in (0, 1, 2, 5, 17, 128, 10**12, 10**40):
            if not d:
                assert rm.product(k, d) == (0,) * k + (1,)
                continue
            actual = poly.product(k + 1, d)
            v = rm.product(k, d)
            assert all(
                sum(a * actual[i][j] for i, a in enumerate(v)) == int(j == k)
                for j in range(k + 1)
            )
            for lo in (0, d // 2, d - 1):
                assert all(
                    sum(
                        a * rm.run(i, lo, d)[j]
                        for i, a in enumerate(rm.product(k, lo))
                        if i >= j
                    )
                    == v[j]
                    for j in range(k + 1)
                )
            count += 1
    return count


if __name__ == "__main__":
    print(audit())
