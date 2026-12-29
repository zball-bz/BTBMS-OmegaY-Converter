"""任意行数的无高标尾块，两端只需交换较小的前缀、弱尾参数。见 ordinary_tail.md。"""

from __future__ import annotations

from typing import NamedTuple

from full import ordinal_y as oy
from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from full.veblen_decode import _strong
from low import static_norm as st
from low.native_bt import _copy, _key

from . import fan_epsilon as ep
from .fan_veblen import _tail
from .graded_trees import Outside, _need


class Entry(NamedTuple):
    parents: tuple[int, ...]
    weak: tuple = ()


def _masses(c, reg):
    a = [1]
    for j in reversed(range(len(c))):
        p = c[j]
        _need(p in reg and j < len(reg[p]), "所需行不在父的现有行及首个自由行内")
        a.append(a[-1] + reg[p][j])
    return tuple(reversed(a))


def _shape(t):
    _need(t and t[0].parents == (0, 0), "首个标记应为两裸")
    stack = {0}
    reg = {0: (2, 1)}
    for i, (c, v) in enumerate(t, 1):
        _need(len(c) > 1 and all(p in stack for p in c), "标记不在活动路径")
        _need(i == 1 or c[0] > 0, "同一段多于一个根标记")
        _need(not any(p == 0 for p in c[2:]), "第三行起只允许实际的标记父")
        reg[i] = _masses(c, reg)
        stack = {j for j in stack if j <= c[0]}
        stack.add(i)
    return reg


def read_bt(b, *, check=True):
    """把真实弱森林留作较小的 BT 参数，标记按离开弱区后的顺序编号。"""
    b = tuple(b)
    _need(ep.is_epsilon(b) and (not check or bt_standard(b)), "只处理原生标准强项")
    p = max(i for i in range(1, len(b)) if b[i][0][0] == 0)
    if b[p] != ep.STRONG[0]:
        _need(b[p] == ((0, ()),) * len(b[p]), "最末根列不是裸串")
        p = 1
    terms = []
    pos = {0: 0}
    i = p
    while i < len(b):
        c = b[i]
        _need(c and c[0][0] in pos and all(not h for _, h in c), "标记本身不能有附高")
        if p>1:
            _need(all(q for q,h in c[2:]),"外部基点在第三行以上仍收到付款")
        if len(c) == 1:
            q = c[0][0]
            tail = _tail(b, i, q)
            _need(tail and q and tail[0], "无可用的弱森林")
            v, i = tail
            _need(v < b and bt_standard(v), "弱森林未能独立重基或严格下降")
            j = pos[q] - 1
            _need(not terms[j].weak, "弱尾不能重新打开")
            terms[j] = Entry(terms[j].parents, v)
        else:
            _need(all(q in pos for q, _ in c), "标记付款经过弱区或前缀")
            terms.append(Entry(tuple(pos[q] for q, _ in c)))
            pos[i] = len(terms)
            i += 1
    tree = tuple(terms)
    return b[:p], smooth(tree)


def read_y(y, *, check=True):
    """取最后一个 4 的实付款图。每个弱尾取一个 ω 对数，而非删去几位。"""
    y = tuple(y)
    _need(
        y and 1 not in y[1:] and (not check or wy.standard(y)) and ep.log_y(y) == y,
        "只处理原生 ε 数",
    )
    u = _strong(oy.thin(y))
    _need(4 in u, "没有 4")
    p = len(u) - 1 - u[::-1].index(4)
    a = normalize(u[:p])
    _need(a < y, "基点未下降")
    rows = wy.rows(u, check=False)
    terms = []
    pos = {1: 0}
    i = p
    while i < len(u):
        r = rows[i]
        _need(r and r[0][1] in pos, "标记首父无法确定")
        if len(r) == 1:
            q = r[0][1]
            _need(q >= p and u[i] == u[q] + 1, "弱列不是同父最低行")
            j = i + 1
            while j < len(u) and u[j] > u[q]:
                j += 1
            v = oy.log_omega((1,) + tuple(d + 1 - u[q] for d in u[i:j]))
            _need(v < y, "弱尾吸收了整词")
            k = pos[q] - 1
            _need(not terms[k].weak, "弱尾重新打开")
            terms[k] = Entry(terms[k].parents, v)
            i = j
        else:
            _need(
                all(len(h) == 2 and not wy.degree(h) and q in pos for h, q in r),
                "有高标或越过了早处切口",
            )
            pos[i] = len(terms) + 1
            terms.append(Entry(tuple(pos[q] for h, q in r)))
            i += 1
    tree = tuple(terms)
    _shape(tree)
    return a, tree


def _walk(t):
    kids = [[] for _ in range(len(t) + 1)]
    for i, (c, v) in enumerate(t, 1):
        kids[c[0]].append(i)

    def visit(i):
        yield i, False
        for k in kids[i]:
            yield from visit(k)
        if t[i - 1].weak:
            yield i, True

    for root in kids[0]:
        yield from visit(root)


def write_y(base, t):
    _need(base == (1, 2) or ep.log_y(base) == base, "前缀没有强词代表")
    raw = list(_strong(oy.thin(base)) if base != (1, 2) else base)
    reg = _shape(t)
    pos = {0: 1}
    checks = {}
    for i, tail in _walk(t):
        c, v = t[i - 1]
        if not tail:
            pos[i] = len(raw)
            checks[pos[i]] = tuple(pos[q] for q in c)
            raw.append(reg[i][0])
        else:
            raw.extend(n + reg[i][0] for n in oy.thin(v))
    u = tuple(raw)
    r = wy.rows(u, check=False)
    for x, want in checks.items():
        _need(
            tuple(q for h, q in r[x]) == want
            and all(len(h) == 2 and not wy.degree(h) for h, q in r[x]),
            "生成的标记父号不符",
        )
    return u


def smooth(t):
    """仅在标记图上插列。一个弱森林暂用一列占据，最后整体装回。"""
    pos = {0: 0}
    out = [()]
    decoration = [()]
    for i, w in _walk(t):
        c, v = t[i - 1]
        if w:
            out.append(((pos[i], ()),))
            decoration.append(v)
        else:
            pos[i] = len(out)
            out.append(tuple((pos[x], ()) for x in c))
            decoration.append(())
    T = st.rows(tuple(out))
    _need(st.check(T) and st.parents(T) == tuple(out), "静态父序失败")
    a = 0
    while a < len(T):
        if not decoration[a]:
            h = st.top(T[a]) + st.ONE if a else st.ONE * 2
            end = st.end(T, a, h)
            if end > a:
                T = st.split(T, a, h, end)
                decoration.insert(a + 1, ())
        a += 1
    reg = {0: 0}
    ans = []
    for j, row in enumerate(st.parents(T)[1:], 1):
        c = tuple(reg[p] for p, f in row)
        if decoration[j]:
            _need(len(c) == 1 and c[0] != 0, "旧弱尾已移动")
            old = ans[c[0] - 1]
            _need(not old.weak, "合并了弱尾")
            ans[c[0] - 1] = Entry(old.parents, decoration[j])
        else:
            reg[j] = len(ans) + 1
            ans.append(Entry(c))
    ans = tuple(ans)
    _shape(ans)
    return ans


def unkey(h, x):
    return tuple(tuple((p + x if t else p, unkey(a, x)) for (t, p), a in c) for c in h)


def repair(b):
    g = tuple(tuple((p, _key(h, x)) for p, h in c) for x, c in enumerate(b))
    _need(st.ordered(g), "候选的水平表不是有序表")
    return tuple(
        tuple((p, unkey(h, x)) for p, h in c) for x, c in enumerate(st.normalize(g))
    )


def unsplit(a, t):
    b = write_bt_relaxed(a, t)
    if bt_standard(b):
        return b
    c = repair(b)
    if not bt_standard(c) or not c[: len(a)] == a:
        raise Outside("取消分列后没有可用的真实标准表")
    return c


def write_bt_relaxed(base, t):
    b = list(base)
    pos = {0: 0}

    for i, tail in _walk(t):
        c, v = t[i - 1]
        if not tail:
            pos[i] = len(b)
            b.append(tuple((pos[k], ()) for k in c))
        else:
            b.extend(s or ((pos[i], ()),) for s in _copy(v, 0, len(b)))
    b = tuple(b)

    return b


def translate(bt, term, resolve, *, check=True):
    """求另一边候选、使用的早参数和原始 Y。若需双向核对，用 pair。"""
    term = tuple(term)
    a, t = (read_bt if bt else read_y)(term, check=check)
    basis = {}
    if bt and a == ep.ROOT:
        other = (1, 2)
    elif not bt and a == (1, 2):
        other = ep.ROOT
    else:
        other = resolve(a)
        basis[a] = other
    for c, v in t:
        if v and v not in basis:
            basis[v] = resolve(v)
    renamed = tuple(Entry(c, basis[v] if v else ()) for c, v in t)
    if bt:
        raw = write_y(other, renamed)
        answer = normalize(raw)
    else:
        answer = unsplit(other, renamed)
        # 静态投影仅提供一个猜测。只对实际归约后所得的标准表应用正向公式。
        anchor,real=read_bt(answer,check=False)
        _need(anchor==other,"新读法改变了基点")
        back={v:k for k,v in basis.items()}
        _need(all(not v or v in back for c,v in real),"归约后出现新的弱参数")
        shaped=tuple(Entry(c,back[v] if v else ())for c,v in real)
        raw=write_y(a,shaped)
        _need(normalize(raw)==term,"弱参数复原后没有重建原词")
    return answer, basis, raw


def pair(bt, term, forward, backward):
    """分别给出较小项的两向互译，独立重写并验证标准性。"""
    term = tuple(term)
    answer, pairs, raw = translate(bt, term, forward)
    restored, back, _ = translate(not bt, answer, backward)
    _need(restored == term, "标记尾块反向核验失败")
    y, b = (answer, term) if bt else (term, answer)
    return y, b, raw
