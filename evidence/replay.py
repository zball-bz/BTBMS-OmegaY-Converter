"""复验给定语料的候选值、真实可达、严格序，另可检查局部条件。"""

from __future__ import annotations

import argparse
import lzma
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import islice
from pathlib import Path
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from experimental import ladder, nested, strict_alias
from experimental.alias_check import ensure
from full import embedding as emb
from full import weak_y as wy
from low import bridge as b
from low.native_bt import show_bt


def inputs():
    with lzma.open(Path(__file__).with_name("corpus.txt.xz"), "rt") as f:
        for row in f:
            yield tuple(int(x) for x in row.split(","))


def verify(params):
    ys, cert, deep, rt = params
    last = None
    start = None
    counts = Counter()
    failures = []
    for y in ys:
        try:
            ensure(wy.standard(y), "源词非标准")
            q = ladder.predict(y, check=False, verify=True)
            if last:
                ensure(
                    last[0] < y and last[1] < q,
                    "与前一个样本不严格递增 " + str(last[0]) + " " + show_bt(last[1]),
                )
            last = (y, q)
            if start is None:
                start = last
            ensure(emb.bt_standard(q), "真实 BT 检查未通过")
            counts["标准输入及可达输出"] += 1
            if y <= b.Y_MAX:
                ensure(q == b.to_BT(y), "低段两算法不符")
                counts["两算法一致"] += 1
            if (
                rt
                and len(y) <= 21
                and max(y) < 1000
                and counts["标准输入及可达输出"] % rt == 1 % rt
            ):
                ensure(ladder.invert_digits(q) == y, "逐位反查未通过")
                counts["逐位反查"] += 1
            if (cert or deep) and y[-1] > 1:
                w = nested.inspect(y, native=False) if cert else nested.locate(y)
                counts[w.kind] += 1
                if deep and w.kind == "exterior":
                    for i in (1, 2, 4):
                        strict_alias.certify(y, i, site=w)
                        counts["跨层严格序支"] += 1
        except Exception as e:
            reason = type(e).__name__ + " " + str(e)[:135]
            counts["失败"] += 1
            if len(failures) < 3:
                failures.append((y, reason))
    return start, last, counts, failures


def run():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--limit", type=int, help="只检查开头若干词")
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument("--local", action="store_true", help="逐词重放局部充分条件")
    p.add_argument(
        "--exterior", action="store_true", help="对跨层情形另外检查合成对角不等式"
    )
    p.add_argument(
        "--roundtrip", type=int, default=0, help="按给定间隔从短词抽样作逐位反查"
    )
    opts = p.parse_args()
    y = list(islice(inputs(), opts.limit))
    t = monotonic()
    c = Counter()
    last = None
    k = 64
    print("样本数", len(y), flush=True)
    chunks = (
        (y[i : i + k], opts.local, opts.exterior, opts.roundtrip)
        for i in range(0, len(y), k)
    )
    with ProcessPoolExecutor(max_workers=opts.jobs) as pool:
        for j, (a, z, d, bad) in enumerate(pool.map(verify, chunks)):
            if last and a:
                if not last[0] < a[0] or not last[1] < a[1]:
                    d["失败"] += 1
                    bad.append((a[0], "块边界顺序错误"))
            if z:
                last = z
            if bad and c["失败"] <= 20:
                print(*bad, flush=True)
            c += d
            if j % 160 == 159:
                print(
                    "已读",
                    (j + 1) * k,
                    dict(c),
                    "秒",
                    round(monotonic() - t),
                    flush=True,
                )
    print("合计", dict(c), "秒", round(monotonic() - t), flush=True)
    if c["失败"] or c["标准输入及可达输出"] != len(y):
        sys.exit(1)


if __name__ == "__main__":
    run()
