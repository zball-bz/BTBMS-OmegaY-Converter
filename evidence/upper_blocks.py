"""Closed branch formulas from Z,8 to Z,14, with native expansion tests.

Cross-system equalities in this file are hypotheses. Each expansion on one
side is computed separately and can be checked against a reference engine.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from low import bridge as api
from low import native_bt

if __package__:
    from .bottom_up import native_paths
else:
    from bottom_up import native_paths

Z = (1, 3, 4, 2, 5, 8, 10, 4, 9, 14, 17)
B = api.parse_bt("(0)(1^(2,1))")
D = api.parse_bt("(0)(1^(2,1))(1,1)(3^(4,3))")
T = {
    8: B + api.parse_bt("(1,1,1)"),
    9: B + api.parse_bt("(1^(3))"),
    10: B + api.parse_bt("(2)"),
    11: B + api.parse_bt("(2,1)"),
    12: B + api.parse_bt("(2,1)(1,1)(4^(5,4))(5,4)"),
    13: B + api.parse_bt("(2,1,1)"),
    14: api.parse_bt("(0)(1^(2,1),1)"),
}


def bare(*parents):
    return tuple((p, ()) for p in parents)


def mark(p, z):
    return ((p, (bare(z, p),)),)


def y_block(i, r):
    if r == 10:
        return 9, 14, 17
    if r == 11:
        return tuple(8 * (i - 1) + k for k in (10, 13, 16, 18, 12, 17, 22, 25))
    if r == 12:
        return tuple(7 * i + k for k in (4, 9, 14, 17))
    if r in (8, 13):
        a = 4 + i * (i + 5) // 2 if r == 8 else 4 + i * (i + 7)
        return a, a + i + 5, a + 2 * i + 10, a + 3 * i + 13
    if r not in (9, 14):
        raise ValueError("unsupported row")
    h = 1 << i
    a = 4 * h if r == 9 else 8 * h + i - 4
    return a, a + 4 * h + 1, a + 8 * h + 2, a + 10 * h + 3


def y_branch(r, n):
    return Z + tuple(z for i in range(1, n + 1) for z in y_block(i, r))


def bt_branch(r, n):
    if r == 8:
        return B + sum(
            ((bare(2 * i, 2 * i), mark(2 * i + 2, 2 * i + 3)) for i in range(n)), ()
        )
    if r == 9:
        return B + (bare(*([0] * (n + 1))),)
    if r == 10:
        return B + tuple(mark(0, 2 + i) for i in range(n))
    if r == 11:
        return B + sum(
            ((bare(2 * i + 1), mark(2 * i + 2, 2 * i + 3)) for i in range(n)), ()
        )
    if r == 12:
        return T[r][:-1] + sum(
            ((bare(4 + 2 * i, 0), mark(5 + 2 * i, 6 + 2 * i)) for i in range(n)), ()
        )
    if r == 13:
        if not n:
            return B
        return (
            T[11]
            + (mark(2, 3),)
            + sum(
                (
                    (bare(3 + 2 * i, 2 + 2 * i), mark(4 + 2 * i, 5 + 2 * i))
                    for i in range(n - 1)
                ),
                (),
            )
        )
    if r == 14:
        return ((),) + tuple(mark(i, i + 1) for i in range(n))
    raise ValueError("unsupported row")


def proposed(r, n):
    if n == 0:
        return D
    if r == 8:
        return bt_branch(8, n + 1)
    if r == 9:
        return bt_branch(9, n + 1) + (mark(2, 3),)
    if r == 10:
        p = n + 2
        return (
            bt_branch(10, n)
            + (bare(0, 0),)
            + tuple(mark(p, p + i + 1) for i in range(n + 1))
        )
    if r == 11:
        p = 2 * n
        return bt_branch(11, n) + (bare(p, p), mark(p + 2, p + 3))
    if r in (12, 13):
        return bt_branch(r, n)
    if r == 14:
        return bt_branch(14, n + 1)
    raise ValueError("unsupported row")


def prefix(full, short):
    word = tuple(native_bt._word(short))
    assert native_bt._prefix(full, len(word)) == short, (full, short)
    return short


def check_anchors(step):
    # Each anchor lies on a real descent from T[14], via safe prefixes.
    v = prefix(step(T[14], 2), B + api.parse_bt("(2^(3))"))
    v = step(v, 1)
    v = step(v, 1)
    v = prefix(v, B + api.parse_bt("(2,1^(3))"))
    assert step(v, 2) == T[13]
    prefix(T[13], T[11])
    prefix(T[11], T[10])
    v = prefix(step(T[13], 1), T[11] + api.parse_bt("(3)"))
    v = prefix(step(v, 1), T[11] + api.parse_bt("(2)"))
    v = prefix(step(v, 1), T[11] + api.parse_bt("(1^(4))"))
    assert step(step(v, 2), 1) == T[12]
    v = prefix(step(T[10], 1), T[9])
    assert step(v, 2) == T[8]


def check_clip(step, r, n):
    z = proposed(r, n)
    if r == 8:
        assert z == bt_branch(8, n + 1)
    if r == 9:
        assert bt_branch(9, n + 1) < z < bt_branch(9, n + 2)
        assert step(bt_branch(9, n + 2), 1) == z
    if r in (10, 11):
        assert bt_branch(r, n) < z < bt_branch(r, n + 1)
        prev = bt_branch(r, n)
        p = 0 if r == 10 else 2 * n
        w = bt_branch(r, n + 1)
        if r == 11:
            arm = prefix(w, prev + (bare(p + 1),))
            w = step(arm, 1)
        small = prev + (((p, (bare(len(prev)),)),),)
        small = prefix(step(w, 1), small)
        assert step(step(small, 2), 1) == z, (r, n)
    if r in (12, 13) and n:
        assert z == bt_branch(r, n)
    if r == 14 and n:
        assert z == bt_branch(14, n + 1)


def run(max_n, native=False, bt_reference=None, omega_js=None):
    if max_n < 1:
        raise ValueError("need max_n ≥ 1")
    ref = None
    if native:
        root, js = native_paths(bt_reference, omega_js)
        spec = importlib.util.spec_from_file_location("bt_native", root)
        ref = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ref)

    def step(t, n):
        out = api.bt_step(t, n)
        if ref is not None:
            assert ref.step(t, n) == out
        return out

    check_anchors(step)
    queries = []
    for r in T:
        assert api.plain_y.reachable(Z + (23,), Z + (r,))
        for n in range(max_n + 1):
            y = y_branch(r, n)
            assert api.y_step(Z + (r,), n) == y
            assert step(T[r], n) == bt_branch(r, n)
            check_clip(step, r, n)
            if n:
                assert proposed(r, n - 1) < proposed(r, n)
            queries.append([api.show_y(Z + (r,)), n, api.show_y(y)])
    if native:
        script = r"""
        const e=require(process.argv[1]).create({maxWork:2**46,maxNodes:1e8});
        for(const [w,n,v] of JSON.parse(require('fs').readFileSync(0,'utf8'))){
         if(n===0&&!e.isStandard(w))throw Error(w);
         if(e.expand(w,n)!==v)throw Error(w+'['+n+']');
        }"""
        subprocess.run(
            ["node", "-e", script, str(js.resolve())],
            input=json.dumps(queries),
            text=True,
            check=True,
        )
    return {
        "anchors": 7,
        "branches_per_system": len(queries),
        "external_engines": native,
        "rank_pairing": "conjectural",
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--show", type=int, nargs=2, metavar=("R", "N"))
    cli.add_argument("--max-n", type=int, default=16)
    cli.add_argument("--native", action="store_true")
    cli.add_argument("--bt-reference")
    cli.add_argument("--omega-js")
    a = cli.parse_args()
    if a.show:
        r, n = a.show
        if r not in T or n < 0:
            cli.error("8 ≤ R ≤ 14 and N ≥ 0 required")
        out = {
            "y": api.show_y(Z + (r,)),
            "bt_candidate": api.show_bt(T[r]),
            "n": n,
            "y_child": api.show_y(y_branch(r, n)),
            "bt_child": api.show_bt(bt_branch(r, n)),
            "candidate_for_y_child": api.show_bt(proposed(r, n)),
        }
    else:
        out = run(a.max_n, a.native, a.bt_reference, a.omega_js)
    print(json.dumps(out, ensure_ascii=False, indent=2))
