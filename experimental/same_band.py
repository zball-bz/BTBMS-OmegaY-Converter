"""将弱降的弱 ω-Y 有界词列嵌回同一初段。另见 same_band.md。"""
from __future__ import annotations

from bisect import bisect_left
from functools import lru_cache
from typing import Callable

from full import weak_y as wy
from full.stacks import Entry, Stack, Word, fits, insert_word


@lru_cache(maxsize=512)
def _block(word: Word, d: int) -> Word:
    if not fits(word, d):
        raise ValueError("块内下标不是指定初段的标准词")
    head = (wy.extend((), 0, d),)
    table = [()]
    for column in wy.encode(word, check=False):
        table.append(head + tuple(wy.moved(h, 0, 1) for h in column))
    return wy.decode(table, check=True)


def wrap(keys: Stack, d: int) -> Word:
    """将 E_d 中的有限弱降串写为 E_d 中的一个词。"""
    if type(d) is not int or d < 0:
        raise ValueError("维数须为非负整数")
    if any(x < y for x, y in zip(keys, keys[1:])):
        raise ValueError("必须为弱降串")
    return tuple(j for x in keys for j in _block(x, d))


def unwrap(word: Word, d: int) -> Stack:
    """在像上反查。拒绝缺失公共根、重命名不合法及不弱降的输入。"""
    word = tuple(word)
    if not fits(word, d):
        raise ValueError("输入超出指定初段或不标准")
    cuts = [i for i, n in enumerate(word) if n == 1] + [len(word)]
    result = []
    for i, j in zip(cuts, cuts[1:]):
        table = []
        for col in wy.encode(word[i:j])[1:]:
            if col[0] != wy.extend((), 0, d):
                raise ValueError("缺少指定的公共根分量")
            if any(h and h[0][1] == 0 for h in col[1:]):
                raise ValueError("旧地址引用了新增的公共根")
            table.append(tuple(wy.moved(h, 1, -1) for h in col[1:]))
        result.append(wy.decode(table))
    result = tuple(result)
    if wrap(result, d) != word:
        raise ValueError("输入不在像中")
    return result


def probe_below(upper: Stack, trial: Word, d: int) -> Stack | None:
    """寻找小于 upper 且输出达到 trial 的一个栈。"""
    if not upper:
        return None
    pre, last = upper[:-1], upper[-1]
    if wrap(pre, d) >= trial:
        return pre
    if not last:
        return None
    n = 1
    while True:
        low = ((last[:-1],) * n if last[-1] == 1 else (wy.step(last, n),))
        candidate = pre + low
        if wrap(candidate, d) >= trial:
            return candidate
        if n > len(trial):
            return None
        n = min(n * 2, len(trial) + 1)


class Recorder:
    """给定一层上的标号函数和首末项，采用同维封装执行 full.stacks 的插入法。"""

    def __init__(self, d: int, top, first, successor: Callable, label: Callable):
        self.d, self.first = d, first
        self.successor, self.label = successor, label
        stack = (self._key((top,)),)
        self.entries = [Entry(top, (top,), stack, wrap(stack, d), ())]

    def _key(self, trail) -> Word:
        key = tuple(self.label(trail))
        if not fits(key, self.d):
            raise ValueError("历史标号超出指定初段或不标准")
        return key + (1,)

    def add(self, point) -> Word:
        if not self.first <= point <= self.entries[-1].point:
            raise ValueError("输入未落在此层")
        i = bisect_left(self.entries, point, key=lambda e: e.point)
        old = self.entries[i]
        if old.point == point:
            return old.code
        trail = old.trail + (point,)
        key = self._key(trail)
        if key >= old.value[-1]:
            raise ValueError("历史标号没有严格下降")
        val = insert_word(old.floor, key, len(self.entries) + 1)
        if not old.floor < val < old.value:
            raise ValueError("插入项不在保留区间内")
        code = wrap(val, self.d)
        self.entries.insert(i, Entry(point, trail, val, code, old.floor))
        old.floor = val
        return code

    def reserve(self, trial: Word):
        """按预定日程穿插查询。返回之后仍保证最小覆盖点不变。"""
        trial = tuple(trial)
        if not wy.standard(trial):
            raise ValueError("查询词不标准")
        i = bisect_left(self.entries, trial, key=lambda e: e.code)
        if i == len(self.entries):
            raise ValueError("查询词越过本层上界")
        right = self.entries[i]
        if right.code == trial:
            return right.point
        lower = probe_below(right.value, trial, self.d)
        if lower is None:
            return right.point
        right.floor = max(right.floor, lower)
        return self.first if i == 0 else self.successor(self.entries[i - 1].point)


def test():
    import random
    rng = random.Random(721)

    def words(d, length, cap):
        def rec(word):
            yield word
            if len(word) == length:
                return
            for n in range(1, cap + 1):
                v = word + (n,)
                if not wy.standard(v):
                    return
                yield from rec(v)
        yield ()
        yield (1,)
        for j in range(1, d + 3):
            yield from rec((1, j))

    count = 0
    for d in range(4):
        source = list(words(d, 7 - d // 2, 10))
        outputs = [wrap((x,), d) for x in source]
        assert all(x < y for x, y in zip(outputs, outputs[1:]))
        for x, y in zip(source, outputs):
            assert fits(y, d) and unwrap(y, d) == (x,)
        count += len(source)
        for _ in range(800):
            seq = tuple(sorted(rng.choices(source, k=rng.randrange(2, 5)), reverse=True))
            code = wrap(seq, d)
            assert fits(code, d) and unwrap(code, d) == seq
        rec = Recorder(d, 12, 0, lambda x: x + 1, lambda h: (1,) * h[-1])
        moves = list(range(12))
        rng.shuffle(moves)
        queries = []
        for x in moves:
            y = rec.add(x)
            for z in (y, y[:-1]):
                queries.append((z, rec.reserve(z)))
        for z, ans in queries:
            assert ans == next(e.point for e in rec.entries if e.code >= z)
        assert all(a.code < b.code for a, b in zip(rec.entries, rec.entries[1:]))
    print(f"通过 {count} 个单块、3200 个多块和 96 个最小覆盖查询。")


if __name__ == "__main__":
    test()
