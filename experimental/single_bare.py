"""一枚外名后一裸的严格上方界，及未证明的内侧候选。"""

from full import weak_y as w
from full.normal_y import normalize


def upper(d):
    return 1, 2, d + 5, d + 8, d + 13


def candidate(d):
    """只给研究候选，不是等秩声明。"""
    return 1, 2, 4, d + 9, d + 14, d + 17, d + 14


def lower_witness(d, k):
    if type(k) is not int or k < 1 or type(d) is not int or d < 0:
        raise ValueError("k 应为正整数，d 非负")
    old = tuple(w.extend((), i, 0) for i in range(k + 1))
    table = [old[:j] for j in range(k + 2)]
    p = k + 1
    H = w.extend((), p, d + 1)
    U = w.extend((), p, 1)
    table.extend((old + (H,), old + (U, old[0]), old + (U, old[0], old[-1])))
    return w.decode(tuple(table), check=False)


def check(d, k):
    v = lower_witness(d, k)
    y = upper(d)
    x = w.step(y, k + 1, check=False)[: 4 + 3 * k]
    f = w.encode(x, check=False)
    _, pr = w._unpack(x, False)
    pr.append(w._profile(pr, f[-1], x[-1]))
    assert len(f) == 4 + 3 * k
    s = 1 + 3 * k
    full = tuple(f[-1]) + (w.extend((), s, 0),)
    alt = full[:-1] + (w.extend((), s - 3, 0),)
    assert w._save(pr, alt, check=True) < w._save(pr, full, check=True)
    assert normalize(v) < normalize(y)
    assert normalize(candidate(d)) == (
        1,
        d + 3,
        d + 4,
        2,
        d + 5,
        d + 8,
        d + 10,
        4,
        d + 9,
        d + 14,
        d + 17,
        d + 14,
    )


if __name__ == "__main__":
    for i in range(4):
        for j in range(1, 7):
            check(i, j)
