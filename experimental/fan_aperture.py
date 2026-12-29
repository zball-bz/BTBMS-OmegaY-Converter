"""核查二裸树中层支撑的有限个真上盖，第 0 层只检查原生覆盖。见 fan_aperture.md。"""

from __future__ import annotations

from dataclasses import dataclass

from full import embedding as emb
from full.fan import size
from low.native_bt import bt_step, parse_bt

from . import fan_binary as binary


@dataclass(frozen=True)
class Contact:
    owner: int
    point: int
    layer: int
    start: int
    syntax_step: int | None
    rank_step: int | None


def parse(b):
    if not binary.ep.is_epsilon(b):
        raise ValueError("需要强单根项")
    p = max(i for i in range(1, len(b)) if b[i][0][0] == 0)
    rec = {}
    if b[p] != binary.ep.STRONG[0] or binary._block(b, p, (0,), rec) is None:
        raise ValueError("末树不在二裸语法内")
    return rec


def guards(b, *, check=True):
    if check and not emb.bt_standard(b):
        raise ValueError("需要真正标准项")
    rec = parse(b)
    for c, (anc, node) in rec.items():
        for j, q in enumerate(anc):
            u = node.g[j]
            zero = binary.ZERO if j else ()
            if u == zero or b[c][0][0] == q:
                continue
            child = ((c, ()), (anc[j - 1], ())) if j else ((c, ()),)
            cut = b.index(child, c + 1, node.end)
            k = b[:cut] + (((c, ()), (q, ())),)
            syn = val = None
            for n in range(size(b) + 2):
                t = bt_step(k, n)
                if syn is None and b < t:
                    syn = n
                if j and val is None:
                    cap = parse(t)[q][1].g[j]
                    if binary.compare(j, u, cap) < 0:
                        val = n
                if syn is not None and (not j or val is not None):
                    break
            yield Contact(q, c, j, cut, syn, val)


def test():
    bad = parse_bt("(0)(1,1)(2,2)(3,2)(4,1)(5,5)(6,5)(7,5)")
    assert not emb.bt_standard(bad)
    trace = list(guards(bad, check=False))
    print("非标准等号", trace)
    assert any(x.layer and x.syntax_step is None and x.rank_step is None for x in trace)
    for j in range(4):
        c = bt_step(bad, j)
        assert emb.bt_standard(c)
        rows = list(guards(c))
        assert all(
            x.syntax_step is not None and (not x.layer or x.rank_step is not None)
            for x in rows
        )
        print("低支", j, rows)


if __name__ == "__main__":
    test()
