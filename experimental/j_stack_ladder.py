"""在递归付款的末层检验单根价的任意多份。见 j_ladders.md。"""

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize

from . import j_branching_names as branch
from . import j_following_names as follow
from . import j_many_ladder as ladder
from . import j_nested_names as nested
from . import j_open_lists as lists
from . import j_open_trees as trees
from .chain_probe import _direct
from .j_exterior import _path
from .j_named_child import _role
from .j_prices import _decode
from .reverse_open import _need


class _Tail(Exception):
    pass


class _Trace(branch._Stack):
    def _take(self, i, prior, final):
        self.previous = prior
        return super()._take(i, prior, final)

    def _end(self, i, s, first):
        _need(s == -1, "末价必须是单根")
        self.actor = i
        if first:
            self.previous = (0, -1)
        raise _Tail()


def _entry(t):
    x = len(t) - 1
    p, h = t[-1][0]
    ids = _path(t)
    fields = branch._parse(x, h, ids)
    _need(
        isinstance(fields, tuple) and (len(fields) > 1 or fields[0][1] != -1),
        "单独根价请用单名稿",
    )
    head = t[:-1] + (((p, trees.height(x, 1, fields[0][0])),),)
    bare = fields[0][1] is None
    if bare:
        top = max(trees.key(i, c[0][1])[2] for i, c in enumerate(head[1:], 1)) + ((),)
        state = _Trace(trees._build(lists._term(head, (top,)), lists._Capture))
    else:
        state = _Trace(nested._start(head))
    state.ids = ids
    try:
        state.sequence(fields, first_bare=bare)
    except _Tail:
        return state
    raise ValueError("缺少单根终结价")


class Entry(ladder.Entry):
    def compare(self, n):
        return self._compare(n, branch.invert)


def certify(t):
    _need(
        len(t) >= 2 and all(len(c) == 1 for c in t[1:]) and bt_standard(t),
        "要求标准单根单槽树",
    )
    state = _entry(t)
    i = state.actor
    prior = state.previous
    for c in range(1, len(state.W) + 2):
        a, g = follow._payment(state)
        W = state.W
        p = _decode(W)
        h, j = W[-1][-1]
        _need(j == state.live[i] and 0 < j < len(W) - 1, "实父与活动位置不一致")
        try:
            V = W.copy()
            _direct(V, a, g)
            raw = _decode(V)
        except (ValueError, IndexError):
            state._take(i, prior, False)
            continue
        if wy.degree(h):
            _need(
                a == len(W) - 1
                and h == g
                and len(h) == 2
                and wy.degree(h) == 1
                and _role(W, a, wy.root(h)) <= 1,
                "高标未完全转入当前层",
            )
            low = max(state.bases[i], wy.root(h))
            if prior[0] == 0:
                v = j
            else:
                v = next(
                    (
                        u
                        for u in state.history[i]
                        if low <= u <= j and state.masks[i].get(u, (-1, -1)) > prior
                    ),
                    j,
                )
        else:
            _need(
                a == wy.root(h) and len(h) in (2, 3) and g == wy.extend((), h[0][1], 1),
                "低标没有所需的一次后继",
            )
            if prior[0] == 0 or (len(h) == 2 and prior[1] == float("inf")):
                v = next((u for u in state.history[i] if a <= u <= j), j)
                if prior[0] and wy.encode(p, check=False)[-1][v] != h:
                    v = next(
                        (
                            u
                            for u in state.history[i]
                            if a <= u <= j and state.masks[i].get(u, (-1, -1)) > prior
                        ),
                        j,
                    )
            else:
                if len(h) == 3:
                    limit = max(state.bases[i], h[0][1])
                    _need(
                        not any(
                            limit <= u < a and state.masks[i].get(u, (-1, -1)) > prior
                            for u in state.history[i]
                        ),
                        "复合标以前还有更早的许可位置",
                    )
                v = next(
                    (
                        u
                        for u in state.history[i]
                        if a <= u <= j and state.masks[i].get(u, (-1, -1)) > prior
                    ),
                    j,
                )
        _need(wy.encode(p, check=False)[-1][v] == h, "收尾位置未收到同样的标")
        _need(normalize(raw) == branch.invert(t), "没有恢复原来上端")
        return Entry(t, raw, h, a, j, v, c)
    raise ValueError("无可用入口")
