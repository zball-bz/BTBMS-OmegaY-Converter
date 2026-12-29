"""直接树上根表不相同的测试。"""

from __future__ import annotations

from collections import Counter
from random import Random

from convert import pair
from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import show_bt

from . import branch
from .mixed_roots import Row
from .varying_tree import Node


def rows(d, rng, r=2, power=0):
    es = ((), (1,), (1, 1), (1, 2))
    a = [
        Row(
            d + rng.randint(0, r),
            rng.choice((None,) + es),
            rng.choice(es) if power else (),
        )
        for _ in range(rng.randint(1, 3))
    ]
    return tuple(sorted(a, key=Row.key, reverse=True))


def samples(d, N, seed=884, power=0, mode=2):
    rng = Random(seed)
    for _ in range(N):
        z = []
        if mode:
            z = [rows(d, rng, mode, power) for i in range(rng.randint(2, 4))]
        else:
            z = [(Row(d),) * j for j in [1, 2, 3]]
        labels = sorted(set(z), key=lambda Q: tuple(v.key() for v in Q), reverse=True)
        if len(labels) < 2:
            labels.append(())
        if rng.randrange(2) and labels[-1]:
            labels.append(())
        a = (0, 0)
        stack = []
        for g in labels:
            t = rng.randint(0, d)
            k = next((k for k, e in enumerate(a) if e < t), len(a))
            v = a[:k] + (t,)
            if rng.randrange(2):
                v += (rng.randrange(t + 1),)
            b = ()
            if rng.randrange(2):
                b = ((v + (rng.randint(0, v[-1]),), None),)
            if rng.randrange(3) == 0:
                b += ((v + (0,), None),)
            stack.append((g, b, v))
            a = v
        x=None
        if mode==3:
            if not stack[-1][0]:stack.pop()
            if len(stack)==1 and stack[0][0]==(Row(d,()),):stack[0]=((Row(d),),*stack[0][1:])
            g=stack[-1][0]
            last=(Row(d,()),)
            if g==last:stack.pop()
            x=Node(last,())
        if mode in (4,5):
            rows0=[Row(d,(),())]
            if mode==4:
                rows0=[Row(d,rng.choice(((1,),(1,1),(1,2),(1,2,1))),())]
            else:
                rows0=[Row(d,rng.choice((None,(),(1,))),rng.choice(((1,),(1,1),(1,2))))]
            if rng.randrange(2):rows0.insert(0,Row(d,None,rows0[0].exponent))
            last=tuple(rows0)
            while stack and Node(stack[-1][0],()).order()<Node(last,()).order():stack.pop()
            if not stack:stack.append(((Row(d+1),),(),(0,0,0)))
            x=Node(last,())
        for g, b, v in reversed(stack):
            x = Node(g, b + ((v, x),))
        yield x.check(), x.convert(lambda q: pair("y", q)[1]).check()


def run(d, N, seed=884, power=0, mode=2, active=0):
    st = Counter()
    out = {}
    floor = (1, 3, 4, 2, 5, 8, 10, 4, 9, 14, 17, 13)
    for y, b in samples(d, N, seed, power, mode):
        try:
            v = b.bt()
            if not bt_standard(v):
                st["outside"] += 1
                continue
            x = y.y()
            assert w.standard(x)
            if not st["tried"] % 4:
                assert normalize(y.raw(), shortcuts=False) == x
            back = Node.read(True, y.d, v)
            other = Node.read(False, y.d, x)
            if not other or not back:
                st["missing"] += 1
                if st["missing"] <= 2:
                    print("no", not back, not other, x[:44], y, flush=True)
                continue
            assert other.convert(lambda z: pair("y", z)[1]).bt() == v
            assert back.convert(lambda z: pair("bt", z)[0]).y() == x
            if x <= floor:
                assert (
                    branch.get(True).value(v) == x and branch.get(False).value(x) == v
                )
                st["independent"] += 1
            if active or x <= floor:
                a = pair("y", x, roundtrip=True)[1]
                assert a == v, (show_bt(a), show_bt(v))
                st["agrees"] += 1
            st["tried"] += 1
            if v in out:
                assert out[v] == x
            out[v] = x
            st["max_size"] = max(len(x), st["max_size"])
        except Exception:
            print("FAIL", x, y, show_bt(v), flush=True)
            raise
    data = sorted(out)
    assert [out[t] for t in data] == sorted(set(out.values()))
    st["distinct"] = len(out)
    print(d, power, mode, st, flush=True)


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))
