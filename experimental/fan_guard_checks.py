"""取真实 BT 下降，检查正层首次超过支撑的语法支与等级支相差 1。"""

from collections import Counter
from random import Random

from full.fan import size
from low import bridge
from low.native_bt import _prefix, bt_step

from . import fan_binary as binary
from .fan_aperture import guards


def run(seeds, count, steps):
    rng = Random(2381)
    stats = Counter()
    seen = set()
    for y in seeds:
        first = bridge.to_BT(y)
        for _ in range(count):
            b = first
            for _ in range(steps):
                if not b or size(b) > 110:
                    break
                if b not in seen:
                    seen.add(b)
                    if binary.ep.is_epsilon(b) and binary.frame(b) is not None:
                        stats["forms"] += 1
                        for x in guards(b):
                            assert x.syntax_step is not None
                            if x.layer:
                                assert x.rank_step == x.syntax_step - 1
                                stats["one"] += 1
                            stats[x.layer] += 1
                            stats["cells"] += 1
                if rng.randrange(6) == 0:
                    b = _prefix(b, rng.randrange(size(b) + 1))
                else:
                    b = bt_step(b, rng.choice([0, 0, 1, 1, 2, 2, 3, 4]))
    print(stats)
    return stats


def test():
    heads = (
        (1, 2, 4, 8),
        (1, 2, 4, 7, 11, 16, 22),
        (1, 2, 4, 7, 11, 16),
        (1, 2, 4, 7, 11),
        (1, 2, 4, 7, 10, 13),
    )
    a = run(heads, 750, 15)
    b = run(
        ((1, 2, 4, 7, 11, 16, 22, 29), (1, 2, 4, 7, 11, 16, 22, 29, 37, 46)), 220, 18
    )
    assert a["one"] == 21011 and b["one"] == 6424


if __name__ == "__main__":
    test()
