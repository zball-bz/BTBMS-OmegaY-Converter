"""两个固定分支不足以用最近公共祖先恢复原像。仅用随附标准初段程序。"""

import sys
from pathlib import Path

project = Path(__file__).resolve().parents[1]
if not (project / "full" / "weak_y.py").exists():
    project = Path(__file__).resolve().parents[3] / "output" / "BTBMS-omegaY"
sys.path.insert(0, str(project))

from full import weak_y
from low.bridge import Y_OMEGA, to_BT
from low.native_bt import bt_step, show_bt


def cols(*parents):
    return tuple(((p - 1, ()),) for p in parents)


def test(k):
    assert k >= 1
    base = Y_OMEGA
    for digit in "1012110100100001000010":
        base = weak_y.step(base, int(digit))
    w = (1, 3, 4, 2, 5, 8, 9, 10, 5)
    assert base == w + (8, 9)
    y = w + (8,) * k + (7, 12, 17, 18)
    branch = weak_y.step(base, k)
    assert branch == w + (8,) * (k + 1)
    assert weak_y.step(branch, 1)[: len(y)] == y
    assert weak_y.standard(y)
    prefix = ((), ((0, cols(2, 3, 4)),), ((0, cols(3) * (k + 1)),))
    b = prefix + (((2, cols(4, 5)),),)
    assert to_BT(y) == b
    indices = []
    for n in range(k + 4):
        child = weak_y.step(y, n)
        assert child == y[:-2] + (17,) * (n + 1)
        value = to_BT(child)
        prev = ((2, cols(4) * (k + 1)),) if n < k else ()
        assert value == prefix + (prev + ((2, cols(4) * (n + 2)),),)
        assert bt_step(b, n) == prefix + (((2, cols(4) * (n + 1)),),)
        j = max(k + 1, n + 1)
        assert bt_step(b, j - 1) < value <= bt_step(b, j)
        indices.append(j)
    return y, b, indices


if __name__ == "__main__":
    for k in (1, 2, 4, 6, 10, 16):
        word, term, idx = test(k)
        if k == 6:
            print(",".join(map(str, word)))
            print(show_bt(term))
            print("k(0), k(1), … =", idx)
