"""把一层内部工作表放在固定外部前缀下。见 nested.md 与 transport.md。"""

from full import embedding as emb

from . import deep_alias as deep
from . import dynamic_norm as dy
from . import open_price as op
from . import query_price as qp
from .alias_check import ensure, outer_map


def scene(cls, y, chain=()):
    P = cls(y)
    P.protected = tuple(chain)
    P.complete = P.raw()
    P.base = 0
    P.before = P.complete
    P.layers = ()
    if not chain:
        P.vis = outer_map(P)
        return P
    _, layers = deep.peel(y, len(chain))
    ensure(tuple(frame.owner for frame in layers[1:]) == tuple(chain), "祖先主列改变")
    active = layers[-1]
    P.layers = layers
    P.base = active.start
    P.before = ((),) * P.base + active.pre
    P.vis = active.mp | {i: P.base + j for j, i in enumerate(active.positions)}
    ensure(tuple(P.vis.values()) == tuple(range(len(P.before))), "内部位置不连续")
    P.dependencies = {(i, j) for i, j in P.dependencies if i not in chain}
    ensure(not any(j in chain for i, j in P.dependencies), "调用未结清的外价")
    return P


def records(P):
    return {i: b for i, b in P.rates.items() if i not in P.protected}


def rows(T, s=0):
    if s:
        return deep.synthetic(T[s:], s)
    return dy.rows(op.encode(T))


def valid(P):
    A = rows(P.before, P.base)
    return bool(P.base) or qp.eligible(A)


def normal(P, check):
    if not P.base:
        S = qp.normalize(P.before, True)
    else:
        A = rows(P.before, P.base)
        B = dy.normalize_table(A, verify=True, allow_gap=qp.allow_gap)
        S = ((),) * P.base + deep.native(B, P.base)
        ensure(S[P.base :] == P.layers[-1].norm, "辅助前缀改变内部标准表")
        ensure(S[-1] and S[-1][-1][0] >= P.base, "内部付款的根越过工作层")
    if check:
        actual = S if not P.base else qp.normalize(P.complete, True)
        ensure(emb.bt_standard(actual), "上端未通过真实 BT 可达性")
    return S


def location(P, root):
    ensure(root in P.vis and P.vis[root] >= P.base, "付款根不在本层")
