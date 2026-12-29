"""把早列实付过的开放附高写到更晚的一枚槽，按裸查询找共同点。"""

from __future__ import annotations

from collections import Counter
from random import Random

from low.native_bt import _copy, _prefix, _word, bt_step, reachable, show_bt

from .strong_anchors import K


def chain(cols, b, count):
    x = b
    out = {x}
    while x >= 0:
        lim = count
        for p, h in cols[x]:
            if not lim or h:
                x = p
                out.add(x)
                break
            lim -= 1
        else:
            break
    return out


def outer(a, h):
    return max((p for _, hit, p in _word(h) if p < a), default=-1)


def _offers(b):
    stack, starts = [], []

    def rec(sec, i, base, closure):
        nextbase = base + i
        visible = stack + list(sec[: i + 1])
        checkable = [j for j in range(nextbase) if j not in starts]
        for u, (p, H) in enumerate(sec[i]):
            if H:

                def local(h):
                    return closure(sec[:i] + (sec[i][:u] + ((p, h),),))

                y = nextbase
                last = local(H)
                for a in checkable:
                    reach = (
                        chain(visible, a, 1)
                        & chain(visible, a, 2)
                        & chain(visible, y, 1)
                        & chain(visible, y, 2)
                    )
                    if not reach:
                        continue
                    for _, A in visible[a]:
                        if not A:
                            continue
                        support = outer(a, A)
                        pos = {k for k in reach if k > support}
                        if not pos:
                            continue
                        target = _copy(A, a, y - a)
                        if target >= H:
                            continue
                        lead = target + (((y, ()),),)
                        assert lead <= H
                        yield (
                            last,
                            local(lead),
                            a,
                            y,
                            min(pos),
                            max(pos),
                            support,
                            len(starts),
                            len(A),
                        )
                starts.append(y)
                stack.extend(sec[: i + 1])
                for j in range(len(H)):
                    yield from rec(H, j, y + 1, local)
                del stack[-i - 1 :]
                starts.pop()

    for i in range(len(b)):
        yield from rec(b, i, 0, lambda x: x)


def trial(examples, size=125, limit=100000, seed=247):
    r = Random(seed)
    gain = Counter()
    seen = set()
    for b in examples:
        if len(tuple(_word(b))) > size:
            continue
        gain["terms"] += 1
        offers = list(_offers(b))
        r.shuffle(offers)
        for T, S, a, y, q, top, prior, depth, n in offers:
            k = (T, S)
            if k in seen:
                continue
            seen.add(k)
            gain["distinct"] += 1
            if not reachable(T, S):
                print(
                    "FAIL",
                    a,
                    y,
                    q,
                    top,
                    prior,
                    depth,
                    n,
                    show_bt(T),
                    show_bt(S),
                    flush=True,
                )
                return gain
            gain["pass"] += 1
            gain["deep"] += int(depth > 0)
            gain["open"] += int(prior >= 0)
            gain["tight"] += int(q == a)
            gain["wide"] += int(n > 1)
            if gain["pass"] >= limit:
                return gain
    return gain


def samples(top, count, steps=20, seed=142):
    r = Random(seed)
    for d in range(top + 1):
        for _ in range(count):
            n = r.randint(3, 10)
            if r.random() < 0.65:
                t = ((),) + tuple(
                    ((p, K(p + 1, p + 1) * d + K(p + 1, p)),) for p in range(n)
                )
            else:
                t = ((), ((0, K(1, 1) * (d + 1)),))
            for i in range(steps):
                yield t
                if not t:
                    break
                t = bt_step(t, r.choice((0, 1, 2, 3, 4)))
                m = len(tuple(_word(t)))
                if m > 125 or (m > 12 and r.random() < 0.15):
                    t = _prefix(t, r.randint(7, min(112, m)))


def audit():
    report = Counter()
    for d in range(5):
        for j in range(6):
            out = trial(samples(d, 12, steps=27, seed=1400 + 321 * j + d), limit=4000)
            assert out["pass"] == out["distinct"]
            report.update(out)
    return report


if __name__ == "__main__":
    print(audit())
