"""早名下面挂整棵单槽树。"""

from full.embedding import bt_standard

from . import j_mixed_names as names
from . import j_named_forest as tree
from .j_mixed_names_checks import upper
from .j_trees import price


def _family():
    for b in upper(grade=2):
        for q in names._path(b)[1:]:
            for n in range(2):
                t = names._make(b, (1,) * (n + 1), q)
                if bt_standard(t):
                    yield t


def _inside(size):
    def visit(t):
        x = len(t)
        if x > size:
            return
        for p in range(x):
            for h in ((), price(1, x)):
                u = t + (((p, h),),)
                if bt_standard(u):
                    yield u
                    yield from visit(u)

    yield from visit(((),))


def audit(stride=13, size=3):
    words = {}
    count = 0
    inside = tuple(_inside(size))
    for t in list(_family())[::stride]:
        words[t] = names.invert(t)
        count += 1
        for d in inside:
            goal = tree._pack(t, d)
            if bt_standard(goal):
                y = tree.invert(goal)
                assert tree.predict(y) == goal
                words[goal] = y
    prev = ()
    for b in sorted(words):
        assert prev < words[b]
        prev = words[b]
    return count, len(inside), len(words) - count


if __name__ == "__main__":
    print(audit())
