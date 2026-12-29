"""在随附样本中复核底树上界和前四个实际下支。见 tree_guard.md。"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import islice

from full import weak_y as wy
from full.fan import cover

from .alias_check import ensure
from .deep_alias import opening
from .ladder import predict
from .nested import locate
from .tree_guard import check


def sample(y, *, checked=True, steps=False):
    if checked:
        ensure(wy.standard(y), "非标准源词")
    counts = check(y, steps=steps, strict=True, verify_input=False)
    if not y or y[-1] <= 1:
        return counts
    site = locate(y)
    if site.kind != "exterior":
        return counts
    b = site.term
    arms = [predict(wy.step(y, k, check=False), check=False) for k in range(1, 5)]
    offsets = tuple(cover(b, arm)[0] - k for k, arm in enumerate(arms, 1))
    for k in range(3):
        ensure(opening(b, arms[k]) == arms[k + 1], f"实际第 {k + 1} 支回填不等")
    counts["exterior"] += 1
    counts[f"offsets={offsets}"] += 1
    return counts


def _batch(data):
    terms, steps = data
    counts = Counter()
    for y in terms:
        try:
            counts.update(sample(y, steps=steps))
            counts["inputs"] += 1
        except Exception as exc:
            raise RuntimeError(f"复核失败 {y}") from exc
    return counts


def main():
    from evidence.replay import inputs

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--steps", action="store_true", help="对每个中间表也重算底树")
    args = parser.parse_args()
    terms = list(islice(inputs(), args.limit))
    batches = ((terms[i : i + 128], args.steps) for i in range(0, len(terms), 128))
    counts = Counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for part in pool.map(_batch, batches):
            counts.update(part)
    print(dict(counts))


if __name__ == "__main__":
    main()
