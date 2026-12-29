"""多父子树的正反及联合次序核对。"""

from full import palette
from full.embedding import bt_standard

from . import j_mixed_names as names
from . import j_named_forest as forest
from . import j_named_relative as relative
from .j_mixed_names_checks import _columns
from .j_trees import price


def _parents():
    J = price(2, 1)
    for rows, q in [
        ((((0, J),), ((0, ()),), ((2, price(2, 3)),)), 2),
        ((((0, J),), ((0, price(1, 2)),), ((2, price(2, 3)),)), 2),
        ((((0, J),), ((1, price(1, 2)), (0, price(2, 2)))), 1),
        ((((0, J),), ((1, price(2, 2)),)), 1),
        ((((0, J),), ((1, price(2, 2)),), ((2, price(2, 3)),)), 1),
    ]:
        yield names._make(((),) + rows, (1,), q)


def _inside(size, slots):
    def visit(t, m):
        if len(t) > size or m <= 0:
            return
        for c in _columns(len(t), len(t) - 1, 1, min(2, m)):
            v = t + (c,)
            if palette.standard(palette.encode(v)) and bt_standard(v):
                yield v
                yield from visit(v, m - len(c))

    yield from visit(((),), slots)


def audit(size=3, slots=5):
    choices = list(_inside(size, slots))
    words = {}
    for p in _parents():
        words[p] = names.invert(p)
        for t in choices:
            goal = forest._pack(p, t)
            if not bt_standard(goal):
                continue
            y = relative.invert(goal)
            assert relative.predict(y) == goal
            words[goal] = y
    prev = ()
    for b in sorted(words):
        assert prev < words[b]
        prev = words[b]
    return len(choices), len(words)


if __name__ == "__main__":
    print(audit())
