"""复核分层调度逆向扫描中的同色边条件，逐动作跟踪最外水平森林。"""

from collections import Counter

from experimental import graded_letters_caps as g
from experimental import graded_letters_checks as sample
from experimental import pulse_caps as pc
from low.native_bt import show_bt


class Color(int):
    """在物理列首父的整数值旁附一个互不参与比较的列色。"""

    def __new__(cls, value, tag):
        n = super().__new__(cls, value)
        n.tag = tag
        return n

    def __add__(self, n):
        return Color(int(self) + n, self.tag)

    def __sub__(self, n):
        return Color(int(self) - n, self.tag)


def paint(c, tag):
    return ((Color(c[0][0], tag), c[0][1]),) + c[1:]


def color(c):
    return c[0][0].tag if c else 0


def inspect(t, st):
    for y, c in enumerate(t[1:], 1):
        x = c[0][0]
        assert x < y
        assert color(t[x]) <= color(c)
        if color(t[x]) != color(c):
            continue
        st["same"] += 1
        m = 0
        while m < len(c) and c[m][0] == x:
            m += 1
        k = len(c) - m
        assert k or y + 1 < len(t) and t[y + 1][0][0] == y, ("T", x, y)
        st["child_needed"] += int(not k)
        fx = t[x]
        i = 0
        for _, h in c[:m]:
            a = pc.price(h, y)
            while i < len(fx) and pc.price(fx[i][1], x) != a:
                i += 1
            assert i < len(fx) - k, ("L", x, y, k, i)
            i += 1
            st["paired"] += 1
            st["complex"] += int(any(v >= y + 1 for r in h for v, w in r))
        d = pc.grade(c[:m], y)
        assert d <= pc.grade(fx[: len(fx) - k], x)


def run(source):
    st = Counter()
    old = g.process

    def step(t, i, q, x, s, R, force, protected, back, stack=()):
        v = old(t, i, q, x, s, R, force, protected, back, stack)
        if v == t or not (not q or (t[i] and hasattr(t[i][0][0], "tag"))):
            return v
        if not protected and not back:
            if i + 1 < len(v) and not hasattr(v[i + 1][0][0], "tag"):
                v = v[: i + 1] + (paint(v[i + 1], color(t[i])),) + v[i + 2 :]
                st["made"] += 1
        if protected:
            assert back
            j = pc._high(t, i + 1, q, s, q - i)
            assert color(t[j]) > color(t[i]), ("root", q, j)
            assert q - i in (0, 1)
            inspect(v if q == i else ((),) + v, st)
            st["moves"] += 1
        return v

    for t in source:
        if not t or not all(t[1:]):
            continue
        w = g.outer(t, False)
        u = ((),) + g.top(w[1:], (g.ROOT,), False)
        v = g.orders(u, False, branches=True)
        z = ((),) + tuple(paint(c, i) for i, c in enumerate(v[1:], 1))
        try:
            g.process = step

            def trace(before, H, after):
                inspect(after, st)
                st["rounds"] += 1

            assert g.orders(z, True, branches=True, trace=trace) == u
            st["input"] += 1
        except Exception:
            print("failure", show_bt(t), flush=True)
            raise
        finally:
            g.process = old
    return dict(st)


if __name__ == "__main__":
    import sys

    mode, *args = sys.argv[1:]
    print(run((sample.corpus if mode == "random" else sample.words)(*map(int, args))))
