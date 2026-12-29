"""保留已经完成的外名段，用同一局部序比较更多后继段。见 fixed_prefix.md。"""
from __future__ import annotations

from functools import lru_cache

from low import bridge as old
from low.native_bt import bt_step, parse_bt, reachable

from . import weak_y as wy

B0, Y0 = old.BT_MAX, old.Y_MAX
TAIL = (4, 9, 14, 17, 7)
Y_TOP = Y0 + (5,)
BT_TOP = B0 + parse_bt("(3)")


def _source(j):
    return old.Y_OMEGA + TAIL * j


def _family(j):
    result = old.BT_OMEGA
    for _ in range(j):
        p = len(result)
        result += (
            ((0, ()), (0, ())),
            ((p, (((p + 1, ()), (p, ())),)),),
            ((p, ()), (p, ())),
        )
    return result


@lru_cache(maxsize=4096)
def y_key(y):
    return old._y_key(old.plain_y.encode(y))


def to_BT(y, *, check=True, fast=True):
    y = tuple(y)
    if y <= Y0:
        return old.to_BT(y, check=check)
    if y > Y_TOP or check and not wy.standard(y):
        raise ValueError("需要扩展闭段内的标准 Y 词")
    if y == Y_TOP:
        return BT_TOP
    k = y_key(y)
    if fast:
        from experimental.ladder import predict
        try:
            v = predict(y, check=True)
            if B0 < v < BT_TOP and old._bt_key(v) == k:
                return v
        except (ArithmeticError, ValueError, IndexError, AssertionError, KeyError, RecursionError):
            pass
    return old._locate(BT_TOP, k, bt_step, old._bt_key)


def from_BT(t, *, check=True):
    if t <= B0:
        return old.from_BT(t, check=check)
    if t > BT_TOP or check and not reachable(BT_TOP, t):
        raise ValueError("需要扩展闭段内的标准 BT 项")
    if t == BT_TOP:
        return Y_TOP
    return old._locate(Y_TOP, old._bt_key(t), lambda y, n: wy.step(y, n, check=False), y_key)


def replay(end=8):
    for j in range(1, end + 1):
        b = _family(j)
        v = _source(j)
        if (
            bt_step(BT_TOP, j - 1) != b
            or wy.step(Y_TOP, j - 1) != v
            or old._bt_key(b) != y_key(v)
            or from_BT(b) != v
            or to_BT(v, fast=False) != b
        ):
            raise AssertionError(j)
    print(f"共同上端的前 {end} 个支号及两向定位均通过")


if __name__ == "__main__":
    replay()
