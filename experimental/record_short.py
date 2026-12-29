"""只用有限对照表及原生比较，计算 ≤4 位的正向及其像集内的逆向。见 record_edges.md。"""

from __future__ import annotations

import lzma
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path

from full import grade_order_y as rec
from low.plain_y import parse_y, show_y

from . import grade_gap as gp
from . import record_edges as edges


def numbers(line):
    return tuple(map(int, line.split(b","))) if line else ()


def index_path(path):
    return path.with_name(path.stem + "-index.xz")


def index(data, path, block=4096):
    """把 export 的无表头文件按行分成独立 xz 流。索引存首词与压缩偏移。"""
    import itertools

    if block <= 0:
        raise ValueError("分块长度必须为正")
    path = Path(path)
    ix = index_path(path)
    if Path(data).resolve() in (path.resolve(), ix.resolve()):
        raise ValueError("源文件和输出文件必须不同")
    count = 0
    with (
        lzma.open(data, "rb") as source,
        path.open("wb") as target,
        lzma.open(ix, "wb") as ids,
    ):
        while part := list(itertools.islice(source, block)):
            first = part[0].split(b"\t")[0]
            v = lzma.compress(b"".join(part), preset=4)
            off = target.tell()
            target.write(v)
            ids.write(
                first + b"\t" + str(off).encode() + b"\t" + str(len(v)).encode() + b"\n"
            )
            count += len(part)
    return count


class Table:
    def __init__(self, path=edges.SAMPLE):
        self.path = Path(path)
        self.starts = []
        self.spans = []
        with lzma.open(index_path(self.path), "rb") as f:
            for line in f:
                y, pos, size = line.strip(b"\r\n").split(b"\t")
                self.starts.append(numbers(y))
                self.spans.append((int(pos), int(size)))
        if (
            not self.starts
            or self.starts[0]
            or sum(self.spans[-1]) != self.path.stat().st_size
        ):
            raise ValueError("分块索引与词表不符")
        self.cached = lru_cache(maxsize=12)(self.block)

    def block(self, j):
        pos, size = self.spans[j]
        with self.path.open("rb") as f:
            f.seek(pos)
            text = lzma.decompress(f.read(size))
        return dict(line.split(b"\t", 1) for line in text.splitlines())

    def __getitem__(self, y):
        j = bisect_right(self.starts, y) - 1
        key = b",".join(str(i).encode() for i in y)
        return self.cached(j)[key].decode()

    def predict(self, y):
        y = tuple(y)
        if len(y) > 4:
            raise ValueError("这份独立表只处理四位以内的标准词")
        return edges.lookup(self, rec.encode(y), y)[0]

    def invert(self, b):
        """反读严格有序的像。无原像时不输出某个相邻值。"""
        if not b:
            return ()
        if b <= ((),):
            if b != ((),):
                raise ValueError("BT 表不合格")
            return (1,)
        # 表中 (1,d+3) 的终价为 (d,单裸)。取比最大实级还高的 d 即可作右界。
        top = max(gp.b_levels(b)) + 4
        if self.predict((1, top)) <= b:
            raise ValueError("超过本表的范围")
        y = (1,)
        while len(y) < 4:
            lo = 0
            hi = top if len(y) == 1 else edges.ceiling(y) + 1
            while hi - lo > 1:
                m = (hi + lo) // 2
                z = y + (m,)
                c = self.predict(z)
                if c == b:
                    return z
                if c < b:
                    lo = m
                else:
                    hi = m
            if not lo:
                break
            y += (lo,)
        raise ValueError("此表不在四位以内对照表的像中")


def run(mode, s):
    t = Table()
    if mode == "y":
        y = parse_y(s)
        b = t.predict(y)
    elif mode == "bt":
        b = gp.parse_bt(s)
        y = t.invert(b)
    else:
        raise ValueError("选择 y 或 bt")
    if t.predict(y) != b or t.invert(b) != y:
        raise ArithmeticError("对照表往返失败")
    return show_y(y) + "  ↔  " + gp.format_bt(b)


if __name__ == "__main__":
    import sys

    op, *args = sys.argv[1:]
    if op == "index":
        print(index(*args))
    else:
        print(run(op, *args))
