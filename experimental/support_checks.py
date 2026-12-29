"""核对按最大归根材料给出的候选和完整的原生帽判据。"""

from collections import Counter

from full import template_support as ts
from full.direct_support import support
from full.template_support_checks import grow
from low.native_bt import _word, parse_bt, reachable, show_bt


def once(d, st):
    try:
        original = ts.analyze(d).minimum
    except ts.InvalidBlock:
        original = None
    try:
        value = support(d)
    except ts.InvalidBlock:
        value = None
    assert value == original, (show_bt(ts.ROOT + d), value, original)
    st["all"] += 1
    if value is None:
        st["rejected"] += 1
        return False
    st["least"] += 1
    st["positive"] += int(value != ts.ROOT)
    assert reachable(ts.LIMIT, ts.place(value, d))
    return True


def short(n=8, prefix="(0)(1)"):
    st = Counter()

    def visit(b, k):
        if not once(b[1:], st) or k >= n:
            return
        for v in grow(b):
            if v < ts.LIMIT:
                visit(v, k + 1)

    root = parse_bt(prefix)
    visit(root, len(tuple(_word(root))))
    print(st)
    return st


if __name__ == "__main__":
    import sys

    args = sys.argv[1:]
    short(int(args[0]), *args[1:])
