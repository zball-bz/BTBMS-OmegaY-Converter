"""分段累计和逐行枚举的独立比对，包含非标准原始词。"""

import argparse
from collections import Counter
from random import Random

from full import mass_y as fast
from full import weak_y as wy


def check(n=1800, seed=17):
    r = Random(seed)
    c = Counter()
    for k in range(n):
        y = (1,) + tuple(r.randint(1, 18) for _ in range(r.randrange(1, 7)))
        if k % 2:
            y = wy.step((1, r.randint(2, 9)), r.randint(1, 4))
        table, p = wy._unpack(y + (1,), False)
        other, q = fast.unpack(y + (1,))
        if table != other or wy.standard(y) != fast.standard(y):
            raise AssertionError(("列", y))
        c["words"] += 1
        addresses = list({h for col in table for h in col if h})
        for i, (a, b) in enumerate(zip(p, q, strict=True)):
            if len(y) > 3 and i + 2 < len(y) and r.random() < 0.75:
                continue
            if b._all()[1] != (a.sums[-1] if a.sums else 0):
                raise AssertionError(("总质量", y, i))
            for h in r.sample(a.available, min(5, len(a.available))):
                if b.mass(h) != a.mass(h):
                    raise AssertionError(("累计", y, i, h))
                c["mass"] += 1
            for h in r.sample(addresses, min(3, len(addresses))):
                for strict in (False, True):
                    if a.floor(h, strict=strict) != b.floor(h, strict=strict):
                        raise AssertionError(("截断", y, i, h, strict))
                    c["floor"] += 1
            for _ in range(3):
                j = r.randint(1, b._all()[1] + 5)
                if a.take(j) != b.take(j):
                    raise AssertionError(("反向", y, i, j))
                c["take"] += 1
        m = r.randint(1, 2)
        if len(y) < 5 or k % 2:
            if wy.step(y, m, check=False) != fast.step(y, m, check=False):
                raise AssertionError(("复制", y, m))
            c["step"] += 1
    return dict(c)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--count", type=int, default=1800)
    p.add_argument("--seed", type=int, default=17)
    args = p.parse_args()
    print(check(args.count, args.seed))
