"""用独立的候选投影复核显式分支系列，并以真实展开验两侧。"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from concurrent.futures import ProcessPoolExecutor

from evidence import bottom_up as family
from experimental.ladder import invert_digits, predict
from experimental.ordinary_check import check as ordinary
from full import weak_y as wy
from full.fan import reconstruct
from low.native_bt import bt_step


def check(r_max, n_max, *, roundtrip=False, r_min=2):
    count = 0
    branches = 0
    for r in range(r_min, r_max + 1):
        for d in range(2, r + 3):
            count += 1
            y = family.y_point(r, d)
            b = family.b_point(r, d)
            assert predict(y, verify=True) == b
            if roundtrip:
                assert invert_digits(b) == y
            for n in range(1, n_max + 1):
                branches += 1
                z = family.y_branch(r, d, n)
                assert wy.step(y, n, check=False) == z
                t = family.clip(r, d, n)
                m = n + int(d == 2)
                assert bt_step(b, n) == family.b_branch(r, d, n)
                assert bt_step(b, m - 1) < t < bt_step(b, m)
                assert predict(z, verify=True) == t, (r, d, n)
            assert ordinary(y).term == b
            result = reconstruct(y, lambda u: predict(u, check=False))
            assert result.b == b
    return dict(points=count, branches=branches, roundtrip=roundtrip, proof=False)


def task(args):
    r, n, rt = args
    out = check(r, n, roundtrip=rt, r_min=r)
    print("r", r, out["points"], out["branches"], flush=True)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--r-max", type=int, default=6)
    p.add_argument("--n-max", type=int, default=6)
    p.add_argument("--roundtrip", action="store_true")
    p.add_argument("--jobs", type=int, default=1)
    a = p.parse_args()
    if a.jobs > 1:
        with ProcessPoolExecutor(max_workers=a.jobs) as pool:
            results = list(
                pool.map(
                    task, [(r, a.n_max, a.roundtrip) for r in range(a.r_max, 1, -1)]
                )
            )
        print(
            json.dumps(
                dict(
                    points=sum(p["points"] for p in results),
                    branches=sum(p["branches"] for p in results),
                    roundtrip=a.roundtrip,
                    proof=False,
                )
            )
        )
    else:
        print(json.dumps(check(a.r_max, a.n_max, roundtrip=a.roundtrip)))
