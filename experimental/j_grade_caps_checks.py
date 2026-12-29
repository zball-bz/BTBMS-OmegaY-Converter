"""正次数混合树、J 收尾和 L 收尾的全族合并比较。"""

from itertools import combinations_with_replacement, product

from . import graded_trees as graded
from . import j_grade_caps as caps
from . import j_grade_words as ordinary
from .j_mixed_rows_checks import _paths, _tree


def examples(size, grade, length):
    for path in _paths(size):
        for ds in product(range(1, grade + 1), repeat=len(path)):
            if any(p and ds[p - 1] < k for p, k in zip(path, ds)):
                continue
            b = _tree(path, ds)
            try:
                graded.shape(b)
            except graded.Outside:
                continue
            yield 0, b
            d = ds[-1] - 1
            if not d:
                continue
            for k in range(1, length + 1):
                for v in combinations_with_replacement(range(1, d + 1), k):
                    if v[-1] != d:
                        continue
                    if k > 1:
                        yield 1, ordinary._assemble(b, v[::-1])
                    yield 2, caps._assemble(b, v[::-1])
                    for r in range(1, length - k + 1):
                        yield 3, caps._assemble(b, v[::-1] + (0,) * r)


def audit(size=4, grade=4, length=4):
    prev = ()
    counts = [0, 0, 0, 0]
    for kind, t in sorted(examples(size, grade, length), key=lambda pair: pair[1]):
        y = caps.invert(t)
        assert prev < y and caps.predict(y) == t
        prev = y
        counts[kind] += 1
    return tuple(counts)


if __name__ == "__main__":
    print(audit())
