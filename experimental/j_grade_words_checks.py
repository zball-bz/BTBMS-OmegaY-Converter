"""混合树末列正次数词的双向核对及全族合并比较。"""

from itertools import combinations_with_replacement, product

from . import graded_trees as graded
from . import j_grade_words as slots
from .j_mixed_rows_checks import _paths, _tree


def examples(size=4, grade=4, length=4):
    for path in _paths(size):
        for ds in product(range(1, grade + 1), repeat=len(path)):
            if any(p and ds[p - 1] < k for p, k in zip(path, ds)):
                continue
            b = _tree(path, ds)
            try:
                graded.shape(b)
            except graded.Outside:
                continue
            yield b
            if ds[-1] == 1:
                continue
            for count in range(2, length + 1):
                for v in combinations_with_replacement(range(1, ds[-1]), count):
                    if v[-1] == ds[-1] - 1:
                        yield slots._assemble(b, v[::-1])


def audit(size=4, grade=4, length=4):
    last = ()
    counts = [0, 0]
    for t in sorted(examples(size, grade, length)):
        y = slots.invert(t)
        assert last < y and slots.predict(y) == t
        counts[len(t[-1]) > 1] += 1
        last = y
    return dict(single=counts[0], multiple=counts[1])


if __name__ == "__main__":
    print(audit())
