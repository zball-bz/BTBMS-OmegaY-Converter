"""两种标准域的独立分量。只按原系统分块、作序数和，不调用跨系统猜想。"""

from __future__ import annotations

from low.native_bt import _copy

from . import weak_y as wy
from .embedding import bt_standard


def _descending(chunks):
    if any(x < y for x, y in zip(chunks, chunks[1:])):
        raise ValueError("各根分量必须从左向右不增")
    return chunks


def split_y(y, *, check=True):
    """切出的每项仅有一个 1。"""
    y = tuple(y)
    if y and y[0] != 1 or check and not wy.standard(y):
        raise ValueError("需要标准的弱 ω-Y 词")
    cuts = [i for i, t in enumerate(y) if t == 1] + [len(y)]
    return _descending(tuple(y[a:b] for a, b in zip(cuts, cuts[1:])))


def split_bt(b, *, check=True):
    """每个分量都重新从 0 编号，包括附高内引用的外号。"""
    b = tuple(b)
    if b and b[0] or check and not bt_standard(b):
        raise ValueError("需要小于总上界的标准 BT 项")
    cuts = [i for i, c in enumerate(b) if not c] + [len(b)]
    return _descending(tuple(_copy(b[a:z], 0, -a) for a, z in zip(cuts, cuts[1:])))


def pack_y(chunks):
    """无检查地接合单根分量。分量的标准性和次序由调用者保证。"""
    return tuple(x for c in chunks for x in c)


def pack_bt(chunks):
    """无检查地接合单根分量，同时把其中所有父号向右平移。"""
    result = []
    for c in chunks:
        result.extend(_copy(c, 0, len(result)))
    return tuple(result)


def _sum(values, split, pack, check):
    stack = []
    for t in values:
        for c in split(t, check=check):
            while stack and stack[-1] < c:
                stack.pop()
            stack.append(c)
    return pack(stack)


def add_y(*values, check=True):
    return _sum(values, split_y, pack_y, check)


def add_bt(*values, check=True):
    return _sum(values, split_bt, pack_bt, check)
