from collections import Counter
from random import Random

from experimental.deep_tail import Tail, gr, w
from experimental.deep_tree import DeepTree
from experimental.deep_tree_checks import draws
from full import raw_steps as raw
from low.native_bt import bt_step


def run(D=3, N=18, seed=2481):
    g = Random(seed)
    st = Counter()
    for d in range(D + 1):
        for z in draws(d, N, g):
            for l in (
                (),
                tuple(range(d + 3, 2, -1)),
                tuple(sorted(g.choices(range(3, d + 4), k=3), reverse=True)),
            ):
                for e in (0, 1, 2, -1):
                    u = Tail(z, l, e)
                    try:
                        y, b = u.terms()
                    except ValueError:
                        if e != -1:
                            raise
                        st["blocked"] += 1
                        continue
                    assert (
                        u
                        == Tail.parse(u.label())
                        == Tail.read(False, y)
                        == Tail.read(True, b)
                    )
                    st["input"] += 1
                    if e == -1:
                        for n in range(4):
                            if l:
                                item = Tail(z, l + l[-1:] * n)
                            else:
                                item = Tail(DeepTree(z.roots + z.roots[-1:] * n))
                            a, f = item.plain()
                            assert raw.step(w.encode(y, check=False), n) == w.encode(
                                a, check=False
                            )
                            assert bt_step(b, n) == gr.decode(f)
                            st["echo"] += 1
                    if d == 0:
                        from experimental.alias138 import get

                        assert get(False).value(y) == b and get(True).value(b) == y
                        st["cross"] += 1
    return st


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))
