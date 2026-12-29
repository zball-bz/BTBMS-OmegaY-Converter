"""逐个枚举换旧名的链，校验原生标准性、整词互读和合并次序。"""

from full.embedding import bt_standard

from . import j_mixed_names as names
from . import j_name_path as weak
from . import j_power_path as path
from . import j_two_names as two


def _walk(t, remaining):
    yield t
    if not remaining:
        return
    for s in range(len(t)):
        u = two._add(t, s)
        if bt_standard(u):
            yield from _walk(u, remaining - 1)


def audit(size=3, length=4):
    words = {}
    for x in range(1, size + 1):
        b = weak._chain(x)
        for q in range(x):
            t = names._make(b, (1,), q)
            for u in _walk(t, length - 1):
                y = path.invert(u)
                assert path.predict(y) == u
                words[u] = y
    prev = ()
    for b in sorted(words):
        assert prev < words[b]
        prev = words[b]
    return len(words)


if __name__ == "__main__":
    print(audit())
