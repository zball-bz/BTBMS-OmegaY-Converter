"""Two families of native fundamental sequences and a proposed matching.

This file tests the claimed formulas on each side, and a conditional bridge.
It never assumes an identity of ranks in order to compute a branch.
The ordinary command needs only Python. --native additionally uses the local
BT reference and Phyrion1343's omega-Y program for independent comparisons.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from collections.abc import Iterable
from pathlib import Path

U = (1, 3, 4, 2, 5, 8, 10)
Q = U + (4, 9, 14, 17, 14)


def kappa(host, ancestor):
    if not 0 <= ancestor < host:
        raise ValueError((host, ancestor))
    return (((host, ()), (ancestor, ())),)


def slot(p):
    return p, ()


R = ((), ((0, kappa(1, 0)), slot(0)))


def printed(g):
    def col(v):
        if not v:
            return "(0)"
        return (
            "("
            + ",".join(str(p + 1) + ("^" + printed(h) if h else "") for p, h in v)
            + ")"
        )

    return "".join(map(col, g)) or "∅"


def csv(v: Iterable[int]):
    return ",".join(map(str, v))


def a(i):
    return (1 << (i + 1)) + i - 6


def block(i):
    t = a(i)
    return (t + (1 << i) + 1, t + (1 << (i + 1)) + 2, t + 5 * (1 << (i - 1)) + 3)


def P(r):
    if r < 2:
        raise ValueError("r must be ≥2")
    return U + (4,) + sum((block(i) + (a(i + 1),) for i in range(2, r + 1)), ())


def B(r):
    return ((),) + tuple(((i - 1, kappa(i, i - 1)),) for i in range(1, r))


def numeral(r, d):
    if not 2 <= d <= r + 2:
        raise ValueError("2 ≤ d ≤ r+2 required")
    return a(r + 1) + 1 + (1 << (r + 1)) - (1 << (r + 2 - d))


def paid(r, d, t):
    """Query before the last bare selector, at current host t."""
    if d <= 3:
        return (slot(t - 1),) * (d - 1)
    return ((t - 1, kappa(t, d - 4)),)


def y_point(r, d):
    return P(r) + (numeral(r, d),)


def b_point(r, d):
    return B(r) + (paid(r, d, r) + (slot(r - 1),),)


def y_branch(r, d, n):
    if not 2 <= d <= r + 2 or n < 0:
        raise ValueError
    v = [a(r + 1)] + [1 << (r + 1 - i) for i in range(1, r + 2)]
    o = []
    for _ in range(n):
        for j in range(d - 2, -1, -1):
            v[j] += v[j + 1]
        o.append(v[0])
    return P(r) + tuple(o)


def b_branch(r, d, n):
    def out(t):
        return paid(r, d, t) + (() if d == r + 2 else ((r - 2, kappa(t, r - 2)),))

    return B(r) + tuple(out(t) for t in range(r, r + n))


def clip(r, d, n):
    """Proposed score of the nth Y child. A hypothesis, not an oracle."""
    m = n + (d == 2)
    if m == 0:
        raise ValueError("Use n≥1 unless d=2")
    t = r + m - 1
    pref = b_branch(r, d, m - 1)
    q = paid(r, d, t)
    if d == r + 2:
        tail = paid(r, d - 1, t) + (slot(t - 1),)
    elif d == r + 1:
        tail = q + (slot(r - 2),)
    elif r == 2:
        tail = q + (slot(0), slot(0))
    else:
        tail = q + ((r - 2, kappa(t, r - 3)), slot(r - 2))
    return pref + (tail,)


def family_data(r, d, n):
    return dict(
        r=r,
        d=d,
        n=n,
        omega=csv(y_point(r, d)),
        bt=printed(b_point(r, d)),
        omega_child=csv(y_branch(r, d, n)),
        bt_child=printed(b_branch(r, d, n)),
        proposed_child=printed(clip(r, d, n)),
        bracket=(n - 1 + (d == 2), n + (d == 2)),
    )


def native_paths(reference, js):
    base = Path(__file__).resolve()
    roots = [base.parent, *base.parents]
    if reference is None:
        for d in roots:
            for tail in [
                "btbms-formalization/checks/python/finite_model.py",
                "finite_model.py",
            ]:
                p = d / tail
                if p.is_file():
                    reference = p
                    break
            if reference:
                break
    if js is None:
        for d in roots:
            for tail in [
                "refs/norm/omega-y/normalization/normal.js",
                "omega-y/normalization/normal.js",
                "tmp/wy-research/refs/norm/omega-y/normalization/normal.js",
            ]:
                p = d / tail
                if p.is_file():
                    js = p
                    break
            if js:
                break
    if not (reference and js):
        raise SystemExit("Specify --bt-reference and --omega-js")
    return Path(reference), Path(js)


def reach(bt, start, target):
    if start < target:
        return False
    wt = bt.word(target)
    while start != target:
        ws = bt.word(start)
        j = 0
        while j < len(wt) and ws[j] == wt[j]:
            j += 1
        if j == len(wt):
            return True
        K = bt.prefix(start, j + 1)
        for n in range(len(wt) + 2):
            Z = bt.step(K, n)
            if Z >= target:
                if Z >= start:
                    raise AssertionError("descent")
                start = Z
                break
        else:
            return False
    return True


def check(rmax=8, nmax=6, native=False, reference=None, js=None):
    checks = []
    points = branches = 0
    if native:
        import importlib.util

        reference, js = native_paths(reference, js)
        src = importlib.util.spec_from_file_location("bt_reference", reference)
        bt = importlib.util.module_from_spec(src)
        src.loader.exec_module(bt)
    for r in range(2, rmax + 1):
        if native:
            assert bt.step(R, r - 1) == B(r)
            checks.append((csv(Q), r - 1, csv(P(r) + block(r + 1))))
        assert P(r)[-1] == a(r + 1)
        for d in range(2, r + 3):
            y = y_point(r, d)
            b = b_point(r, d)
            points += 1
            if d > 2:
                assert y_point(r, d - 1) < y and b_point(r, d - 1) < b
            if native:
                assert reach(bt, bt.step(R, r), b)
                if d == 2:
                    assert reach(bt, b_branch(r, d, 1), clip(r, d, 0))
            for n in range(1, nmax + 1):
                branches += 1
                v = y_branch(r, d, n)
                w = clip(r, d, n)
                lo = n - 1 + (d == 2)
                L = b_branch(r, d, lo)
                H = b_branch(r, d, lo + 1)
                assert L < w < H
                if native:
                    assert bt.step(b, n) == b_branch(r, d, n)
                    assert reach(bt, H, w)
                    checks.append((csv(y), n, csv(v)))
    if native:
        driver = """const E=require(process.argv[1]), e=E.create({maxNodes:1e9,maxWork:2**45});
        const Q=JSON.parse(require('fs').readFileSync(0,'utf8'));
        const seen=new Set();
        for(const [x,n,y] of Q){
          if(!seen.has(x)&&!e.isStandard(x))throw Error('nonstandard '+x);seen.add(x)
          if(e.expand(x,n)!==y)throw Error('branch '+x+'['+n+']');
        }"""
        subprocess.run(
            ["node", "-e", driver, str(js.resolve())],
            input=json.dumps(checks),
            text=True,
            check=True,
        )
    return dict(
        points=points,
        positive_branches=branches,
        checked_with_native=native,
        rank_identity_above_proved_range="conjectural",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--r-max", type=int, default=8)
    p.add_argument("--n-max", type=int, default=6)
    p.add_argument("--show", nargs=3, type=int, metavar=("R", "D", "N"))
    p.add_argument("--native", action="store_true")
    p.add_argument("--bt-reference")
    p.add_argument("--omega-js")
    a0 = p.parse_args()
    if a0.show:
        print(json.dumps(family_data(*a0.show), ensure_ascii=False, indent=2))
    else:
        print(
            json.dumps(
                check(a0.r_max, a0.n_max, a0.native, a0.bt_reference, a0.omega_js)
            )
        )
