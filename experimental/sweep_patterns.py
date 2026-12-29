"""由已经转换的有限二格全表直接恢复最少统一改名代表，完全不用收费标记判据。"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from itertools import pairwise
from pathlib import Path

from full import grade_order_y as rec

from . import grade_gap as gap
from . import grade_pair as pair
from . import record_sweep


def inspect(rows):
    stats = Counter()
    by_shape = defaultdict(dict)
    for y, text in rows:
        a = rec.encode(y)
        R = pair.levels(a)
        levels = sorted(R)
        shape = rec.move(a, dict(zip(levels, range(len(levels)))))
        gaps = 0
        for i, (p, q) in enumerate(pairwise(levels[1:])):
            assert q - p in (1, 2)
            gaps |= (q - p - 1) << i
        b = gap.parse_bt(text)
        S = gap.b_levels(b)
        extras = S - R
        assert extras <= {t - 1 for t in R if t >= 3}
        use = sum(1 << i for i, k in enumerate(levels[2:]) if k - 1 in extras)
        assert use & gaps == use
        values = sorted(R | S)
        rank = dict(zip(values, range(len(values))))
        skeleton = gap.format_bt(gap.move_bt(b, rank.__getitem__))
        t = by_shape[shape]
        assert gaps not in t
        t[gaps] = use, skeleton
        stats["rows"] += 1
    for shape, t in by_shape.items():
        m = len(pair.levels(shape)) - 2
        full = (1 << m) - 1
        # 所有开区间各有一个空位。直接问各个位置实际有没有 BT 费用。
        M = t[full][0]
        b = M.bit_count()
        assert len(t) == 1 << m
        representatives = {}
        for mask in range(1 << m):
            use, skeleton = t[mask]
            assert use == mask & M
            assert representatives.setdefault(use, skeleton) == skeleton
        assert len(representatives) == 1 << b
        stats["patterns"] += 1
        stats[f"blocked {b}"] += 1
        stats["minimal"] += len(representatives)
        for mask in representatives:
            stats[f"dim {m - b + mask.bit_count()}"] += 1
    return stats


def work(n, path, i):
    p = Path(path)
    record = p / f"data{n}-{i}.gz"
    report = p / f"joint{n}-{i}.json"
    if report.exists():
        return
    if not (p / f"stats{n}-{i}.json").exists():
        raise ValueError("该批正反换算尚未完成")
    out = inspect(record_sweep.read(record))
    tmp = report.with_suffix(".writing")
    tmp.write_text(json.dumps(out))
    tmp.replace(report)


def tasks(n, path):
    p = Path(path)
    z = json.loads((p / f"jobs{n}.json").read_text())
    for i in range(len(z)):
        if (p / f"stats{n}-{i}.json").exists() and not (
            p / f"joint{n}-{i}.json"
        ).exists():
            yield i


def report(n, path):
    p = Path(path)
    z = json.loads((p / f"jobs{n}.json").read_text())
    out = Counter()
    for i in range(len(z)):
        a = json.loads((p / f"joint{n}-{i}.json").read_text())
        totals, _ = json.loads((p / f"stats{n}-{i}.json").read_text())
        assert totals["marked"] == a["rows"]
        out.update(a)
    return dict(sorted(out.items()))


if __name__ == "__main__":
    import sys

    op, n, path, *args = sys.argv[1:]
    if op == "tasks":
        print(*tasks(int(n), path), sep="\n")
    elif op == "part":
        work(int(n), path, int(args[0]))
    elif op == "run":
        print(report(int(n), path))
    else:
        raise ValueError
