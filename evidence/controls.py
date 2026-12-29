"""对样本检查全域猜测的 H 与双向前缀界 P，不以这些界计算译像。"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import islice
from pathlib import Path
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from evidence.replay import inputs
from experimental.ladder import predict
from full import weak_y as wy
from full.fan import Inconsistent, cover, size
from low import bridge
from low.native_bt import _prefix, show_bt


def check(y, highest=3, only_low=False):
    """(j,h,k(0),…,k(最高支))。若未在最高支处覆盖 BT 前缀，j 置为 None。"""
    y = tuple(y)
    if not y or y[-1] == 1 or not wy.standard(y):
        raise ValueError("需要标准极限词")
    if only_low:
        if y > bridge.Y_MAX:
            raise ValueError("超出闭段")
        read = lambda t: bridge.to_BT(t, check=False)
    else:
        read = lambda t: predict(t, check=False)
    b = read(y)
    prior = _prefix(b, size(b) - 1)
    j, k = None, []
    lower = None
    for n in range(highest + 1):
        child = read(wy.step(y, n, check=False))
        if not child < b or (lower is not None and not lower < child):
            raise Inconsistent(f"下支次序有误，支号 {n}")
        lower = child
        if j is None and prior <= child:
            j = n
        k.append(cover(b, child)[0])
    return b, j, k


def batch(param):
    words, n, low = param
    c = Counter()
    best = {}
    errors = []

    def record(what, x, y, b, k):
        v = best.get(what)
        if v is None or x > v[0] or x == v[0] and (len(y), y) < (len(v[1]), v[1]):
            best[what] = (x, y, show_bt(b), tuple(k))

    for y in words:
        try:
            b, j, k = check(y, n, low)
            mu = size(b)
            c["输入"] += 1
            c[f"j={j}"] += 1
            c[f"h={k[0]}"] += 1
            c[f"k({n})−{n}={k[n] - n}"] += 1
            record("j上界", j if j is not None else n + 1, y, b, k)
            record("h上界", k[0], y, b, k)
            record("h−μ", k[0] - mu, y, b, k)
            record("BT原子数", mu, y, b, k)
            record("Y长度", len(y), y, b, k)
            for i in range(3, n + 1):
                c["H 比较"] += 1
                record("i−k(i)", i - k[i], y, b, k)
                if k[i] < i - 1:
                    c["H 反例"] += 1
            if k[0] > mu + 2:
                c["h 反例"] += 1
        except Exception as err:
            c["运行失败"] += 1
            if len(errors) < 5:
                errors.append((y, type(err).__name__, str(err)[:150]))
    return c, best, errors


def run():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--limit", type=int)
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument("--through", type=int, default=3)
    p.add_argument("--low", action="store_true", help="只用闭段独立算法")
    o = p.parse_args()
    if o.through < 3:
        p.error("--through 需要至少为 3")
    seq = (y for y in inputs() if y and y[-1] > 1 and (not o.low or y <= bridge.Y_MAX))
    words = list(islice(seq, o.limit))
    t = monotonic()
    c = Counter()
    best = {}
    chunks = ((words[a : a + 32], o.through, o.low) for a in range(0, len(words), 32))
    print("总计", len(words), flush=True)
    with ProcessPoolExecutor(max_workers=o.jobs) as pool:
        for i, (d, x, errs) in enumerate(pool.map(batch, chunks)):
            for key, value in x.items():
                v = best.get(key)
                if (
                    v is None
                    or value[0] > v[0]
                    or value[0] == v[0]
                    and (len(value[1]), value[1]) < (len(v[1]), v[1])
                ):
                    best[key] = value
            if errs and c["运行失败"] < 20:
                print(*errs, flush=True)
            c += d
            if i % 128 == 127:
                print(
                    "已核对",
                    c["输入"],
                    "秒",
                    round(monotonic() - t),
                    "j/h/偏离量",
                    *(best[s][0] for s in ("j上界", "h上界", "i−k(i)")),
                    "超界",
                    c["j=None"],
                    "运行失败",
                    c["运行失败"],
                    flush=True,
                )
    print("合计", dict(sorted(c.items())), "秒", round(monotonic() - t))
    for item in best.items():
        print(*item)
    if c["运行失败"] or c["H 反例"] or c["h 反例"]:
        raise SystemExit(1)


if __name__ == "__main__":
    run()
