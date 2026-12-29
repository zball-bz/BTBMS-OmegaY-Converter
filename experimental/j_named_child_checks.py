"""按多父上盖枚举带早名的父列，为它追加一个直接孩子。"""

from full.embedding import bt_standard

from . import j_mixed_names as names
from . import j_named_child as child
from .j_mixed_names_checks import upper


def audit(grade=2, reps=2, size=3):
    words = {}
    count = 0
    for b in upper(size=size, grade=grade):
        if len(b[-1][-1][1]) != 2:
            continue
        for n in range(reps):
            for q in names._path(b)[1:]:
                t = names._make(b, (1,) * (n + 1), q)
                if not bt_standard(t):
                    continue
                words[t] = names.invert(t)
                count += 1
                for k in (0, 1, -1, 2):
                    z = t + (((len(t) - 1, child._price(len(t), k)),),)
                    if bt_standard(z):
                        y = child.invert(z)
                        assert child.predict(y) == z
                        words[z] = y
    prev = ()
    for b in sorted(words):
        assert prev < words[b]
        prev = words[b]
    return count, len(words) - count


if __name__ == "__main__":
    print(audit())
