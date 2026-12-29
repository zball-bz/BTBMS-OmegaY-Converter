"""用两侧的有序记录而非全部祖先格作双向间隔二压缩。参见 grade_pair.md。"""

from __future__ import annotations

from full import grade_order_y as rec
from full import grades as gr
from low.plain_y import show_y

from . import grade_gap as gp
from . import graded_letters as g


def levels(r):
    return set(rec.slots(r)) | {0, 1}


def fill(r, check=True):
    y = rec.restore(r, check=check)
    if check and rec.encode(y) != r:
        raise ArithmeticError("从严格记录还原祖先表后记录不符")
    return y


def shorten_y(y):
    r = rec.encode(tuple(y))
    ds = levels(r)
    label, cuts = gp.pack(ds, lambda _: 2)
    return rec.move(r, label), tuple((a.first, a.size) for a in cuts)


def shorten_b(code):
    label, cuts = gp.pack(gp.b_levels(code), lambda _: 2)
    return gp.move_bt(code, label.__getitem__), tuple((a.after, a.size) for a in cuts)


def _predict(y, info=None):
    r, gaps = shorten_y(y)
    u = fill(r) if gaps else y
    b = gr.encode(g.predict(u), check=False)
    if info is not None:
        info.update(
            representative_y=show_y(u),
            representative_bt=gp.format_bt(b),
            gaps=gaps,
            spacing=2,
        )
    return gp.move_bt(b, gp.expand(gaps)) if gaps else b


def _invert(code, info=None):
    b, gaps = shorten_b(code)
    u = g.invert(gr.decode(b, check=True))
    if info is not None:
        info.update(
            representative_y=show_y(u),
            representative_bt=gp.format_bt(b),
            gaps=gaps,
            spacing=2,
        )
    return fill(rec.move(rec.encode(u), gp.expand(gaps))) if gaps else u


def predict(y, *, check=True, info=None):
    """返回 BT 次数表。保持每对实际记录级的邻接性即可。"""
    y = tuple(y)
    out = _predict(y, info)
    if check and _invert(out) != y:
        raise ArithmeticError("BT 压缩读取未能回到原 Y 词")
    return out


def invert(code, *, check=True, info=None):
    """给 BT 次数表，返回 Y 原词。重标记录后必须补全所有被遮蔽格。"""
    y = _invert(code, info)
    if check and _predict(y) != code:
        raise ArithmeticError("Y 记录压缩没有回到原 BT 次数表")
    return y


def report(code, bt=False):
    info = {}
    if bt:
        y = invert(code, info=info)
        b = code
    else:
        y = tuple(code)
        b = predict(y, info=info)
    return y, b, info


def convert(mode, text):
    from low.plain_y import parse_y

    if mode == "pair-y":
        y, b, info = report(parse_y(text))
    elif mode == "pair-bt":
        y, b, info = report(gp.parse_bt(text), True)
    else:
        raise ValueError("选择 pair-y 或 pair-bt")
    yy, bb = show_y(y), gp.format_bt(b)
    return dict(
        y=yy,
        bt=bb,
        mode=mode,
        exact=False,
        proof="experimental/grade_pair.md",
        proof_status="draft",
        roundtrip=True,
        compression=info,
        status="按记录和实费级的相邻关系换算，已复核两端，证明稿待复核",
        notation="(z,z){d} 是在同一高度开头连续出现的 d 枚双宿主，实号包含这些位置。",
        result=yy + "  ↔  " + bb,
    )
