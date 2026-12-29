"""同一 X 后的一列任意有限宽度，以及全族的极限。见 fan_height.md。"""

from full import common as cm
from full import normal_y as ny
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step, show_bt

from . import fan_repeat as f


def cap(b, k=None):
    return f.cap(b, f.Width(k))


def fixed_cap(b, k=None):
    return f.fixed_cap(b, f.Width(k))


def index_bt(b, k=None):
    return f.index_bt(b, f.Width(k))


def index_y(y, k=None):
    i = f.floor_index_y(y, f.Width(k))
    if f.value_y(i, f.Width(k)) != y:
        raise ValueError("不是该类标记点")
    return i


def convert(b, resolve=None, k=None):
    return f.convert(b, resolve, count=f.Width(k))


def reverse(y, resolve=None, k=None):
    return f.reverse(y, resolve, count=f.Width(k))


def test():
    for k in (3, 4, 5, 6, 8, None):
        a = cm.U
        y = cm.Y_U
        for j in range(3):
            b = cap(a, k)
            w = f.next_raw(y, f.Width(k))
            z = ny.normalize(w)
            assert bt_standard(b) and wy.standard(z)
            assert f.is_edge(b, f.Width(k)) and f.floor_bt(b, f.Width(k)) == b
            assert convert(b, k=k) == z and reverse(z, k=k) == b
            if j == 0:
                print(k, show_bt(b), z)
                for n in range(1, 4):
                    t = bt_step(b, n)
                    yy = convert(t, k=k)
                    if k is not None:
                        h = n - int(k > 3)
                        assert yy == ny.normalize(wy.step(w, h, check=False))
                    else:
                        v = ny.normalize(wy.step(w, n, check=False))
                        t0, t1 = cap(a, n + 2), cap(a, n + 3)
                        assert convert(t0, k=k) < v < convert(t1, k=k)
                        assert v == convert(bt_step(t1, 1), k=k)
                    assert reverse(yy, k=k) == t
                if k is not None:
                    assert b == bt_step(cap(a, None), k - 1)
            a, y = b, z
        c = fixed_cap(cm.U, k)
        assert bt_standard(c) and index_bt(c, k) == c
        for n in range(3):
            t = bt_step(c, n)
            v = ny.normalize(
                wy.step(f.next_raw(cm.Y_U, f.Width(k)) + (6,), n, check=False)
            )
            assert convert(t, k=k) == v and reverse(v, k=k) == t


if __name__ == "__main__":
    test()
