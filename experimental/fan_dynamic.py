"""在双裸块上移动真实旧名，在饱和点处理额外裸笔。见 fan_dynamic.md。"""

from __future__ import annotations

from bisect import bisect_left
from functools import lru_cache

from full import common as cm
from full import normal_y as ny
from full import ordinal_y as oy
from full import static_y as sy
from full import template_rebase as tr
from full import weak_y as wy
from full.embedding import bt_standard
from low import static_norm as st
from low.bridge import _locate
from low.native_bt import bt_step, parse_bt, show_bt

from . import fan_coeff as fc
from .chain_open import PLAIN
from .fan_early import rename

B_END = parse_bt("(0)(1^(2,1),1^(2))")
Y_END = (1, 3, 8)


class Unknown(ValueError):
    pass


class Need(Exception):
    def __init__(self, v, level):
        self.v = v
        self.level = level


def price(h, i):
    if not h:
        return ()
    if h[0] == ((i, ()),):
        v = fc.cc.unhost(h, i)
        if not bt_standard(v) or fc.base._plant(i, i + 1, v) != h:
            raise Unknown(("非闭一裸首高", i, h))
        return (0, v)
    return (1, rename(h, lambda q: (1, q - i) if q >= i else (0, q)))


def attached(t, j, offset, father):
    k = j
    while k < len(t) and t[k] and t[k][0][0] >= father:
        k += 1
    w = tuple(
        () if a == ((father, ()),) else fc.cc.move((a,), -j - offset)[0] for a in t[j:k]
    )
    if not bt_standard(w) or fc.base._plant(father, j + offset, w) != t[j:k]:
        raise Unknown(("非闭弱尾", father, t[j:k], w))
    return w, k


def surface(body, start, q, inner):
    pos = {q: 0}
    cols = [()]
    roles = [fc.cc.ROOT]
    i = 0
    while i < len(body):
        col = body[i]
        z = i + start
        if i == 0 and inner:
            col = col[1:] if col[1][1] else ((q, ()),) + col[1:]
        if not col:
            raise Unknown("附块空列")
        top = col[0][0]
        if top not in pos:
            raise Unknown(("非局部首父", z, top, tuple(pos)))
        pos = {x: j for x, j in pos.items() if x <= top}
        if len(col) == 1 and not col[0][1]:
            weak, end = attached(body, i, start, top)
            cols.append(((pos[top], ()),))
            roles.append(weak)
            del pos[top]
            i = end
            continue
        if any(j not in pos for j, h in col):
            raise Unknown(("非局部高父", z, col, tuple(pos)))
        pos[z] = len(cols)

        def absolute(k, start=start, pos=pos):
            if k < start:
                return k
            if k not in pos:
                raise Unknown(("内价的外名已封闭", k))
            return start + pos[k] - 1

        def rekey(h, z=z, fn=absolute):
            return move_price(price(h, z), fn)

        cols.append(tuple((pos[j], rekey(h)) for j, h in col))
        roles.append(PLAIN)
        i += 1
    return tuple(cols), tuple(roles), [q] + list(range(start, start + len(cols) - 1))


def move_price(e, fn):
    """只移动外名，宿主以后的相对号保持原值。"""
    if not e or not e[0]:
        return e
    sub = rename(e[1], lambda pair: (0, fn(pair[1])) if pair[0] == 0 else pair)
    return (1, sub)


def move_grade(w, a, delta):
    return tuple(move_price(e, lambda z: z + delta if z >= a else z) for e in w)


def terminal_external(e):
    """取最后一个原子；内部号不参与外名钉住。"""
    if not e or not e[0]:
        return None
    t = e[1]
    while True:
        p, h = t[-1][-1]
        if not h:
            return None if p[0] else p[1]
        t = h


def change_tip(e, z):
    def walk(t):
        p, h = t[-1][-1]
        last = (p, walk(h)) if h else ((0, z), ())
        return t[:-1] + (t[-1][:-1] + (last,),)

    return (1, walk(e[1]))


def fee(e):
    """在末原子之前，按搬动后的槽逐笔收取查询。"""
    h = e[1]
    loc = 2 + max((p[1] for c0 in h for p, _ in c0 if p[0] == 0), default=0)
    h = rename(h, lambda p: loc + p[1] if p[0] else p[1])
    while h[-1][-1][1]:
        loc += len(h)
        h = h[-1][-1][1]
    loc += len(h)
    w = ()
    for p, t in h[-1][:-1]:
        w = st.rise(w, price(t, loc))
    return w


def split(a, i, s, end, org):
    """按查询门槛移挂整棵公共底树，并校正终端的旧外号。"""
    label = org[i]
    v = i + 1
    prefix = list(a[:v])
    prefix.append(a[i] + (s,))
    for j in range(v, end + 1):
        c = a[j]
        moved = tuple(move_grade(f, label, 1) for f in c[i:])
        room = st.clip(prefix[v][i:], moved[0])
        t = c[:i] + room + moved
        if j == end:
            r, k = st.winner(c)
            m = move_grade(k, label, 1)
            if terminal_external(k[-1]) == label and s > st.ONE and s > fee(m[-1]):
                z = m[:-1] + (change_tip(m[-1], label),)
                t = st.clip(prefix[r + 1], z) + (z,) + moved[r - i + 1 :]
            elif r == i and m == k and k <= s and st.is_successor(k):
                t = st.clip(a[i], k) + (k, k[:-1]) + moved[1:]
        prefix.append(t)
    for c0 in a[end + 1 :]:
        prefix.append(
            c0[: end + 1]
            + ((),)
            + tuple(move_grade(v, label + end + 1 - i, 1) for v in c0[end + 1 :])
        )
    return tuple(prefix)


def as_key(p):
    return (1, ((((1, 0), ()), ((0, p), ())),))


def full(c, org):
    """若收取自名后又留裸笔，返回所属点和实际裸笔数量。"""
    if not c:
        return None
    p, d = st.winner(c)
    if len(d) < 2 or any(d[1:]) or d[0] != as_key(org[p]):
        return None
    return p, len(d) - 1


def threshold(a, tags, i, org, direct, F):
    """普通旁列只收一行，饱和点允许收到它的实际累计高度。"""
    if F or direct:
        s = st.ONE if not F else st.top(a[i])
        end = st.end(a, i, s)
        if end > i:
            tags.insert(i + 1, PLAIN)
            a = split(a, i, s, end, org)
        return a
    d = st.top(a[i])
    key = (as_key(org[i]),)
    while True:
        j = i + 1
        again = False
        while j < len(a) and a[j][i] > d:
            b = j
            e = a[b][i]
            high = e[:1] == key and len(e) > 1 and not any(e[1:])
            cuts = set() if high else {e}
            while j < len(a) and (j == b or a[j][b]):
                w = a[j][i]
                if w > d:
                    if (not high or w < key) and not (
                        high and j + 1 == len(a) and st.rise(d, w[-1]) == w
                    ):
                        cuts.add(w)
                    cuts.update(
                        v for v in a[j][i + 1 :] if d < v < w and (not high or v < key)
                    )
                j += 1
            if not cuts:
                continue
            s = min(v[:k] for v in cuts for k in range(1, len(v) + 1) if v[:k] > d)
            if s < e:
                end = st.end(a, i, s)
                if end <= i:
                    raise ArithmeticError("无高孩子")
                tags.insert(i + 1, PLAIN)
                a = split(a, i, s, end, org)
                again = True
                break
        if not again:
            return a


def public(
    g, roles, org, *, inner=False, port=(st.ONE, st.ONE * 2), extra=(), last=True
):
    if not st.ordered(g):
        raise ValueError("无序表")
    a = st.rows(g)
    for i, c in enumerate(a[1:], 1):
        if not inner and c[0] != st.ONE * (2 if roles[i] is PLAIN else 1):
            raise ArithmeticError("公共根强度错误")
    graph = []
    tags = list(roles)
    i = 0
    while i < len(a):
        c = a[i]
        pulse = full(c, org)
        ps = []
        profile = []
        for j in reversed(range(i)):
            v = c[j]
            if pulse:
                v = min(v, st.top(c)[:1])
            if v <= (profile[-1] if profile else ()):
                continue
            path = graph[j][2] if j else port
            f0 = full(a[j], org) if j else None
            if f0 and f0[1] > 1 and v > path[-1]:
                base = path[-1]
                path += tuple(base + st.ONE * k for k in range(1, f0[1]))
            d = path[-1] if path else ()
            if v > d:
                if st.rise(d, v[-1]) != v:
                    raise ArithmeticError(("非主扩行", i, j, v, d))
                use = path + (v,)
            elif v in path:
                use = path[: path.index(v) + 1]
            elif (
                inner
                and len(port) >= 3
                and path[: len(port)] == port
                and port[-2] < v < port[-1]
                and st.rise(port[-2], v[-1]) == v
                and (not v[-1] or i == len(a) - 1 and st.top(c) == v)
            ):
                use = port[:-1] + (v,)
            elif (
                path
                and len(path) > 1
                and path[-2] < v < path[-1]
                and st.rise(path[-2], v[-1]) == v
                and i == len(a) - 1
            ):
                use = path[:-1] + (v,)
            else:
                raise ArithmeticError(("缺口", i, j, v, path, g))
            if tuple(profile) != use[: len(profile)]:
                raise ArithmeticError(("前缀错位", i, j, tuple(profile), use, g))
            ps.extend([j] * (len(use) - len(profile)))
            profile = list(use)
        side = bool(
            ps
            and profile[-1][-1]
            and ps[0] == ps[-1]
            and len(graph[ps[0]][0]) == len(ps) - 1
        )
        graph.append((tuple(ps), side, tuple(profile)))
        if tags[i] is PLAIN:
            a = threshold(
                a,
                tags,
                i,
                org,
                side or (inner and i == 1),
                pulse if not (inner and i == 1) else None,
            )
            if extra and not side and not (inner and i == 1):
                for s in sorted(extra):
                    if s > st.top(c):
                        end = st.end(a, i, s)
                        if end > i:
                            a = split(a, i, s, end, org)
                            tags.insert(i + 1, PLAIN)
                            a = threshold(a, tags, i, org, False, pulse)
                        break
            org = org[: i + 1] + list(range(org[i] + 1, org[i] + len(a) - i))
        i += 1
    if not st.check(a):
        raise ArithmeticError("分列结果无序")
    return a, tuple(graph), tuple(tags), tuple(org)


def render(
    body,
    start,
    q,
    scope,
    read,
    header=None,
    frames=None,
    port=(st.ONE, st.ONE * 2),
    extra=None,
    depth=0,
    charged=None,
    last=True,
    carrier=None,
    ports=None,
):
    if frames is None:
        frames = {q: port}
    if ports is None:
        ports = {q: (scope[q],) * len(port)}
    if charged is None:
        charged = {}
    if depth > 100:
        raise Unknown("嵌套层数异常")

    g, roles, org = surface(body, start, q, header is not None)
    try:
        a, graph, tags, org = public(
            g,
            roles,
            org,
            inner=header is not None,
            port=port,
            extra=tuple(k for k, s in extra.items() if s >= depth),
            last=last,
        )
    except ArithmeticError as e:
        if (
            not e.args
            or not isinstance(e.args[0], tuple)
            or e.args[0][0] not in ("缺口", "非主扩行")
        ):
            raise
        raise Need(e.args[0][3], max(0, depth - 1)) from e
    roots = [(0,) * len(port)]
    for ps, _, _ in graph[1:]:
        roots.append(
            tuple(p if len(roots[p]) <= r else roots[p][r] for r, p in enumerate(ps))
        )
    vals = {0: carrier or scope[q]}
    stack = {}
    raw = []

    def attach(p, v, h, index, external=None):
        w = 2 * v - (vals[p] if external is None else external)[0]
        if not h[0]:
            raw.extend(w - 1 + x for x in sy.payload(read(h[1])))
            return
        env = dict(scope)
        layers = dict(frames)
        context = dict(ports)
        paid = dict(charged)
        for j in range(1, index):
            if a[index][j]:
                env[org[j]] = vals[j]
                layers[org[j]] = graph[j][2]
                context[org[j]] = tuple(
                    vals[owner] if owner else ports[q][rank]
                    for rank, owner in enumerate(roots[j])
                )
                at = len(graph[j][2])
                if a[index][j] > graph[j][2][-1] and len(graph[index][2]) > at:
                    paid[org[j]] = graph[index][2][at]

        host = max(env) + 1
        t = rename(h[1], lambda pair: host + pair[1] if pair[0] else pair[1])
        j = 0
        while j < len(t) and t[j] and t[j][0] == (host, ()) and len(t[j]) >= 2:
            first = host + 1 + j
            k = j + 1
            while k < len(t) and t[k] and t[k][0][0] >= first:
                k += 1
            r = t[j][-1][0]
            if r not in env or len(env[r]) < 2:
                raise Unknown(("未知附高根", r, env, t[j]))
            need = st.ONE
            debt = []
            for z, h0 in t[j][1:]:
                need = st.rise(need, price(h0, first))
                debt.append((z, need))
            inner_mark = len(need) >= 2 and not any(need[1:]) and need[0] == as_key(r)
            if inner_mark:
                need = need[:1]
            view = layers[r]
            hidden = dict(context)
            terminal = last and index + 1 == len(graph) and j + 1 == len(t)
            close = terminal and bool(need[-1]) and not inner_mark
            if need > view[-1]:
                if st.rise(view[-1], need[-1]) != need:
                    s = next(
                        v for m in range(1, len(need) + 1) if (v := need[:m]) > view[-1]
                    )
                    raise Need(s, depth)
                if k > j + 1 and paid.get(r) is not None and need < paid[r]:
                    raise Need(need, depth)
                view = view + (need,)
                hidden[r] = context[r] + (env[r],)
            piece = t[j:k]
            carrier = None
            if any(z != r for z, e in debt):
                values = list(env[r])
                cursor = 1
                for z, e in debt:
                    if z not in env:
                        raise Unknown(("未对齐的早名", z, e, view))
                    if e not in view and e != need:
                        raise Need(e, depth)
                    while cursor <= bisect_left(view, e):
                        if cursor >= len(env[z]) or cursor >= len(values):
                            raise Unknown(("早父行数不足", z, cursor))
                        values[cursor] = env[z][cursor]
                        cursor += 1
                carrier = tuple(values)
                costs = {price(hh, first): hh for rr, hh in t[j]}
                logical = tuple((r, costs[e]) for e in need)
                piece = (
                    (
                        ((host, ()),) + logical[1:]
                        if not need[0]
                        else ((host, ()),) + logical
                    ),
                ) + piece[1:]
            raw.extend(
                render(
                    piece,
                    first,
                    r,
                    env,
                    read,
                    header=w,
                    carrier=carrier,
                    frames=layers,
                    ports=hidden,
                    port=view,
                    extra=extra,
                    depth=depth + 1,
                    charged=paid,
                    last=last and index + 1 == len(graph) and k == len(t),
                )
            )
            if close:
                owner = hidden[r][bisect_left(view, need)]
                x = 2 + sum(owner)
                raw.append(x)
                attach(None, x, need[-1], index, external=owner)
            j = k
        if j < len(t):
            u, k = attached(t, j, host + 1, host)
            if k != len(t):
                raise Unknown("附高尾未耗尽")
            raw.extend(w - 1 + x for x in oy.thin(read(u)))

    for i in range(1, len(graph)):
        ps, side, profile = graph[i]
        if i == 1 and header is not None:
            vals[i] = (header,)
            raw.append(header)
            if len(a) > 3 and a[2] == a[1] + (st.ONE,) and a[3][2]:
                continue
            pulse = full(a[i], org)
            vec = [1 + int(bool(pulse))]
            for value in reversed(vals[0][1 : len(ps)]):
                vec.append(vec[-1] + value)
            vec.append(vec[-1] + header)
            raw.append(vec[-1])
            if pulse:
                for _ in range(pulse[1] - 1):
                    temp = [2]
                    for value in vec:
                        temp.append(temp[-1] + value)
                    vec = temp
                    raw.append(vec[-1])
            continue
        if tags[i] is PLAIN:
            pulse = full(a[i], org)
            r = [1 + int(side or pulse is not None)]
            for j in reversed(range(len(ps))):
                anchor = ps[j]
                vec = vals[anchor]
                if anchor in stack:
                    count = len(ps) - ps[::-1].index(anchor)
                    vec = stack[anchor][max(0, count - len(vec))]
                r.append(r[-1] + vec[j])
            vals[i] = tuple(reversed(r))
            v = r[-1]
            raw.append(v)
            h = profile[-1][-1]
            if pulse:
                p, times = pulse
                if times > 1:
                    vec = vals[i]
                    stack[i] = [vec]
                    for _ in range(times - 1):
                        values = [2]
                        for x in reversed(vec):
                            values.append(values[-1] + x)
                        vec = tuple(reversed(values))
                        raw.append(vec[0])
                        stack[i].append(vec)
                elif side:
                    active = (
                        i + 1 < len(graph)
                        and len(graph[i + 1][0]) >= 2
                        and graph[i + 1][0][1] == i
                    )
                    if not active:
                        w = 2 * v - vals[p][0]
                        raw.extend((w, w + 1 + vals[p][1], w))
            elif side:
                attach(ps[0], v, h, i)
            elif h:
                p = roots[i][-1]
                s = st.child(a, i, p)
                done = i + 1 == len(graph)
                if p and (done or not a[i + 1][s]):
                    v = 2 + sum(vals[p])
                    raw.append(v)
                    attach(p, v, h, i)
                elif not p and done and last:
                    owner = ports[q][len(profile) - 1]
                    v = 2 + sum(owner)
                    raw.append(v)
                    attach(None, v, h, i, external=owner)
        else:
            raw.extend(vals[ps[0]][0] + x for x in oy.thin(read(tags[i])))
            vals[i] = ()
    return tuple(raw)


def block(d, read):
    """尝试反编译一枚双裸字母；缺少的行分点传回早一层。"""
    extra = {}
    while True:
        try:
            return render(d, 1, 0, {0: (2, 1)}, read, extra=extra)
        except Need as e:
            if extra.get(e.v, -1) >= e.level:
                raise Unknown(("无法补齐档位", e.v, e.level))
            for j in range(1, len(e.v) + 1):
                v = e.v[:j]
                extra[v] = max(extra.get(v, -1), e.level)


def raw(t, read):
    if t == B_END:
        return (1, 2, 4, 9, 22)
    return (1, 2) + tuple(x for d in tr.encode(t) for x in block(d, read))


@lru_cache(maxsize=8192)
def convert(t):
    if t > B_END:
        raise Unknown("超出当前标定首段")
    if t == B_END:
        return ny.normalize((1, 2, 4, 9, 22))
    if not bt_standard(t):
        raise ValueError("非标准输入")
    if not cm.is_fixed_bt(t):
        return sy.materialize(cm.map_table(cm.table_bt(t), convert), check=False)

    def read(b):
        if b >= t:
            raise Unknown("未能验证严格较小的实参")
        return convert(b)

    return ny.normalize(raw(t, read))


def checked(t):
    """两套独立候选的交叉检查，不把吻合视为等秩证明。"""
    from .ladder import predict

    y = convert(t)
    if predict(y) != t:
        raise Unknown("两套候选在该项不一致")
    return y


def reverse(y):
    """由另一候选读 Y 后，再用本稿的直接算法还原校验。"""
    from .ladder import predict

    if tuple(y) > Y_END:
        raise Unknown("超出交叉校验区间")
    t = predict(tuple(y))
    if convert(t) != tuple(y):
        raise Unknown("两套候选在该项不一致")
    return t


def probe(y, *, budget=768):
    """独立反查，使用真正的 BT 支。"""
    y = tuple(y)
    if y > Y_END or not wy.standard(y):
        raise Unknown("首段以外或非标准项")
    if y == Y_END:
        return B_END
    used = 0

    def read(t):
        nonlocal used
        used += 1
        if budget is not None and used > budget:
            raise Unknown("超过反查次数")
        return convert(t)

    return _locate(B_END, y, bt_step, read)


def children(t, offset=0):
    """在现有紧凑词的最右路径逐层补一枚原子，按词序产生。"""
    j = offset + len(t)
    if not offset:
        yield t + ((),)
    for p in range(max(0, offset - 1), j):
        yield t + (((p, ()),),)
    if t and t[-1]:
        c = t[-1]
        p, h = c[-1]
        for r in range(p + 1):
            yield t[:-1] + (c + ((r, ()),),)
        for v in children(h, j):
            yield t[:-1] + (c[:-1] + ((p, v),),)


def probe_digits(y, *, budget=2048):
    """独立的逐原子反查。只做 BT 标准性检查和正向读表。"""
    y = tuple(y)
    if y > Y_END or not wy.standard(y):
        raise Unknown("超过首段或不标准")
    if not y:
        return ()
    if y == Y_END:
        return B_END
    t = ()
    used = 0
    while True:
        found = None
        for v in children(t):
            if v > B_END:
                break
            if not bt_standard(v):
                continue
            used += 1
            if budget is not None and used > budget:
                raise Unknown("用尽原子比较次数")
            z = convert(v)
            if z == y:
                return v
            if z > y:
                break
            found = v
        if found is None:
            raise Unknown("未找到下一枚可用原子")
        t = found


def replay(b):
    """对直接写出的原始强词另外做投影核验。"""
    from .ladder import predict

    if not cm.is_fixed_bt(b) or b >= B_END:
        raise Unknown("须为上端以前的共同不动点")
    w = raw(b, convert)
    if predict(w, check=False) != b:
        raise Unknown("原始词的水平回读与输入不同")
    return w


def test():
    from .fan_names import B_END as first

    top = parse_bt("(0)(1^(2,1),1,1)")
    for n in range(1, 8):
        t = bt_step(B_END, n + 1)
        assert convert(t) == wy.step(Y_END, n)
        replay(t)
        t = bt_step(top, n)
        assert checked(t) == ny.normalize(replay(t))
    for s in (
        "(2)",
        "(2,2)",
        "(2,2,1)",
        "(2,2,2)",
        "(2^(3,1))",
        "(2^(3,2))",
        "(2^(3,1),1)",
        "(2^(3,1),2)",
    ):
        t = first + parse_bt(s)
        print(show_bt(t), replay(t))
        assert checked(t) == ny.normalize(replay(t))
    assert convert(B_END) == Y_END
    for n in (39, 43, 44, 45, 46):
        y = (1, 3, 4, 2, 5, 8, 10, 4, 9, 14, 17, 13, 22, 31, 36, 30, n)
        t = probe(y)
        assert probe_digits(y) == t
        assert checked(t) == y and ny.normalize(replay(t)) == y


if __name__ == "__main__":
    test()
