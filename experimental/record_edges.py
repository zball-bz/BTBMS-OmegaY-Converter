"""定长截断中所有相邻词的有限保序证书。见 record_edges.md。

只读取已经得到的配对，复算不调用通用的跨侧换算器。
"""

from __future__ import annotations

from collections import Counter
from functools import lru_cache
from itertools import islice
from pathlib import Path

from full import grade_order_y as rec
from full import grades as gr

from . import grade_gap as gp
from . import record_sweep as sweep
from .high_slice_checks import limit

SAMPLE = Path(__file__).resolve().parents[1] / "evidence" / "y4.tsv.xz"


def rows(path=SAMPLE):
    """第一列是 Y 数位，空词用空串。第二列为紧凑的一基 BT 表。"""
    import lzma

    path = Path(path)
    if path.is_dir():
        import json
        from heapq import merge

        n = max(int(h.stem[4:]) for h in path.glob("jobs*.json"))
        m = len(json.loads((path / f"jobs{n}.json").read_text()))
        yield from merge(*(sweep.read(path / f"data{n}-{i}.gz") for i in range(m)))
    else:
        with lzma.open(path, "rt", encoding="utf-8") as f:
            for line in f:
                y, b = line.rstrip("\n").split("\t")
                yield tuple(map(int, y.split(","))) if y else (), b


def export(path):
    for y, b in rows(path):
        print(",".join(map(str, y)), b, sep="\t")


@lru_cache(maxsize=65536)
def ceiling(y):
    return limit(y)


def successor(y, n):
    """在长度至多 n 的标准词里取后继。第二个数字没有上界。"""
    if len(y) < n:
        return y + (1,)
    for j in range(n - 1, 0, -1):
        if j == 1 or y[j] < ceiling(y[:j]):
            return y[:j] + (y[j] + 1,)
    raise ValueError("要求 n 至少为 2")


def levels(a):
    return {0, 1} | set(rec.slots(a))


def compact(a):
    d, cuts = gp.pack(levels(a), lambda _: 2)
    if not cuts:
        return a, ()
    return rec.move(a, d), tuple((c.first, c.size) for c in cuts)


def restore(a):
    return rec.restore(a, check=False)


def lookup(table, a, y=None):
    """以记录查询。返回 BT 次数表及是否用过跨空位的移位。"""
    b, gaps = compact(a)
    k = restore(b) if gaps or y is None else y
    t = gp.parse_bt(table[k])
    return (gp.move_bt(t, gp.expand(gaps)), True) if gaps else (t, False)


def lifted(a, k):
    return rec.move(a, lambda t: t + int(t >= k))


def check(y, table, n, stats):
    z = successor(y, n)
    a = rec.encode(y)
    b = rec.encode(z)
    R = levels(a)
    S = levels(b)
    assert not compact(a)[1]
    assert y < z and a < b
    B = gp.parse_bt(table[y])
    C, jump = lookup(table, b, z)
    assert B < C and gr.decode(B, check=True) < gr.decode(C), (y, z, B, C)
    assert gp.b_levels(B) <= R | {j - 1 for j in R if j >= 2}
    stats["edges"] += 1
    stats["second compressed"] += int(jump)
    extra = S - R
    if not extra:
        return
    assert len(extra) == 1
    (t,) = extra
    assert t - 1 in R
    stats["new"] += 1
    if t + 1 not in R:
        stats["new maximum"] += 1
        assert t > max(R)
        return
    # 将 [t-1,t+1] 的右端上移一档。该处的联合空隙宽度从 1 扩为 2。
    k = t + 1
    a1, b1 = lifted(a, k), lifted(b, k)
    x = restore(a1)
    v = restore(b1)
    assert rec.encode(x) == a1 and rec.encode(v) == b1 and x < v
    D, was = lookup(table, a1)
    assert was and D == gp.move_bt(B, lambda i: i + int(i >= t))
    E, _ = lookup(table, b1)
    assert D < E and gr.decode(D) < gr.decode(E), (x, v, D, E)
    stats["extra edges"] += 1
    stats["extra adjacent"] += int(successor(x, n) == v)
    stats["extra right level"] += int(k in S)


DB = {}


def task(args):
    n, part = args
    stats = Counter()
    for y in part:
        check(y, DB, n, stats)
    return stats


def batches(keys, n, step):
    it = iter(keys)
    while a := list(islice(it, step)):
        yield n, a


def audit(n=4, path=SAMPLE, jobs=1):
    """jobs>1 在具有 fork 的系统上共享只读表，避免反复解压。"""
    if not __debug__:
        raise RuntimeError("复算证明时需要启用断言")
    from .record_catalogue import count

    if not 2 <= n <= 4:
        raise ValueError("本证书的长度取 2、3 或 4")
    DB.clear()
    prev = None
    for y, b in rows(path):
        if len(y) <= n:
            if prev is not None and y <= prev:
                raise ArithmeticError("证书中有重复或逆序")
            DB[y] = b
            prev = y
    expected = sum(count(j)["marked"] for j in range(n + 1))
    assert len(DB) == expected, (len(DB), expected)
    print("rows", len(DB), flush=True)
    out = Counter()
    workload = batches(DB, n, 4000)
    if jobs == 1:
        out.update(task((n, DB)))
    else:
        import gc
        from multiprocessing import get_context

        gc.collect()
        gc.freeze()
        try:
            with get_context("fork").Pool(jobs) as pool:
                for i, st in enumerate(pool.imap_unordered(task, workload)):
                    out.update(st)
                    if i % 60 == 0:
                        print("progress", out["edges"], flush=True)
        finally:
            gc.unfreeze()
    assert out["edges"] == len(DB)
    DB.clear()
    return dict(sorted(out.items()))


if __name__ == "__main__":
    import sys

    op, *args = sys.argv[1:]
    if op == "export":
        export(*args)
    elif op == "audit":
        n = int(args[0]) if args else 4
        path = args[1] if len(args) > 1 and args[1] != "-" else SAMPLE
        jobs = int(args[2]) if len(args) > 2 else 1
        print(audit(n, path, jobs))
    else:
        raise ValueError("选择 export 或 audit")
