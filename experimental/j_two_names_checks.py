"""两处早名直接互读及父表联合保序。"""

from full.embedding import bt_standard

from . import j_mixed_names as names
from . import j_two_names as chain
from .j_exterior import _path
from .j_named_forest_checks import _family


def audit(stride=10):
    words = {}
    count = 0
    for p in list(_family())[::stride]:
        words[p] = names.invert(p)
        count += 1
        for s in _path(p) + [len(p) - 1]:
            z = chain._add(p, s)
            if not bt_standard(z):
                continue
            y = chain.invert(z)
            assert chain.predict(y) == z
            words[z] = y
    last = ()
    for t in sorted(words):
        assert last < words[t]
        last = words[t]
    return count, len(words) - count


if __name__ == "__main__":
    print(audit())
