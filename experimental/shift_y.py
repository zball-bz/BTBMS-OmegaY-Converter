"""只从分量根取一次底行的词可按数值整体平移。见 shift_y.md。"""

from full import weak_y as wy
from full.normal_y import _split_block, _through


def simple_roots(word):
    """每个独立分量根上所有接触最多为其自由底行。"""
    word = tuple(word)
    # 从独立根直接走到大于 2 的数已违反根条件。先排除它，避免在
    # 试切独立段时为一个本来不合法的候选展开巨大的自由地址段。
    if (
        word
        and word[0] == 1
        and all(type(k) is int and k > 0 for k in word)
        and any(a == 1 and b > 2 for a, b in zip(word, word[1:]))
    ):
        return False
    tab = wy.encode(word, check=False)
    low = ()
    for x, c in enumerate(tab):
        if not any(c):
            root = x
            low = wy.extend((), x, 0)
        elif c[root] > low:
            return False
    return True


def prepare(word):
    """逐分量对空根做至多一次原生分列，得到同秩原始词。"""
    term = tuple(word)
    if not term:
        return ()
    starts = [i for i, x in enumerate(term) if x == 1]
    if not starts or starts[0] != 0:
        raise ValueError("首位应为 1")
    out = []
    for k, a in enumerate(starts):
        z = term[a : starts[k + 1] if k + 1 < len(starts) else None]
        tab, profiles = wy._unpack(z, False)
        threshold = wy.extend((), 0, 0)
        end = _through(tab, 0, threshold)
        if end > 0:
            z = wy.decode(_split_block(tab, profiles, 0, threshold, end))
        out.extend(z)
    result = tuple(out)
    if not simple_roots(result):
        raise ValueError("根分列没有消去高接触")
    return result


def shift(prefix, base, word, *, check=True):
    """按共同偏移 base-1 将整词装入前缀。返回原始词，不要求结果标准。"""
    u, z = tuple(prefix), tuple(word)
    if check:
        wy.encode(u + (base,), check=False)
        if not simple_roots(z):
            raise ValueError("要先对分量根做分列")
    return u + tuple(base - 1 + x for x in z)


def following(prefix, base):
    """求一个平移块以后的连接词和下一个平移基数，见 shift_y.md。"""
    if type(base) is not int or base <= 1:
        raise ValueError("求后续块时基数须大于 1")
    p = tuple(prefix)
    one = wy.step(p + (base,), 1, check=False)
    two = wy.step(p + (base, base), 1, check=False)
    return one[len(p) :], two[-1]


def concatenate(prefix, base, words):
    """装入若干个已满足根条件的词，允许某些为空。返回原始词。"""
    terms = tuple(words)
    u = tuple(prefix)
    for i, z in enumerate(terms):
        old = u
        u = shift(u, base, z)
        if i + 1 < len(terms):
            bridge, base = following(old, base)
            u += bridge
    return u


def weak_entry(prefix, base):
    """检验第 4 节的充分条件，要求当前底分量根与第一子树之间只有底行接触。"""
    tab = wy.encode(tuple(prefix) + (base,), check=False)
    if base == 1:
        return True
    i = len(tab) - 1
    while True:
        p = next(k for k in range(i - 1, -1, -1) if tab[i][k])
        if not any(tab[p]):
            return tab[i][p] == wy.extend((), p, 0)
        i = p
