"""BT 根块的最小支撑。主算法只作有限查询、截词和比较，不调用标准性搜索。"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from low.native_bt import _word, _prefix, _copy, _key, parse_bt, show_bt
from full.embedding import LIMIT

ROOT = ((),)


class InvalidBlock(ValueError):
    """这个根块不可能出现在界内的单根标准项中。"""


def move(f, r, s):
    """从 r 起的一切内部号平移到 s 起，根 0 不动。"""
    return _copy(f, r, s - r)


def place(a, d):
    """把从第 1 列起书写的根块 d 放在 a 后面。"""
    return a + move(d, 1, len(a))


def blocks(f):
    """给定单根表，分出统一移到第 1 列起的根块。"""
    if not f or f[0] or not all(f[1:]):
        raise ValueError("应为单根表")
    starts = [j for j, c in enumerate(f) if c and c[0][0] == 0] + [len(f)]
    if len(f) > 1 and starts[0] != 1:
        raise ValueError("第一枚根孩子缺失")
    return tuple(move(f[i:j], i, 1) for i, j in zip(starts, starts[1:]))


@lru_cache(maxsize=65536)
def _keys(c, t):
    return tuple(_key(h, t) for p, h in c)


@lru_cache(maxsize=65536)
def _cursor(src, w):
    i = j = 0
    while i < len(src) and j < len(w):
        a, b = src[i], w[j]
        i += int(a <= b)
        j += int(a >= b)
    return i


def _append(w, a):
    while w and w[-1] < a:
        w = w[:-1]
    return w + (a,)


def legal(f, stack=(), hosts=()):
    """直接检查 V、I、H、A、S。"""
    base = len(stack)
    for i, c in enumerate(f):
        x = base + i
        if base and (not c or c[0][0] < base - 1):
            return False
        query = ()
        start = x - 1
        for j, ((p, h), a) in enumerate(zip(c, _keys(c, x))):
            if p < 0 or p >= x or (j and c[j-1] < (p, h)):
                return False
            if p < len(hosts) and hosts[p] is not None and a >= hosts[p]:
                return False
            while start > p:
                b = stack[start]
                k = _cursor(_keys(b, start), query)
                if k == len(b) or not 0 <= b[k][0] < start:
                    return False
                start = b[k][0]
            if start != p:
                return False
            if h and not legal(h, stack + (c,), hosts + (None,)*(x - len(hosts)) + (a,)):
                return False
            start = p
            query = _append(query, a)
        stack += (c,)
    return True


def _positions(f, base=0, address=()):
    for i, c in enumerate(f):
        t = base + i
        if c:
            yield t, c, f[i+1:], address + (i,)
        for j, (_, h) in enumerate(c):
            if h:
                yield from _positions(h, t+1, address + (i, j))


def _trace(f, address):
    """严格宿主只取到所选的槽。active 中的末槽在查询路径上看作顶键。"""
    stack = ()
    active = set()
    while len(address) > 1:
        i, k = address[:2]
        stack += f[:i] + (f[i][:k+1],)
        active.add(len(stack) - 1)
        f = f[i][k][1]
        address = address[2:]
    return stack + f[:address[0]], active


def _parents(stack, active, q, w):
    while True:
        yield q
        col = stack[q]
        src = _keys(col, q)
        # 顶键永不被有限查询消耗，可先扫描它之前的全部键。
        j = _cursor(src[:-1] if q in active else src, w)
        if j == len(col):
            return
        q = col[j][0]


def _cut(f, address, k, p):
    i = address[0]
    c = f[i]
    if len(address) == 1:
        return f[:i] + (c[:k] + ((p, ()),),)
    j = address[1]
    a, h = c[j]
    g = _cut(h, address[2:], k, p)
    return f[:i] + (c[:j] + ((a, g),),)


def _kernel(v, address, k, p, y):
    """D3.3 的 F_K(Y)，返回 None 表示付款宿主的恢复槽耗尽。"""
    top = _cut(v, address, k, p)
    path = [(0, top)]
    while path[-1][1][-1][-1][1]:
        base, f = path[-1]
        path.append((base + len(f), f[-1][-1][1]))
    start, f = path[-1]
    t = start + len(f) - 1
    query = f[-1][:-1]
    level = max(i for i, (a, _) in enumerate(path) if a <= p)
    depth = len(path) - 1 - level
    origin, frame = path[level]
    col = frame[p-origin]
    i = _cursor(_keys(col, p), _keys(query, t))
    restore = col[i:]
    body = frame[p-origin+1:]
    shift = t-p
    splice = _copy(y, p, shift)
    if body:
        add = tuple((a, _copy(h, p, shift)) for a, h in restore)
        return (query + add,) + _copy(body, p, shift, depth, splice)
    if not restore:
        return None
    a, h = restore[-1]
    add = tuple((b, _copy(g, p, shift)) for b, g in restore[:-1])
    last = (a, _copy(h, p, shift, depth-1, splice))
    return (query + add + (last,),)


def _replace_last(m, p):
    c = m[-1]
    q, h = c[-1]
    e = (q, _replace_last(h, p)) if h else (p, ())
    return m[:-1] + (c[:-1] + (e,),)


def _material(t, tail):
    """横向正文改根。遇见首个旧号就改成 0，并在此截断。"""
    m = ROOT + _copy(tail, 0, -t)
    for i, (_, _, p) in enumerate(_word(m)):
        if p < 0:
            return _replace_last(_prefix(m, i+1), 0)
    return m


def _inspect(d, verify):
    v = ROOT + d
    if not d or not all(d) or d[0][0][0] != 0 or any(c[0][0] == 0 for c in d[1:]):
        raise InvalidBlock("模板必须恰有一棵根孩子树")
    if v >= LIMIT:
        raise InvalidBlock("该根块已到达总上界")
    if not legal(v):
        raise InvalidBlock("改到第一位置后不满足 V、I、H、A、S")
    if verify:
        for n in range(2, len(tuple(_word(v)))):
            if not legal(_prefix(v, n)):
                raise InvalidBlock(f"第 {n} 个紧凑前缀不合法")
    for t, c, tail, address in _positions(v):
        stack, active = _trace(v, address)
        w = ()
        for k in range(len(c)+1):
            if verify or k == len(c):
                start = c[k-1][0] if k else t-1
                for p in _parents(stack, active, start, w):
                    if k < len(c) and p <= c[k][0]:
                        break
                    if p == 0:
                        if tail:
                            yield address, _material(t, tail)
                    elif verify:
                        y = (c,) + tail
                        larger = _kernel(v, address, k, p, y)
                        if larger is None or larger <= y:
                            raise InvalidBlock(f"内部付款未覆盖，列地址 {address}，槽 {k}，父 {p}")
            if k < len(c):
                w = _append(w, _keys(c, t)[k])


def floor(r, d):
    """从已标准的原材料 r 保留所有不小于 d 的根块。"""
    p = ROOT
    for e in blocks(r):
        if e < d:
            break
        p = place(p, e)
    return p


@dataclass(frozen=True)
class Support:
    block: tuple
    materials: tuple
    greatest: tuple
    minimum: tuple

    @property
    def witness(self):
        return place(self.minimum, self.block)

    def allows(self, a):
        """a 须是界内单根标准项。"""
        return a >= self.minimum and (a == ROOT or blocks(a)[-1] >= self.block)


@lru_cache(maxsize=4096)
def analyze(d, verify=True):
    """d 不含首空根。verify=False 只用于已有标准实例的根块。"""
    materials = tuple(_inspect(d, verify))
    greatest = max((x for addr, x in materials), default=ROOT)
    if greatest >= LIMIT:
        raise InvalidBlock("必要的内部材料已达到界外")
    return Support(d, materials, greatest, floor(greatest, d))


def decompose(a):
    """反查单根表每一块的支撑，并依次验证标准性。"""
    prefix = ROOT
    out = []
    for d in blocks(a):
        s = analyze(d)
        if not s.allows(prefix):
            raise InvalidBlock(f"第 {len(out)+1} 根块的支撑或前块条件失败")
        prefix = place(prefix, d)
        out.append(s)
    if prefix != a:
        raise InvalidBlock("根块引用了其它根块的内部名字")
    return tuple(out)


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bt", help="普通一基印法，默认输入首空根加一棵根孩子树")
    parser.add_argument("--decompose", action="store_true", help="反查整个单根表")
    parser.add_argument("--prefix", help="再判断一个指定单根前缀能否接入该根块")
    args = parser.parse_args()
    x = parse_bt(args.bt)
    try:
        if args.decompose:
            reports = decompose(x)
        else:
            if not x or x[0]:
                raise InvalidBlock("须以空根起首")
            reports = (analyze(x[1:]),)
        for i, s in enumerate(reports, 1):
            print("根块", i, show_bt(ROOT + s.block))
            for at, r in s.materials:
                print("  归根材料", at, show_bt(r))
            print("  最小起点", show_bt(s.minimum))
            print("  第一实例", show_bt(s.witness))
        if args.prefix:
            if len(reports) != 1:
                parser.error("--prefix 需要一棵根孩子树")
            a = parse_bt(args.prefix)
            decompose(a)
            print("指定起点可接入" if reports[0].allows(a) else "指定起点不可接入")
    except (InvalidBlock, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
