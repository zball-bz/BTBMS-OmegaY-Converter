"""主干后依次加入裸、J₁、Δ 或任一早名。"""

from full.embedding import bt_standard

from . import j_name_path as plain
from . import j_path_words as words


def _list(t, remaining):
    if not remaining:
        return
    for s in range(words.BARE, len(t) + 1):
        u = words._add(t, s)
        if bt_standard(u):
            yield u
            yield from _list(u, remaining - 1)


def audit(size=3, length=3):
    table = {}
    for x in range(1, size + 1):
        for t in _list(plain._chain(x)[:-1], length):
            y = words.invert(t)
            assert words.predict(y) == t
            table[t] = y
    prev = ()
    for t in sorted(table):
        assert prev < table[t]
        prev = table[t]
    return len(table)


if __name__ == "__main__":
    print(audit())
