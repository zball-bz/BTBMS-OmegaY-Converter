"""对角点以后的两槽父树。见 chain_tree.md。"""

from __future__ import annotations

from functools import lru_cache

from full import normal_y as ny
from full import ordinal_y as oy
from full import weak_y as wy
from full.embedding import bt_standard
from low import bridge, plain_y
from low.native_bt import bt_step, show_bt

from . import cnf_upper as cnf
from .chain_lift import (
    Converter,
    Outside,
    Point,
    _first_block,
    _seed,
    _unplant,
    gamma_b,
    gamma_y,
    move,
    sum_b,
)


def tree_top_b(a):
    z = len(a)
    return a + (((0, ()), (0, ())), ((z, ()), (z, ())))


def tree_top_y(s):
    return ny.normalize(_seed(s) + (4, 7))


def _read(b, p, read):
    """首分量的语法读取，各标记的深度由活动栈给出。"""
    a = len(p.b)
    raw = _seed(p.y)
    if b[:a] != p.b:
        raise Outside("未找到初始对角列")
    digits = {0: 2}
    while a < len(b):
        c = b[a]
        if not c or c[0][1] or c[0][0] not in digits:
            raise Outside(("不是已挂起的裸父", a))
        parent = c[0][0]
        digits = {j: h for j, h in digits.items() if j <= parent}
        if len(c) == 2 and c[1] == (0, ()):
            digits[a] = digits[parent] + 2
            raw += (digits[a],)
            a += 1
            continue
        if len(c) != 1:
            raise Outside(("列的第二个父越过当前端点", a))
        v, end = _unplant(b, parent, a)
        if not v:
            raise Outside("空的分支实参")
        q = read(v)
        if not parent:
            if end != len(b):
                raise Outside("普通幂的主体已经结束")
            return oy.exp_omega(ny.normalize(raw + q))
        raw += tuple(x + digits[parent] for x in oy.thin(q))
        del digits[parent]
        a = end
    return ny.normalize(raw)


class TreeConverter:
    def __init__(self, lower_y=None, lower_b=None, *, arithmetic=True):
        self.lower_y = lower_y
        self.lower_b = lower_b
        self._to = lru_cache(maxsize=8192)(self._to)
        self._from = lru_cache(maxsize=8192)(self._from)
        self.fast = Converter(lower_y, lower_b) if arithmetic else None

    def from_BT(self, b, *, check=True):
        if check and not bt_standard(b):
            raise ValueError("需要标准 BT")
        result = self._from(b)
        if check and not wy.standard(result):
            raise ArithmeticError("结果没有正确标准化")
        return result

    def _from(self, b):
        if b < cnf.left((1,)):
            return bridge.from_BT(b, check=False)
        n = _first_block(b)
        if n < len(b):
            return self._from(b[:n]) + self._from(move(b[n:], -n))
        p = Point.at(cnf.bt_height(b, check=False))
        if b == p.b:
            return p.y
        top = tree_top_b(p.b)
        if b >= top:
            if b == top:
                return tree_top_y(p.y)
            if self.lower_b:
                return self.lower_b(b)
            raise Outside("当前算法还不覆盖 BT 参数 " + show_bt(b))
        return _read(b, p, self._from)

    def to_BT(self, y, *, check=True):
        if check and not wy.standard(y):
            raise ValueError("需要标准 Y 词")
        result = self._to(tuple(y))
        if check and not bt_standard(result):
            raise ArithmeticError("结果未落到标准域")
        return result

    def _to(self, y):
        if y < (1, 3):
            return bridge.to_BT(y, check=False)
        if 1 in y[1:]:
            return sum_b(*(self._to(s) for s in oy.components(y)))
        p = Point.at(cnf.height(y))
        if y == p.y:
            return p.b
        end = tree_top_y(p.y)
        if y > end:
            if self.lower_y:
                return self.lower_y(y)
            raise Outside("当前算法还不覆盖 Y 参数 " + plain_y.show_y(y))
        if y == end:
            return tree_top_b(p.b)
        if self.fast and y <= gamma_y(p.y):
            try:
                return self.fast.to_BT(y, check=False)
            except Outside:
                pass
        z = tree_top_b(p.b)
        while True:
            out = self._from(z)
            if out == y:
                return z
            if out < y:
                raise ArithmeticError("上界小于目标")
            l, r = -1, 0
            while self._from(bt_step(z, r)) < y:
                l, r = r, max(1, 2 * r)
            while l + 1 < r:
                k = (l + r) // 2
                if self._from(bt_step(z, k)) < y:
                    l = k
                else:
                    r = k
            z = bt_step(z, r)


def main():
    import argparse

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("y", "bt", "levels"))
    cli.add_argument("term", help="标准词，或用 levels 给出一列弱降的自然数")
    cli.add_argument(
        "--tree-only", action="store_true", help="反查时不使用 Veblen 快捷分解"
    )
    cli.add_argument("--roundtrip", action="store_true", help="回译并核对输入和输出")
    args = cli.parse_args()
    from low.native_bt import parse_bt

    c = TreeConverter(arithmetic=not args.tree_only)
    try:
        if args.mode == "levels":
            seq = tuple(map(int, args.term.replace("，", ",").split(",")))
            p = Point.at(seq)
            for tag, y, b in [
                ("对角", p.y, p.b),
                ("下一 Γ 点", gamma_y(p.y), gamma_b(p.b)),
                ("父树上界", tree_top_y(p.y), tree_top_b(p.b)),
            ]:
                if args.roundtrip:
                    assert c.to_BT(y) == b and c.from_BT(b) == y
                print(tag, plain_y.show_y(y), "↔", show_bt(b))
        else:
            if args.mode == "y":
                y = plain_y.parse_y(args.term)
                b = c.to_BT(y)
            else:
                b = parse_bt(args.term)
                y = c.from_BT(b)
            if args.roundtrip:
                assert c.to_BT(y) == b and c.from_BT(b) == y
            print(plain_y.show_y(y), "↔", show_bt(b))
    except Outside as exc:
        cli.exit(2, str(exc) + "\n")
    except ValueError as exc:
        cli.exit(2, str(exc) + "\n")
    print("采用所访问的对角点等秩假设。参见 chain_polynomial.md。")


if __name__ == "__main__":
    main()
