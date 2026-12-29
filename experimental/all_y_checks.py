"""按 Y 原词长度和最大数字穷举。含多根和数字 2，在每份起首内外均查顺序。"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from low.native_bt import _word, parse_bt, show_bt

from . import graded_letters as g
from . import high_slice, naked_reverse
from .high_slice_checks import limit


def children(y, cap):
    if not y:
        yield (1,)
        return
    maxdigit = cap if len(y) == 1 else min(cap, limit(y))
    for k in range(1, maxdigit + 1):
        yield y + (k,)


def cut(y, maxlen, cap, at=3):
    if len(y) >= min(maxlen, at):
        yield y, maxlen
        return
    yield y, len(y)
    for u in children(y, cap):
        yield from cut(u, maxlen, cap, at)


def tree(y, n, cap):
    yield y
    if len(y) < n:
        for z in children(y, cap):
            yield from tree(z, n, cap)


def audit(prefix, n, cap):
    st = Counter()
    counts = Counter()
    longest = (0, (), ())
    first = prev = None
    for y in tree(prefix, n, cap):
        try:
            b = g.predict(y)
            assert g.invert(b) == y
            if 2 not in y:
                assert high_slice.no_two(y, check=False) == b
                assert naked_reverse.invert(b, check=False) == y
                st["no_two"] += 1
            if first is None:
                first = y, b
            else:
                assert prev[0] < y and prev[1] < b, (prev, y, b)
            if 1 in y[1:]:
                st["many"] += 1
            prev = y, b
            longest = max(longest, (sum(1 for _ in _word(b)), y, b))
            counts[len(y)] += 1
            st["all"] += 1
        except Exception:
            print("FAIL", y, flush=True)
            raise

    def record(z):
        return z[0], show_bt(z[1])

    return dict(
        first=record(first),
        last=record(prev),
        counts=dict(counts),
        stats=dict(st),
        maximum=longest[0],
        example=record(longest[1:]),
    )


def tasks(n, cap):
    if n < 0 or cap < 1:
        raise ValueError("词长非负，数字界至少为一")
    return list(cut((), n, cap))


def part(n, cap, path, i):
    p = Path(path)
    p.mkdir(exist_ok=True, parents=True)
    goal = p / f"w{n}-{cap}-{i}.json"
    if goal.exists():
        return
    q, m = tasks(n, cap)[i]
    ans = audit(q, m, cap)
    tmp = goal.with_suffix(".part")
    tmp.write_text(json.dumps(ans, ensure_ascii=False))
    tmp.replace(goal)


def report(n, cap, path=""):
    c = Counter()
    st = Counter()
    prev = None
    top = None
    for i, (q, m) in enumerate(tasks(n, cap)):
        data = (
            json.loads((Path(path) / f"w{n}-{cap}-{i}.json").read_text())
            if path
            else audit(q, m, cap)
        )
        first, b = data["first"]
        assert tuple(first) == q
        if prev is not None:
            assert prev[0] < q and prev[1] < parse_bt(b), (prev, q, b)
        y, t = data["last"]
        prev = tuple(y), parse_bt(t)
        c.update({int(j): v for j, v in data["counts"].items()})
        st.update(data["stats"])
        top = max(
            top or (0, ()),
            (data["maximum"], tuple(data["example"][0]), data["example"][1]),
        )
    print("counts", dict(sorted(c.items())))
    print("stats", st, "maximum", top)
    return st


if __name__ == "__main__":
    import sys

    op, a, b, *etc = sys.argv[1:]
    n, cap = int(a), int(b)
    if op == "tasks":
        print(*range(len(tasks(n, cap))), sep="\n")
    elif op == "part":
        part(n, cap, etc[0], int(etc[1]))
    elif op == "run":
        report(n, cap, *etc)
    else:
        raise ValueError("选择 tasks、part 或 run")
