"""四列组低于内列两裸的覆盖。"""

from experimental.tri_cover import Cover as Base
from experimental.tri_cover import sample as do_sample
from experimental.triplet import raised, rep4
from full import weak_y as w


class Cover(Base):
    stride = 2


def make(d, n):
    y = w.step(raised(d), n, check=False)
    levels = (-2, -1) + tuple(j for j in reversed(range(n + 1)) for _ in range(4))
    return Cover(y, d, rep4(d, n), tuple(range(len(y))), levels, 0).check(True)


def sample(d, N=100, nmax=3, seed=741):
    return do_sample(d, N, nmax, seed, factory=make)


if __name__ == "__main__":
    import sys

    print(sample(*map(int, sys.argv[1:])))
