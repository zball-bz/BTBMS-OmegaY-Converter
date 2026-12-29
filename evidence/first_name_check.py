"""直接按原生可达性展开一槽四字母的初始树。检查两个方向及全部相邻次序。"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from experimental import closed_forests as cf
from experimental import first_name as fn
from full import palette
from full.embedding import bt_standard
from full.normal_y import normalize
from full.weak_y import standard
from low.native_bt import show_bt


def _fees(x, alphabet):
    if alphabet == "four":
        return [fn.letter(x, j) for j in range(4)]
    u = ((), ((0, ()),))
    inners = [((),), ((), ())]
    if alphabet == "seven":
        inners.extend([u, u + (((0, ()),),)])
    return (
        [()]
        + [cf.height(x, (0, z)) for z in inners]
        + [fn.letter(x, 2), fn.letter(x, 3)]
    )


def _more(b, path, keys, has, alphabet):
    """首父必在上一点的首父链上。其余资格按真正 BT 判据单独检查。"""
    i = len(b)
    fees = _fees(i, alphabet)
    for j, p in enumerate(path):
        for d, h in enumerate(fees):
            t = b + (((p, h),),)
            if bt_standard(t):
                yield (
                    t,
                    path[: j + 1] + (i,),
                    keys + (((p, d),),),
                    has or d == len(fees) - 2,
                )


def _cases(alphabet, n, b, path, keys, has):
    if len(b) > 1:
        yield b, keys, has
    if len(b) <= n:
        for z in _more(b, path, keys, has, alphabet):
            yield from _cases(alphabet, n, *z)


def _jobs(alphabet, n, split, b=((),), path=(0,), keys=((),), has=False):
    if len(b) > min(n, split):
        yield (alphabet, n, b, path, keys, has)
        return
    if len(b) > 1:
        yield (alphabet, 0, b, path, keys, has)
    for row in _more(b, path, keys, has, alphabet):
        yield from _jobs(alphabet, n, split, *row)


def _test(pack):
    data, compare = pack
    c = Counter()
    last = ()
    first = ()
    for b, keys, has in _cases(*data):
        c["all"] += 1
        if has:
            c["old_name"] += 1
            if not palette.standard(keys):
                c["missed_by_static"] += 1
        program = fn if has else cf
        raw = program.raw(b)
        y = normalize(raw)
        if not standard(y):
            raise AssertionError(("正向失标", show_bt(b), y))
        try:
            r = program.predict(y, check=False)
        except Exception as exc:
            raise AssertionError(("反向读入", show_bt(b), y)) from exc
        if r != b:
            raise AssertionError(("反向还原", show_bt(b), y, show_bt(r)))
        if last and (b <= last[0] or y <= last[1]):
            raise AssertionError(("严格性", show_bt(last[0]), last[1], show_bt(b), y))
        last = b, y
        if not first:
            first = last
        if compare and has:
            from experimental import multi_jump as mj

            if y <= mj.Y_TOP:
                if mj.predict(y) != b:
                    raise AssertionError(("低段对照", show_bt(b), y))
                c["low"] += 1
    return c, first, last


def run(length=4, jobs=1, compare=False, alphabet="four"):
    if not (length > 0 and jobs > 0):
        raise ValueError("长度与并行数须为正")
    result = Counter()
    tasks = ((data, compare) for data in _jobs(alphabet, length, 4))
    last = ()
    with ProcessPoolExecutor(jobs) as pool:
        for c, a, z in pool.map(_test, tasks):
            if last and (last[0] >= a[0] or last[1] >= a[1]):
                raise AssertionError(
                    ("批次严格性", show_bt(last[0]), last[1], show_bt(a[0]), a[1])
                )
            result += c
            last = z
    return dict(result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--length", type=int, default=4)
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument(
        "--compare", action="store_true", help="在交叠部分复查到 1,4 的独立算法"
    )
    p.add_argument("--alphabet", choices=("four", "five", "seven"), default="four")
    print(run(**vars(p.parse_args())))
