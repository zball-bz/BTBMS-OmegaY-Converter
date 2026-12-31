"""Differential tests of the public converters against the original Python sources.

Use --full for the 75,354 ordinary cases. Only the tests import Python code.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from itertools import islice, product
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from experimental import grade_gap as gap
from experimental import grade_pair as pair
from experimental import graded_letters as core
from experimental.all_bt_checks import cuts
from experimental.all_y_checks import tree
from experimental.branch_chain import Chain
from experimental.high_slice_checks import cases
from full import grade_order_y as record
from full import grades
from full.weak_y import pairs
from low.native_bt import bt_step, show_bt
from low.plain_y import show_y


def backends(native: Path | None, wasm: Path | None):
    if native:
        yield "native", [str(native.resolve()), "--batch"]
    if wasm:
        yield "wasm", ["node", str(ROOT / "cpp/tests/wasm_batch.mjs"), str(wasm.resolve())]


def ordinary(full):
    for y in tree((), 6 if full else 4, 9 if full else 6):
        yield y, core.predict(y)
    size = 9 if full else 6
    for b, _, _ in cuts((), 0, size, size):
        yield core.invert(b), b


def branch_paths():
    for d in range(4):
        for n in range(5):
            for params in product(range(3), repeat=n):
                b = core.B_TOP
                for i in (d, *params):
                    b = bt_step(b, i)
                code = grades.encode(b)
                path = "M" + "".join(f"[{k}]" for k in (d, *params))
                y = Chain.path(d, *params).y() if n <= d else None
                yield "bt", path, y, gap.format_bt(code)
    rng = Random(26)
    for d in (*range(4, 13), 999999):
        for i in range(6 + (d <= 12)):
            params = tuple([1] * d) if i == 6 else tuple(rng.randint(0, 2) for _ in range(min(d, 7)))
            chain = Chain.path(d, *params)
            path = "M" + "".join(f"[{k}]" for k in (d, *params))
            yield "bt", path, chain.y(), gap.format_bt(chain.code())


def compact():
    rng = Random(1295)
    for y in (
        (1, 1000002, 2000004, 2000004),
        (1, 19, 1328, 106620),
        (1, 23, 1939, 396819),
        (1, 10**48 + 903),
    ):
        yield y, pair.predict(y)
    for size in (5, 8, 11):
        for y in cases(8, size, 16, 51 + size, False):
            labels = [0, 1] + sorted(rng.sample(range(12, 1000000), 10))
            z = record.restore(record.move(record.encode(y), labels))
            yield z, pair.predict(z)


def suite(full):
    for y, b in ordinary(full):
        compact_bt = gap.format_bt(grades.encode(b, check=False))
        yield "y", show_y(y), y, compact_bt
        yield "bt", show_bt(b), y, compact_bt
    for y, b in compact():
        compact_bt = gap.format_bt(b)
        yield "y", show_y(y), y, compact_bt
        yield "bt", compact_bt, y, compact_bt
    yield from branch_paths()


def compare(commands, rows):
    inputs = "".join(f"{k}\t{s}\n" for k, s, _, _ in rows)
    for name, args in commands:
        result = subprocess.run(
            args, input=inputs, text=True, check=True, capture_output=True, timeout=300
        )
        lines = result.stdout.splitlines()
        if len(lines) != len(rows):
            raise ValueError((name, "wrong row count", len(lines), len(rows)))
        for (k, s, y, b), line in zip(rows, lines):
            answer = json.loads(line)
            if not answer.get("roundtrip") or answer["compact_bt"] != b:
                raise ValueError((name, k, s, b, line[:1024]))
            if y is not None and show_y(y) != answer["y"]:
                raise ValueError((name, k, s, show_y(y), answer["y"]))
            if y is not None and len(y) <= 32:
                refs = [
                    [p, j, "".join(f"({u},{d})" for u, d in pairs(h)), i == 0]
                    for j, col in enumerate(record.encode(y))
                    for i, (p, h) in enumerate(col)
                ]
                if refs != answer["records"]:
                    raise ValueError((name, "ancestor records", s))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--native", type=Path)
    p.add_argument("--wasm", type=Path)
    p.add_argument("--full", action="store_true")
    args = p.parse_args()
    commands = list(backends(args.native, args.wasm))
    if not commands:
        p.error("supply --native and/or --wasm")
    source = iter(suite(args.full))
    checked = 0
    while batch := list(islice(source, 4096)):
        compare(commands, batch)
        checked += len(batch)
        print(
            f"Matched {checked:,} requests per backend ({', '.join(x[0] for x in commands)})", flush=True
        )


if __name__ == "__main__":
    main()
