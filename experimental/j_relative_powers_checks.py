"""在三个含正旧名的父式后，枚举至少含一笔 J₂ 的多父子树。"""

from full import palette
from full.embedding import bt_standard

from . import j_mixed_names as names
from . import j_named_forest as forest
from . import j_relative_powers as powers
from .j_mixed_names_checks import _columns
from .j_named_relative_checks import _parents


def _trees(size, total):
    def visit(t, budget, found):
        if not budget or len(t) > size:
            return
        for c in _columns(len(t), len(t) - 1, 2, min(2, budget)):
            b = t + (c,)
            high = found or any(len(h) == 2 for _, h in c)
            if palette.standard(palette.encode(b)) and bt_standard(b):
                if high:
                    yield b
                yield from visit(b, budget - len(c), high)

    yield from visit(((),), total, False)


def audit(size=3, total=5):
    trees = tuple(_trees(size, total))
    words = {}
    counts = []
    for p in tuple(_parents())[2:]:
        words[p] = names.invert(p)
        count = 0
        for t in trees:
            goal = forest._pack(p, t)
            if not bt_standard(goal):
                continue
            y = powers.invert(goal)
            assert powers.predict(y) == goal
            words[goal] = y
            count += 1
        counts.append(count)
    prev = ()
    for t in sorted(words):
        assert prev < words[t]
        prev = words[t]
    return len(trees), counts, len(words)


if __name__ == "__main__":
    print(audit())
