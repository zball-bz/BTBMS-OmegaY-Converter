"""到 (1,3,10) 的试验性互译。只允许一枚高标，但可有任意多后行。"""

from full import embedding as emb
from full import weak_y as wy
from full.fan import Inconsistent
from full.normal_y import normalize as standard
from low.native_bt import bt_step

from .reverse_open import POST_BOUND, compile_bt
from .self_rows import normalize
from .single_jump import Uniform, _digits, _need

Y_TOP = (1, 3, 10)
B_TOP = POST_BOUND


def predict(y, *, check=True):
    y = tuple(y)
    if y > Y_TOP:
        raise ValueError("超出单高标候选范围")
    if y == Y_TOP:
        return B_TOP
    t = normalize(Uniform(y, check=check).raw())
    if check and not emb.bt_standard(t):
        raise Inconsistent("候选像不是原生标准式")
    return t


def invert(b, *, check=True):
    """先直接编译，再独立作 ω-Y 标准化。"""
    y = standard(compile_bt(b, check=check))
    if check and predict(y) != b:
        raise Inconsistent("标准化以后未能回读输入父表")
    return y


def invert_digits(b, *, budget=None):
    """用正向算法逐位试探。"""
    return _digits(b, predict, Y_TOP, B_TOP, budget)


def verify_branch(n):
    _need(type(n) is int and n >= 1, "需取正整数份")
    u = wy.step(Y_TOP, n)
    t = bt_step(B_TOP, n)
    _need(predict(u) == t, "端点正向支没有对齐")
    _need(invert(t) == u, "端点反向支没有对齐")
    return u, t
