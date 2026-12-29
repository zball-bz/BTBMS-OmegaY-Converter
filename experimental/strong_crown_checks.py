"""相对标准强词的直接冠与原生正规化核对。"""

from itertools import product
from random import Random

from full import strong as st
from full import weak_y as wy
from full.normal_y import normalize

from . import strong_crown as c


def small(first=15, limit=11, count=4):
    for i in range(4, first + 1):
        for n in range(count + 1):
            for rest in product(range(4, limit + 1), repeat=n):
                yield (1, 2, i) + rest


def longer(num=12000, seed=7815):
    rng = Random(seed)
    for _ in range(num):
        t = (1, 2, rng.randint(4, 9))
        for _ in range(rng.randint(2, 16)):
            for _ in range(15):
                u = t + (rng.randint(4, min(77, t[-1] * 2 + 5)),)
                if st.standard(u):
                    t = u
                    break
            else:
                t += (4,)
        yield t


def audit(items):
    total = fours = short = 0
    for t in items:
        if not st.standard(t):
            continue
        p, j, keep = c.project(t, check=False)
        y = p if keep else p + t[1:]
        assert (
            y == normalize(t) and wy.standard(y) and c.open_crown(y, check=False) == t
        )
        total += 1
        short += int(keep)
        fours += int(j < len(t) and t[j] == 4)
    return total, fours, short


if __name__ == "__main__":
    print(audit(small()))
    print(audit(longer()))
