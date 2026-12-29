"""在外部局部表中允许标记宿主还有两行接触。证明见 two_contacts.md。"""
from __future__ import annotations

from functools import lru_cache

from low import bridge as old
from low.native_bt import bt_step, parse_bt, reachable

from . import weak_y as wy

Y_TOP = old.Y_MAX + (13, 19, 21)
BT_TOP = old.BT_MAX + parse_bt("(5^(6,1))")


@lru_cache(maxsize=4096)
def y_key(y):
    return old._y_key(old.plain_y.encode(y))


def to_BT(y, *, check=True, fast=True):
    y = tuple(y)
    if y <= old.Y_MAX:
        return old.to_BT(y, check=check)
    if y > Y_TOP or check and not wy.standard(y):
        raise ValueError("需要两行接触闭段内的标准 Y 词")
    if y == Y_TOP:
        return BT_TOP
    key = y_key(y)
    if fast:
        from experimental.ladder import predict
        try:
            b = predict(y, check=True)
            if old.BT_MAX < b < BT_TOP and old._bt_key(b) == key:
                return b
        except (ArithmeticError, ValueError, AssertionError, KeyError, IndexError, RecursionError):
            pass
    return old._locate(BT_TOP, key, bt_step, old._bt_key)


def from_BT(b, *, check=True):
    if b <= old.BT_MAX:
        return old.from_BT(b, check=check)
    if b > BT_TOP or check and not reachable(BT_TOP, b):
        raise ValueError("需要两行接触闭段内的标准 BT 项")
    if b == BT_TOP:
        return Y_TOP
    return old._locate(Y_TOP, old._bt_key(b), lambda w, n: wy.step(w, n, check=False), y_key)


def replay(count=120):
    """不调用候选。分别从两边的真实上端点展开，再作双向定位。"""
    from random import Random
    from full.embedding import bt_standard

    rng = Random(46207)
    if not wy.standard(Y_TOP) or not bt_standard(BT_TOP):
        raise AssertionError("端点不标准")
    if y_key(Y_TOP) != old._bt_key(BT_TOP):
        raise AssertionError("端点坐标不同")
    pairs = set()
    for j in range(count):
        if j % 2:
            y = Y_TOP
            for _ in range(rng.randrange(1, 8)):
                y = wy.step(y, rng.choice((0, 0, 1, 1, 2, 3)), check=False)
                if len(y) > 33:
                    y = y[: rng.randrange(13, 32)]
                if y <= old.Y_MAX:
                    break
            if y <= old.Y_MAX:
                continue
            b = to_BT(y, fast=False)
            if from_BT(b) != y:
                raise AssertionError(("Y", y, b))
        else:
            b = BT_TOP
            for _ in range(rng.randrange(1, 7)):
                b = bt_step(b, rng.choice((0, 0, 1, 1, 2)))
                if len(b) > 18:
                    b = b[:rng.randrange(6, 17)]
                if b <= old.BT_MAX:
                    break
            if b <= old.BT_MAX:
                continue
            y = from_BT(b)
            if to_BT(y, fast=False) != b:
                raise AssertionError(("BT", b, y))
        if old._bt_key(b) != y_key(y):
            raise AssertionError("往返候选的坐标不一致")
        pairs.add((b, y))

    ordered = sorted(pairs)
    if any(v[1] <= u[1] for u, v in zip(ordered, ordered[1:])):
        raise AssertionError("次序不一致")
    print(f"两侧原生下降，共核对 {len(pairs)} 个不同的点，两向定位及次序通过")


if __name__ == "__main__":
    replay()
