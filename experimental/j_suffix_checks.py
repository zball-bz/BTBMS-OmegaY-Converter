"""含裸树边时的末列扩展及合并次序检查。"""

from itertools import product

from full.embedding import bt_standard

from . import graded_trees as graded
from . import j_suffix as suffix
from .j_mixed_rows_checks import _paths
from .j_trees import price


def terms(b):
    yield b
    d = len(b[-1][-1][1]) - 1
    if d >= 1:
        for levels, mode in [
            ((d,), "L"),
            ((d, d), "L"),
            ((d, 1), "J"),
            ((d, 1, 1), "J"),
            ((d, 0), "L"),
            ((d, 0, 0), "L"),
        ]:
            yield suffix._attach(b, levels, mode)


def examples(size, grade):
    for path in _paths(size):
        for levels in product(range(grade + 1), repeat=len(path)):
            b = ((),) + tuple(
                ((p, price(d, i) if d else ()),)
                for i, (p, d) in enumerate(zip(path, levels), 1)
            )
            try:
                graded.shape(b)
            except graded.Outside:
                continue
            if bt_standard(b):
                yield from terms(b)


def audit(size=4, grade=3):
    prev = ()
    count = 0
    for t in sorted(examples(size, grade)):
        y = suffix.invert(t)
        assert prev < y and suffix.predict(y) == t
        count += 1
        prev = y
    return count


if __name__ == "__main__":
    print(audit())
