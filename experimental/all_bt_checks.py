"""M 以下按紧凑原子数穷举，含多根。分段之间也核对严格次序。"""

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

from full.embedding import LIMIT
from low.native_bt import show_bt
from low.stream_bt import children

from . import graded_letters as g


def cuts(prefix, n, cut, stop):
    if n == cut or n == stop:
        yield prefix, n, stop
        return
    yield prefix, n, n
    for t in reversed(tuple(children(LIMIT, prefix))):
        if t < LIMIT:
            yield from cuts(t, n + 1, cut, stop)


def part(args):
    start, depth, limit = args
    st = Counter()
    low = high = None
    longest = biggest = (0, (), ())

    def visit(b, n):
        nonlocal low, high, longest, biggest
        try:
            y = g.invert(b)
            assert g.predict(y) == b
            if high is not None:
                assert high[0] < b and high[1] < y, ("inverted order", high, (b, y))
            else:
                low = b, y
            high = b, y
            longest = max(longest, (len(y), b, y))
            biggest = max(biggest, (max(y, default=0), b, y))
            st[n] += 1
        except Exception:
            print("FAIL", n, show_bt(b), flush=True)
            raise
        if n < limit:
            for t in reversed(tuple(children(LIMIT, b))):
                if t < LIMIT:
                    visit(t, n + 1)

    visit(start, depth)
    return low, high, longest, biggest, st


def run(limit=7, workers=1, cut=5, report=0):
    if limit < 0 or workers < 1 or cut < 0:
        raise ValueError("最大原子数和切分深度应非负，进程数至少 1。")
    tasks = list(cuts((), 0, cut, limit))
    st = Counter()
    prev = None
    longest = biggest = (0, (), ())

    def collect(it):
        nonlocal prev, longest, biggest
        for i, (lo, hi, a, b, data) in enumerate(it):
            if prev is not None:
                assert lo[0] > prev[0] and lo[1] > prev[1], (prev, lo)
            prev = hi
            st.update(data)
            longest = max(longest, a)
            biggest = max(biggest, b)
            if report and i % report == 0:
                print(
                    i, len(tasks), sum(st.values()), longest[0], biggest[0], flush=True
                )

    if workers == 1:
        collect(map(part, tasks))
    else:
        with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
            collect(pool.map(part, tasks))
    for title, (k, b, y) in (("length", longest), ("digit", biggest)):
        print(title, k, show_bt(b), y)
    print("complete", dict(sorted(st.items())), sum(st.values()))
    return st


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))
