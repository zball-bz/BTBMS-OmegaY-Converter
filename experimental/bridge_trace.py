"""按主程序的实际调用给出冠、首头、祖先格和三次物理变换。"""

from __future__ import annotations

from full import double_code as dc
from full import template_self as ts
from full import weak_y as w
from low.native_bt import parse_bt, show_bt
from low.plain_y import _show_integer, parse_y, show_y

from . import graded_letters as g
from . import graded_static as ph


def _locations(h):
    seq = (1, 2) + h
    raw = w.encode(seq, check=False)
    return [
        {
            "i": i,
            "value": _show_integer(seq[i]),
            "paid": [(q, w.pairs(a)) for q, a in enumerate(c) if a],
        }
        for i, c in enumerate(raw)
    ]


def _stages(head):
    r = g._decode(head)
    first = ph.wave(r, None, False)
    u = ph.post(first)
    t = ((),) + ph.low(u[1:])
    if (
        ((),) + ph.low(t[1:], True) != u
        or ph.post(u, True) != first
        or ph.wave(first, None, True) != r
    ):
        raise ArithmeticError("某个物理阶段没有字面还原")
    return {
        name: show_bt(v) for name, v in zip(("B0", "B1", "U", "T"), (r, first, u, t))
    }


class Recorder(g.Front):
    def __init__(self, bt):
        super().__init__(bt, check=True)
        self.pieces = []
        self.calls = []
        self.seen_eps = set()
        self.nesting = 0

    def resolve(self, bt, h):
        self.nesting += 1
        try:
            out = super().resolve(bt, h)
        finally:
            self.nesting -= 1
        y, b = (out, h) if bt else (h, out)
        a = tuple(ts.index(False, x) for x in ts.leaves(False, y))
        self.calls.append(
            dict(
                depth=self.nesting,
                y_head=show_y(y),
                epsilon_names=a,
                addresses=_locations(y),
                stages=_stages(b),
            )
        )
        return out

    def value(self, t):
        out = super().value(t)
        if (
            t
            and t not in self.seen_eps
            and isinstance(ts.ep.cnf(t, ts.side(self.bt)), ts.ep.Atom)
        ):
            self.seen_eps.add(t)
            y, b = (out, t) if self.bt else (t, out)
            strong = ts.open_crown(y)
            self.pieces.append(
                dict(
                    y=show_y(y),
                    bt=show_bt(b),
                    strong=show_y(strong),
                    y_letters=[show_y(u) for u in dc.encode(False, strong)],
                    bt_letters=[show_bt(((),) + u) for u in dc.encode(True, b)],
                )
            )
        return out


def inspect(t, bt=False):
    t = tuple(t)
    answer = g.invert(t) if bt else g.predict(t)
    q = Recorder(bt)
    if q.value(t) != answer:
        raise ArithmeticError("重放的实际结果与换算器不同")
    y, b = (answer, t) if bt else (t, answer)
    return dict(
        mode="trace-bt" if bt else "trace-y",
        exact=False,
        proof="PROOF.md",
        proof_status="draft",
        y=show_y(y),
        bt=show_bt(b),
        roundtrip=True,
        epsilon_terms=q.pieces,
        self_returns=q.calls,
    )


def report(op, text):
    bt = op == "trace-bt"
    q = inspect(parse_bt(text) if bt else parse_y(text), bt)
    lines = [f"{q['y']}  ↔  {q['bt']}"]
    for i, x in enumerate(q["epsilon_terms"], 1):
        lines.append(f"ε 项 {i}    {x['y']}  ↔  {x['bt']}")
        lines.append("  相对强词  " + x["strong"])
        if x["y_letters"]:
            lines.append("  Y 字母    " + "  /  ".join(x["y_letters"]))
            lines.append("  BT 字母   " + "  /  ".join(x["bt_letters"]))
    for i, x in enumerate(q["self_returns"], 1):
        names = ",".join(map(str, x["epsilon_names"])) or "∅"
        lines.append(f"自返调用 {i}   内嵌层数 {x['depth']}   叶下标 {names}")
        lines.append("  相对 Y    " + x["y_head"])
        for entry in x["addresses"][3:]:
            body = "  ".join(
                str(u) + "→" + "".join(f"({p},{d})" for p, d in a)
                for u, a in entry["paid"]
                if u >= 2
            )
            lines.append(f"  位 {entry['i']}    {entry['value']}    {body}")
        for key in ("B0", "B1", "U", "T") if bt else ("T", "U", "B1", "B0"):
            lines.append(f"  {key:2s}   " + x["stages"][key])
    if not q["self_returns"]:
        lines.append("本项在外层分解中已换完，无自返调用。")
    q.update(
        status="实际调用记录，等秩证明稿待复核",
        notation="BT 括号用一基，字母补空根显示。Y 每个头先补 1,2，从 0 编号。下面省略第 0、1 格，列出非空格及其地址。内头先列。",
        result="\n".join(lines),
    )
    return q
