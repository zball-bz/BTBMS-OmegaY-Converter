"""复核未规范私段上的整层界，以及正规后的所有跨层后段界。"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import islice
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from evidence.replay import inputs
from experimental import arm_guard_multi, ladder, whole_guard
from experimental.alias_check import ensure


def verify(params):
    words, thorough, edits = params
    counts = Counter()
    for y in words:
        if 2 not in y or len(y) < 4:
            continue
        try:
            initial = whole_guard.check(y, steps=edits, verify_input=False)
            if initial:
                counts["tested_source"] += 1
            counts += initial
            if thorough:
                X = ladder.Projection(y, check=False).raw()
                if any(len(H) > 1 for col in X for _, H in col):
                    failure = arm_guard_multi.failure(X)
                    ensure(failure is None, str(failure))
                    counts["downward_cuts"] += 1
        except Exception as err:
            raise ValueError(f"{y} {err}") from err
    return counts


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument(
        "--edits", action="store_true", help="同时检查每一轮最短周期改写，可能极慢"
    )
    p.add_argument("--cuts", action="store_true", help="另做带外号截止的全部检验")
    p.add_argument("--limit", type=int)
    a = p.parse_args()
    Y = list(islice(inputs(), a.limit))
    print("样本数", len(Y), flush=True)
    total = Counter()
    items = [(Y[i : i + 125], a.cuts, a.edits) for i in range(0, len(Y), 125)]
    with ProcessPoolExecutor(max_workers=a.jobs) as p:
        for i, part in enumerate(p.map(verify, items), 1):
            total += part
            if i % 200 == 0:
                print("已读", i * 125, dict(total), flush=True)
    print("合计", dict(total))
