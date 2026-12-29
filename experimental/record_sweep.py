"""长度 ≤n 的全部二格 Y 记录代表。按未标号记录逐批复算，可断点续算。

python3 -m experimental.record_sweep prepare 3 /tmp/y3
python3 -m experimental.record_sweep part 3 /tmp/y3 0
python3 -m experimental.record_sweep run 3 /tmp/y3
"""

from __future__ import annotations

import gzip
import json
from collections import Counter
from heapq import merge
from math import comb
from pathlib import Path

from full import grade_order_y as yr
from full import grades as gr
from low.native_bt import _word

from . import grade_gap as gp
from . import graded_letters as g
from . import high_slice, naked_reverse
from . import record_catalogue as cat
from . import record_family as rf


def prepare(n, path, batch=8000):
    if not 0 <= n <= 4 or batch < 1:
        raise ValueError("枚举示范长度为 0 至 4，工作量须为正")
    folder = Path(path)
    folder.mkdir(exist_ok=True, parents=True)
    buckets = []
    q = []
    weight = 0
    for k in range(n + 1):
        for h in range(comb(k + 1, 3) + 1):
            load = sum(1 for _ in cat.labels(h))
            for z in cat.basic(k, h):
                if q and weight + load > batch:
                    buckets.append(q)
                    q = []
                    weight = 0
                q.append(yr.restore(z, check=False))
                weight += load
    if q:
        buckets.append(q)
    task = folder / f"jobs{n}.json"
    # 任务边界改变时不能复用旧结果。
    if task.exists() and json.loads(task.read_text()) != json.loads(
        json.dumps(buckets)
    ):
        raise ValueError("批次与原目录不同，请换一个新目录")
    task.write_text(json.dumps(buckets))
    return [
        i for i in range(len(buckets)) if not (folder / f"stats{n}-{i}.json").exists()
    ]


def inspect(y0, store, stats, peaks):
    """一份未标号记录的全部保留级、相邻关系及共同参数区。"""
    a = yr.encode(y0)
    rank = len(yr.slots(a))
    assert yr.slots(a) == tuple(range(rank))
    families = Counter()
    for marks in cat.labels(rank):
        h = yr.move(a, marks.__getitem__)
        y = yr.restore(h, check=False)
        try:
            assert yr.encode(y) == h
            b = g.predict(y)
            assert g.invert(b) == y
            if 2 not in y:
                assert high_slice.no_two(y, check=False) == b
                assert naked_reverse.invert(b, check=False) == y
                stats["no2"] += 1
            code = gr.encode(b, check=False)
            f, x = rf.Family._reduce(h, code)
            assert f.match_y(y) == f.match_bt(code) == x
            assert all(v in (0, 1) for v in x)
            assert all(t <= 2 for t in (*rf._steps(f.R), *rf._steps(f.S)))
            families[f] += 1
            size = sum(1 for _ in _word(b))
            for key, num in (("atoms", size), ("digit", max(y, default=0))):
                if not key in peaks or num > peaks[key][0]:
                    peaks[key] = num, y, gp.format_bt(code)
            store.append((y, b))
            stats["marked"] += 1
            stats[f"marked{len(y)}"] += 1
        except Exception:
            print("failed", y0, marks, y, flush=True)
            raise
    for f, amount in families.items():
        gaps = rf._steps(f.R)
        # 自由的记录间隔若基本宽为 1，带标号的代表可能取 1、2 两个宽度。
        choices = sum(gaps[j] == 1 for j in rf._project(f.R, f.starts))
        assert amount == 1 << choices, (y0, amount, f)
        stats["families"] += 1
        stats[f"families{len(y0)}"] += 1
        stats[f"dimension{f.dimension}"] += 1
        stats[f"merges{choices}"] += 1
    stats["raw_types"] += 1


def part(n, path, i):
    folder = Path(path)
    done = folder / f"stats{n}-{i}.json"
    if done.exists():
        return
    tasks = json.loads((folder / f"jobs{n}.json").read_text())[i]
    store = []
    stats = Counter()
    peaks = {}
    for y0 in tasks:
        inspect(tuple(y0), store, stats, peaks)
    store.sort()
    previous = None
    data = folder / f"data{n}-{i}.gz"
    with gzip.open(
        data.with_suffix(".part"), "wt", compresslevel=2, encoding="utf-8"
    ) as fh:
        for y, b in store:
            if previous is not None:
                assert y > previous[0] and b > previous[1], (previous, y, b)
            previous = y, b
            fh.write(
                json.dumps(
                    (y, gp.format_bt(gr.encode(b, check=False))), ensure_ascii=False
                )
                + "\n"
            )
    data.with_suffix(".part").replace(data)
    done.with_suffix(".part").write_text(json.dumps([stats, peaks]))
    done.with_suffix(".part").replace(done)


def read(file):
    with gzip.open(file, "rt", encoding="utf-8") as fh:
        for u in fh:
            y, t = json.loads(u)
            yield tuple(y), t


def report(n, path):
    folder = Path(path)
    stats = Counter()
    peaks = {}
    files = []
    for i, _ in enumerate(json.loads((folder / f"jobs{n}.json").read_text())):
        sums, ps = json.loads((folder / f"stats{n}-{i}.json").read_text())
        stats.update(sums)
        for k, v in ps.items():
            peaks[k] = max(peaks.get(k, []), v)
        files.append(read(folder / f"data{n}-{i}.gz"))
    print(dict(sorted(stats.items())), peaks, flush=True)
    assert stats["marked"] == sum(cat.count(k)["marked"] for k in range(n + 1))
    prev = None
    total = 0
    for y, t in merge(*files):
        b = gr.decode(gp.parse_bt(t))
        if prev is not None:
            assert y > prev[0] and b > prev[1], (prev, y, t)
        prev = y, b
        total += 1
    assert total == stats["marked"]
    print("global", total)
    return stats


if __name__ == "__main__":
    import sys

    mode, m, folder, *args = sys.argv[1:]
    if mode == "prepare":
        print(*prepare(int(m), folder, *map(int, args)), sep="\n")
    elif mode == "part":
        part(int(m), folder, int(args[0]))
    elif mode == "run":
        report(int(m), folder)
    else:
        raise ValueError("选择 prepare，part 或 run")
