"""在指定的 F-闭合词上复核较小供给见证。见 guard_witness.md。"""

from __future__ import annotations

from collections import Counter

from full import weak_y as wy

from . import deep_alias as da
from .activate import translate
from .arm_guard import _local
from .canonical_scope import remap
from .ladder import Projection
from .whole_guard import positions, private


def _require(ok, why):
    if not ok:
        raise ValueError(why)


def verify(y, *, opened=True, check=True):
    y = tuple(y)
    p = Projection(y, check=check)
    r = p.raw()
    counts = Counter()
    for visible, path, g, _ in private(p, r, da.positions(p, 0, p.N)):
        f = path[-1].item
        if p.rate(f)[2] != len(y):
            continue
        tests = list(positions(visible, path, g))
        if not tests:
            continue
        source = y[:-1]
        low, layers = da.peel(source, limit=len(path) - 1)
        _require(f in low.main and low.rate(f)[2] == len(source), "前缀失去闭合")
        _require(not low.rate(f)[1], "前缀新增饱和")
        _require(len(layers) == len(path), "前缀改变了穿过的各层")
        bodies = [g]
        host = len(visible) - 1
        plus = y + (y[f + 1],)
        if opened and wy.standard(plus):
            p1 = Projection(plus, check=False)
            p1.raw()
            _, old = da.peel(y, limit=len(path))
            _require(old[-1].owner == f and old[-1].pre == g, "开价的原位号不一致")
            data, pos = da.body(p1, f)
            _require(pos[-1] == len(y) and data[-1] == ((p1.N, ()),), "新增头不在末位")
            refs = old[-1].mp
            act = remap(data[:-1], lambda j: refs[j] if j < p1.N else host + j - p1.N)
            bodies.append(act)
        counts["closed"] += 1
        for (level, b, t, k), _tab in tests:
            ix = t - host - 1
            state = layers[level]
            _require(state.start == path[level].start, "供给层的起点改变")
            _require(
                state.start <= b < state.start + len(state.pre) - 1, "早根没有保留后体"
            )
            _require(
                state.pre[: b - state.start + 1] == visible[state.start : b + 1],
                "早根以前的供给前缀有变化",
            )
            body = state.pre[b - state.start + 1 :]
            upper = (g[ix],) + translate(body, b, t - b)
            forecast = _local(upper, t)
            for j, blocks in enumerate(bodies):
                _require(blocks[: ix + 1] == g[: ix + 1], "检验以前的价格发生变化")
                actual = _local(blocks[ix:], t)
                _require(
                    actual <= forecast, f"见证不足 F={f}, b={b}, t={t}, k={k}, open={j}"
                )
                counts["open" if j else "plain"] += 1
                if ix:
                    counts["later"] += 1
                if level + 1 < len(path):
                    counts["deep"] += 1
                if actual > upper:
                    counts["needs_normalization"] += 1
    return counts


if __name__ == "__main__":
    import sys

    from low import parse_y

    samples = sys.argv[1:] or [
        "1,3,4,2,5,8,9",
        "1,3,6,12,13,2,5,11,23,35,37,42,47,48,42,47,48",
        "1,3,4,7,8,2,5,9,16,23,27,27,4,9,18,34,50,59,59",
        "1,3,6,12,13,2,5,11,23,31,35,42,49,53,42,49,52,58,70,78",
        "1,3,6,12,13,2,5,11,23,31,38,48,58,65,75,82,48,58,65,75,81,93,101,107,119,127,133,145,153",
    ]
    for sample in samples:
        print(sample, dict(verify(parse_y(sample))))
