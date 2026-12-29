"""Finite comparison for upward BTBMS caps crossing height boundaries.

The default CLI checks vertical caps under the hypotheses in the companion note theory/vertical.md.
With --check-native, also compare against actual long branches of those caps.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from low import bridge
from low import native_bt as bt


def advance(src, query):
    i = j = 0
    while i < len(src) and j < len(query):
        a, b = src[i], query[j]
        i += a <= b
        j += a >= b
    return i


def scan(column, source, query, host):
    return advance(
        tuple(bt._key(h, source) for _, h in column),
        tuple(bt._key(h, host) for _, h in query),
    )


def legal(T):
    """Literal checks of pointer, interior, order, path and owner conditions."""

    def walk(F, prior, owners):
        columns = list(prior)
        for c in F:
            x = len(columns)
            if tuple(sorted(c, reverse=True)) != c:
                return False
            start = x - 1
            for k, (p, h) in enumerate(c):
                if not 0 <= p < x:
                    return False
                r = start
                while r > p:
                    cur = scan(columns[r], r, c[:k], x)
                    if cur >= len(columns[r]):
                        return False
                    r = columns[r][cur][0]
                if r != p:
                    return False
                if p in owners and not bt._key(h, x) < bt._key(owners[p], p):
                    return False
                if h:
                    if any(not col or col[0][0] < x for col in h):
                        return False
                    if not walk(h, columns + [c], dict(owners) | {x: h}):
                        return False
                start = p
            columns.append(c)
        return True

    return walk(T, [], {})


@dataclass(frozen=True)
class Cut:
    t: int
    r: int
    k: int
    trace: tuple
    suffix: tuple
    cap: tuple
    owners: tuple

    def witness(self):
        """One shifted prefix, only through the earlier frame's active owner."""
        r, t, k = self.r, self.t, self.k
        original = self.trace[r]
        q = self.suffix[0][:k]
        cursor = scan(original, r, q, t)
        if r in self.owners and cursor == len(original):
            raise AssertionError("owner exhaustion")
        end = next(a for a in self.owners if a >= r)
        # All real parents of the restored entries are earlier than r.
        restore = bt._copy((original[cursor:],), r, t - r)[0]
        body = bt._copy(self.trace[r + 1 : end + 1], r, t - r)
        word = (q + restore,) + body
        assert len(tuple(bt._word(word))) > len(tuple(bt._word(self.suffix)))
        return word


def vertical(T):
    """Enumerate every upward cap with an earlier-layer root."""

    def walk(F, spine, owners, wrap):
        for i, c in enumerate(F):
            t = len(spine) + i
            for k in range(len(c) + 1):
                first = c[k][0] + 1 if k < len(c) else 0
                stop = min(len(spine), c[k - 1][0] + 1 if k else t)
                for r in range(first, stop):
                    cap = wrap(F[:i] + (c[:k] + ((r, ()),),))
                    if not legal(cap):
                        continue
                    yield Cut(t, r, k, spine + F[:i], F[i:], cap, owners)
            for k, (p, h) in enumerate(c):
                if not h:
                    continue

                def enter(z):
                    return wrap(F[:i] + (c[:k] + ((p, z),),))

                yield from walk(h, spine + F[:i] + (c[: k + 1],), owners + (t,), enter)

    if not legal(T):
        raise ValueError("输入未通过 BT 语法及祖先条件")
    yield from walk(T, (), (), lambda x: x)


def owner_trace(T):
    flat = ()
    while T and T[-1] and T[-1][-1][1]:
        flat += T
        T = T[-1][-1][1]
    return flat + T


def check(T, native=False):
    count = Counter()
    for item in vertical(T):
        r, t = item.r, item.t
        test = item.witness()
        current = item.suffix
        # Verify the owner cursor computed in the original trace.
        capstack = owner_trace(item.cap)
        Q = current[0][: item.k]
        assert scan(capstack[r], r, Q, t) == scan(item.trace[r], r, Q, t)
        result = current < test
        count["owner" if r in item.owners else "body"] += 1
        if item.suffix[0] == test[0]:
            count["head_tie"] += 1
        count["pass" if result else "fail"] += 1
        if native:
            # Coverage at this finite bound is equivalent to kernel success.
            n = len(tuple(bt._word(T))) + 1
            answer = bt.bt_step(item.cap, n)
            assert (T < answer) == result, (bt.show_bt(T), item)
    return count


def survey(count, seed=4419):
    R = Random(seed)
    samples = {
        bridge.BT_MAX,
        bridge.BT_D,
        bridge.BT_OMEGA,
        bt.parse_bt("(0)(1^(2)(3^(4,3)))"),
        bt.parse_bt("(0)(1^(2,1))(1,1,1)"),
        bt.parse_bt("(0)(1^(2,1),1^(2))"),
    }
    start = list(sorted(samples))
    for _ in range(count):
        T = R.choice(start)
        for _ in range(16):
            if not T:
                break
            n = R.randrange(4)
            U = bt.bt_step(T, n)
            T = U if len(tuple(bt._word(U))) <= 19 else bt.bt_step(T, 0)
            if T:
                samples.add(T)
    total = Counter()
    for T in sorted(samples):
        total.update(check(T, True))
    total["inputs"] = len(samples)
    return total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("term", nargs="?", default="(0)(1^(2)(3^(4,3)))")
    parser.add_argument("--check-native", action="store_true")
    parser.add_argument("--sample", type=int)
    opts = parser.parse_args()
    if opts.sample is not None:
        result = survey(opts.sample)
    else:
        T = bt.parse_bt(opts.term)
        result = check(T, opts.check_native)
        result["failed_caps"] = [
            bt.show_bt(c.cap) for c in vertical(T) if not c.suffix < c.witness()
        ]
    print(json.dumps(result, ensure_ascii=False, indent=2))
