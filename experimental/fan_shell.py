"""真实 BT 的全双裸编码在带查询水平表中的一条回投路线。见 fan_shell.md。"""

from __future__ import annotations

from full import template_rebase as tr
from full.embedding import bt_standard
from low.native_bt import bt_step, parse_bt, show_bt

from . import dynamic_norm as d
from . import open_price as op
from . import query_price as qp
from .fan_early import rename
from .fan_epsilon import is_epsilon


def wrapper(letters):
    out = ((), ((0, ()),))
    for e in letters:
        shift = len(out) - 1
        out += rename(e, lambda p, shift=shift: 1 if not p else p + shift)
    return out


def horizontal(b, check=True):
    g = op.encode(b)
    a = d.rows(g)
    if d.parents(a) != g or check and not qp.eligible(a):
        raise ValueError("附高表不能在本稿的水平语言中读回")
    return a


def witness(b):
    if not bt_standard(b) or not is_epsilon(b):
        raise ValueError("要求真正标准的 ε 点")
    h, rest = tr.split(b)
    a = horizontal(b)
    q = d.split(a, 0, d.ONE, len(a) - 1, qp.allow_gap)
    if d.end(a, 0, d.ONE) != len(a) - 1 or not qp.eligible(q):
        raise ValueError("第一步不满足分列条件")
    proof = [("root", 0, 1)]
    plain = () if len(h) == 1 else (tr.hat(h),)
    if plain:
        end = len(h)
        if d.end(q, 1, d.ONE * 2) != end:
            raise ValueError("高块未在第二门槛整体结束")
        q = d.split(q, 1, d.ONE * 2, end, qp.allow_gap)
        proof.append(("high", 1, end))
    whole = plain + rest
    actual = op.native(d.parents(q))
    if wrapper(whole) != actual:
        raise ArithmeticError(
            ("移位差异", show_bt(b), show_bt(actual), show_bt(wrapper(whole)))
        )
    if not qp.eligible(q):
        raise ValueError("第二步后不可用于水平回读")
    if plain and rest and plain[0] < rest[0]:
        p = 2
        w = len(plain[0])
        u = p + w
        if d.gate(q, u) != (p, w, d.ONE):
            raise ArithmeticError("第一处重复的行根不符")
        for x in range(u + 1, len(q)):
            v = x - w
            t = d.copy(q, p, u, q[v])
            if t != q[x]:
                break
        else:
            raise ArithmeticError("没有严格首差")
        if not d.higher(q[x], t):
            raise ArithmeticError("下一块没有越界")
        if v not in (u - 1, u):
            raise ArithmeticError("首差发生过早")
        if v == u - 1 and d.gate(q, v)[0] < p:
            raise ArithmeticError("最后一列没有见到本组头")
        if not d.from_raised_prefix(q, v, u):
            raise ArithmeticError("局部升列不能达到末门槛")
        q = d.change(q, (p, w, d.ONE, x, u, v), allow_gap=qp.allow_gap)
        proof.append(("remove", u, x))
    target = wrapper(tr.encode(b))
    if op.native(d.parents(q)) != target:
        raise ArithmeticError("回投未得目标")
    if not qp.eligible(q):
        raise ArithmeticError("最终表的外名条件失效")
    return target, tuple(proof)


def test():
    from full.common import U

    for s in [
        "(0)(1^(2,1))",
        "(0)(1^(2,1))(1,1)(3^(4,3))",
        "(0)(1^(2,1))(2^(3,2))(3^(4,1),3)",
        "(0)(1^(2,1),1)",
        "(0)(1^(2,1),1^(2))",
    ]:
        b = parse_bt(s)
        w, t = witness(b)
        print(show_bt(b), show_bt(w), t)
        assert qp.normalize(w, verify=True) == b
    assert witness(U)[1][-1][0] == "high"
    from .fan_early import cap, fixed_cap

    for b in (cap(U), fixed_cap(U), cap(cap(U))):
        for n in range(5):
            t = bt_step(b, n)
            if is_epsilon(t):
                w, _ = witness(t)
                assert qp.normalize(w, verify=True) == t


if __name__ == "__main__":
    test()
