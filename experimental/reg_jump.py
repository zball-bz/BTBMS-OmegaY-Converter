"""一处高父链很长的反查回归。"""

from full import weak_y
from low.native_bt import bt_step, parse_bt

from .single_jump import invert, invert_digits, predict

PREFIX = (
    1,
    3,
    8,
    20,
    21,
    2,
    5,
    13,
    33,
    53,
    57,
    4,
    9,
    22,
    55,
    88,
    96,
    112,
    128,
    137,
    87,
    162,
    237,
    245,
    261,
    277,
    286,
    236,
    400,
    564,
    572,
    588,
    604,
    613,
    562,
    902,
    1242,
)
TARGET = parse_bt(
    "(0)(1^(2,2))(2^(3,2,1^(4,4)),2^(3,2,1^(4,4)),2^(3,2,1^(4,4)),1^(3,3))"
)


def run():
    assert invert_digits(TARGET) == invert(TARGET) == PREFIX + (1256,)
    prev = ()
    for k in range(1235, 1441):
        y = PREFIX + (k,)
        t = predict(y)
        assert prev < t and invert(t) == y
        prev = t
    for k in (1255, 1256, 1257, 1265, 1275, 1280, 1310, 1399, 1405, 1406):
        y = PREFIX + (k,)
        t = predict(y)
        for n in (1, 2, 3):
            u = predict(weak_y.step(y, n))
            assert bt_step(t, n - 1) < u <= bt_step(t, n + 1)
    return 206


if __name__ == "__main__":
    print("已核对末位数", run())
