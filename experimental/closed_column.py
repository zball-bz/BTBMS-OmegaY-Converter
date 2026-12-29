"""恰有一个非空外列，附高在每个次数以后均为独立普通森林。

见 closed_column.md。费用的第二分量取该侧普通森林或普通词。所有位置从零起。
"""

from __future__ import annotations

from itertools import accumulate
from typing import NamedTuple

from full import graft_y as thin
from full import ordinal_y as oy
from full import template_y_weak_epsilon as ep
from full import weak_y as wy
from full.chain_mass import direct
from full.embedding import bt_standard
from low.native_bt import _copy


class Fee(NamedTuple):
    degree: int
    value: tuple


def _fees(rows):
    a = tuple(Fee(d, tuple(v)) for d, v in rows)
    if not a or any(type(d) is not int or d < 0 for d, v in a):
        raise ValueError("需要非空的非负次数列")
    if any(x < y for x, y in zip(a, a[1:])):
        raise ValueError("同一父的费用必须非增")
    return a


def _columns(d, value):
    unit = ((1, ()),)
    double = unit * 2
    return (double,) * d + tuple(
        unit if not c else _copy((c,), 0, d + 2)[0] for c in value
    )


def build_bt(rows, *, check=True):
    a = _fees(rows)
    v = ((), tuple((0, _columns(d, t)) for d, t in a))
    if check and (
        any(x >= v or not bt_standard(x) for d, x in a) or not bt_standard(v)
    ):
        raise ValueError("闭件或它的外表未通过原生标准性与严格支撑")
    return v


def read_bt(t, *, check=True):
    t = tuple(t)
    if len(t) != 2 or t[0] or not t[1] or any(p != 0 for p, h in t[1]):
        raise ValueError("要求空根后只有一列，且所有父为 0")
    if check and not bt_standard(t):
        raise ValueError("需要标准 BT 表")
    a = []
    for _, h in t[1]:
        d = 0
        while d < len(h) and h[d] == ((1, ()), (1, ())):
            d += 1
        u = tuple(() if c == ((1, ()),) else _copy((c,), 0, -d - 2)[0] for c in h[d:])
        if u and (u[0] or u >= t or not bt_standard(u)):
            raise ValueError("这一笔在双宿主以后不是可独立抽出的普通森林")
        a.append(Fee(d, u))
    if build_bt(a, check=False) != t:
        raise ValueError("闭件重写没有得到原表")
    return tuple(a)


def _private(v):
    """读出 1+Σω^u 中的薄幂。"""
    t = v[1:] if all(x == 1 for x in v) else v
    k = ep.cnf(t, "y")
    exps = (k,) if isinstance(k, ep.Atom) else k
    return tuple(d for e in exps for d in thin.thin_power(ep.restore_cnf(e, "y")))


def _recover(t):
    exps = []
    i = 0
    while i < len(t):
        if t[i] != 1:
            raise ValueError("私段缺少开头的单位")
        j = i + 1
        while j < len(t) and t[j] > 1:
            j += 1
        w = t[i:j]
        if not thin.thin_standard(w):
            raise ValueError("副列不能反读为普通幂")
        e = oy.log_omega(w)
        if exps and e > exps[-1]:
            raise ValueError("相邻副列的普通幂增大")
        exps.append(e)
        i = j
    # 有无限项时开头的 1 被吸收，有限项则补回它。
    if not exps or not exps[0]:
        return (1,) * (1 + len(exps))
    return tuple(x for e in exps for x in oy.exp_omega(e))


def build_y(rows, *, check=True):
    a = _fees(rows)
    ds = tuple(0 if v else r for r, v in a)
    q = direct(ds)
    base = 2
    s = [1, 2]
    crown = None
    for i, (r, v) in enumerate(a):
        t = q[i + 1] - ds[i]
        e = r + bool(v)
        f = base + t + e
        s.append(f)
        base = f
        if v:
            if check and not wy.standard(v):
                raise ValueError("要求普通价为标准 Y 词")
            low = f + t
            part = _private(v)
            if crown is None and (part or i + 1 < len(a)):
                p = direct(ds[:i] + (e,))
                crown = p + (p[-1] + 1,)
            s.extend(low + x for x in part)
            if i + 1 < len(a):
                s.append(low)
                base = low
        elif i + 1 == len(a) and r:
            p = direct(ds, extra=1)
            if crown is None:
                crown = p + (p[-1] + 1,)
            w = p[-1]
            v1 = f + w
            v2 = v1 + w - 2 * (r - 1)
            s.extend((v1, v2, v2 + t + r + 1))
    if crown is None:
        y = direct(ds[:-1] + (a[-1].degree + bool(a[-1].value),))
    else:
        y = crown + tuple(s[1:])
    if check and (any(v >= y for _, v in a) or not wy.standard(y)):
        raise ValueError("整词未通过原生标准性与严格支撑")
    return y


def read_y(y, *, check=True):
    y = tuple(y)
    if len(y) < 2 or y[0] != 1 or any(type(n) is not int or n <= 1 for n in y[1:]):
        raise ValueError("要求非平凡的单根普通 Y 词")
    if check and not wy.standard(y):
        raise ValueError("需要标准 Y 词")
    if y[1] == 2:
        if any(x != 1 << i for i, x in enumerate(y)):
            raise ValueError("本族以 1,2 起首时只允许整列为裸")
        return (Fee(0, ()),) * (len(y) - 1)
    s = y[y.index(2) + 1 :] if 2 in y else tuple(accumulate(y[1:], initial=2))[1:]
    i, base, ds, fees = 0, 2, (), []
    while i < len(s):
        t = direct(ds + (0,))[-1]
        f = s[i]
        e = f - base - t
        if e < 0:
            raise ValueError("下一笔在本名开价以前退出")
        i += 1
        base = f
        if not e:
            fees.append(Fee(0, ()))
            ds += (0,)
        elif i == len(s):
            fees.append(Fee(e - 1, (1,)))
        elif s[i] in (f + t, f + t + 1):
            k = i
            low = f + t
            while i < len(s) and s[i] > low:
                i += 1
            v = _recover(tuple(x - low for x in s[k:i]))
            fees.append(Fee(e - 1, v))
            ds += (0,)
            if i < len(s):
                if s[i] != low or i + 1 == len(s):
                    raise ValueError("低接没有给出下一笔")
                base = low
                i += 1
        else:
            ds += (e,)
            fees.append(Fee(e, ()))
            w = direct(ds, extra=1)[-1]
            if s[i] == f + w:
                if len(s) != i + 3:
                    raise ValueError("末纯价需要恰好三枚补位")
                break
            if s[i] < f + w:
                raise ValueError("旧次尚未完成")
    a = _fees(fees)
    if build_y(a, check=False) != y or any(v >= y or not wy.standard(v) for r, v in a):
        raise ValueError("整词不在这一列的公式内")
    return a


def transfer(rows, bt=False, convert=None):
    """只在非有限普通森林上调用给定的配对。纯价、普通有限价无需回调。"""
    unit = () if bt else 1
    other = 1 if bt else ()

    def move(v):
        if all(x == unit for x in v):
            return (other,) * len(v)
        if convert is not None:
            return convert(v)
        from .graded_letters import invert, predict

        return invert(v) if bt else predict(v)

    return tuple(Fee(r, move(v)) for r, v in rows)


def translate(t, bt=False, *, check=True, convert=None):
    read = read_bt if bt else read_y
    write = build_y if bt else build_bt
    a = read(t, check=check)
    target = transfer(a, bt, convert)
    out = write(target, check=check)
    if check and (read_y if bt else read_bt)(out, check=False) != target:
        raise ArithmeticError("输出不能按闭附高反读")
    return out


def _smaller(v, rows):
    """v 是已展开的标准表。只生成足以比较 v 的首列的双宿主数。"""
    if len(v) <= 1:
        return True
    c = v[1]
    for (p, h), (d, value) in zip(c, rows):
        if p != 0:
            return False
        candidate = (
            _columns(d, value) if d <= len(h) else (((1, ()), (1, ())),) * (len(h) + 1)
        )
        if h != candidate:
            return h < candidate
    return len(c) < len(rows)


def symbolic(rows):
    from low.native_bt import show_bt
    from low.plain_y import _show_integer

    a = _fees(rows)
    if any(not bt_standard(v) or not _smaller(v, a) for d, v in a):
        raise ValueError("独立森林必须真标准并严格小于整项")
    return (
        "C["
        + "/".join(_show_integer(d) + ("@" + show_bt(v) if v else "") for d, v in a)
        + "]"
    )


def parse_symbolic(text):
    from low.native_bt import parse_bt
    from low.plain_y import _integer

    s = text.strip()
    if not s.startswith("C[") or not s.endswith("]"):
        raise ValueError("闭附高参数式形如 C[1/0@(0)/0]")
    out = []
    for slot in s[2:-1].split("/"):
        d, at, w = slot.partition("@")
        d = d.strip()
        if not d.isascii() or not d.isdecimal() or (at and not w.strip()):
            raise ValueError("每笔输入次数或 次数@独立BT森林")
        out.append(Fee(_integer(d), parse_bt(w) if at else ()))
    a = _fees(out)
    symbolic(a)
    return a


def report(op, text, compact=False):
    from low.native_bt import parse_bt, show_bt
    from low.plain_y import parse_y, show_y

    coded = op == "column-bt" and text.strip().startswith("C[")
    short = compact or coded
    if op == "column-bt":
        a = parse_symbolic(text) if coded else read_bt(parse_bt(text))
        c = transfer(a, True)
        y = build_y(c, check=not short)
    elif op == "column-y":
        y = parse_y(text)
        c = read_y(y, check=not short)
        a = transfer(c)
    else:
        raise ValueError("需要 column-y 或 column-bt")
    label = symbolic(a)
    if parse_symbolic(label) != a or read_y(y, check=False) != c:
        raise ArithmeticError("参数表读写不一致")
    if not short:
        b = build_bt(a)
        if read_bt(b) != a:
            raise ArithmeticError("BT 反读失败")
    left = show_y(y)
    right = label if short else show_bt(b)
    result = dict(
        mode=op,
        exact=False,
        proof="experimental/closed_column.md",
        proof_status="draft",
        status="闭附高单列公式，等秩证明稿待复核",
        descriptor=label,
        roundtrip=True,
        y=left,
        bt=right,
        bt_form="公式" if short else "实表",
        result=f"{left}  ↔  {right}",
    )
    if short:
        result["notation"] = (
            "C[ ] 中每笔写次数或 次数@独立BT森林。核对参数与整词往返，未显式展开整张 BT 表。"
        )
    return result
