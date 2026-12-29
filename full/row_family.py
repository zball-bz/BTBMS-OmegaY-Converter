"""任意多同根标记、普通正高、宽根和双父后缀的直读。只在所给子序上证明。"""
from __future__ import annotations

from argparse import ArgumentParser
from functools import lru_cache

from . import row_pair as pair

Y2 = pair.Y2
raw = pair.raw


def marker(q, p=0):
    return ((p, (((q, ()), (p, ())),)),)


def basic(q):
    return ((0, (((q, ()),),)),)


def group(j):
    return ((1 << (j+1))+1, 3*(1 << j)+2, 7*(1 << (j-1))+3)


def require(m, l, k):
    if not (m >= 1 and l >= 0 and k >= 3):
        raise ValueError("要求 m 至少为 1、l 非负、k 至少为 3")


@lru_cache(maxsize=256)
def heads(m, l, k):
    require(m, l, k)
    b = ((),) + tuple(marker(i) for i in range(1, m+1))
    b += tuple(basic(m+i) for i in range(1,l+1)) + (raw(0,k),)
    nums = list(Y2)
    for j in range(2, k):
        mark = group(j)
        nums.extend(mark*m)
        nums.extend((mark[0],)*l)
        nums.append(1 << (j+1))
    return b, tuple(nums)


def terms(m, l, k, r=None, t=None, h=0):
    b, word = heads(m, l, k)
    if r is None and t is None and h == 0:
        return b, word
    tail = pair.y(k,r,t,h)[4*k:]
    n = len(b)
    b += (raw(n-1,r)+raw(0,t-r),)
    if h:
        b += (raw(n,1) if h == -1 else raw(0,h),)
    return b, word+tail


def from_BT(b):
    j = 1
    while j < len(b) and b[j] == marker(j):
        j += 1
    m = j-1
    while j < len(b) and b[j] == basic(j):
        j += 1
    if j == len(b) or len(b)-j > 3:
        raise ValueError("缺少宽根或后缀过长")
    l, k = j-1-m, len(b[j])
    r = t = None
    h = 0
    if j+1 < len(b):
        t = len(b[j+1])
        r = sum(p == j for p, _ in b[j+1])
    if j+2 < len(b):
        h = -1 if b[j+2] == raw(j+1,1) else len(b[j+2])
    u, word = terms(m, l, k, r, t, h)
    if b != u:
        raise ValueError("不合此族的 BT 形式")
    return word


def to_BT(y):
    y = tuple(y)
    if y[:len(Y2)] != Y2:
        raise ValueError("首段不合")
    i = len(Y2)
    m = 0
    while y[i:i+3] == group(2):
        i += 3
        m += 1
    l = 0
    while i < len(y) and y[i] == group(2)[0]:
        l += 1
        i += 1
    if not m or i >= len(y) or y[i] != 8:
        raise ValueError("缺少第一组和三裸")
    k = 3
    i += 1
    while i < len(y) and y[i] == group(k)[0]:
        mark = group(k)
        step = mark*m+(mark[0],)*l+(1 << (k+1),)
        if y[i:i+len(step)] != step:
            raise ValueError("相邻标记及普通高的次数不符")
        i += len(step)
        k += 1
    if i == len(y):
        return heads(m,l,k)[0]
    if len(y)-i not in (1,2):
        raise ValueError("后缀不合")
    sample = pair.to_BT(pair.y_prefix(k)+y[i:])
    t = len(sample[3])
    r = sum(p == 2 for p, _ in sample[3])
    h = 0 if len(sample)==4 else -1 if sample[4]==raw(3,1) else len(sample[4])
    return terms(m,l,k,r,t,h)[0]


def verify(compare=False):
    from . import weak_y as wy
    from .embedding import bt_standard
    if compare:
        from experimental.ladder import predict

    count = 0
    previous_b = previous_y = ()
    for m in range(1,4):
        for l in range(4):
            for k in range(3,8):
                start = Y2 + group(2)*m + (9,)*(l+1)
                expected = heads(m,l,k)[1] + group(k)*m + (group(k)[0],)*l
                if wy.step(start,k-2) != expected:
                    raise AssertionError(("升名真支",m,l,k))
                for u in [()] + [(r,t,h) for r in range(1,k) for t in range(r+1,k+1)
                                for h in (*range(k+1),-1)]:
                    b,y = terms(m,l,k,*u)
                    if not (b>previous_b and y>previous_y and bt_standard(b)
                            and wy.standard(y) and to_BT(y)==b and from_BT(b)==y):
                        raise AssertionError(("成员、次序或逆式",m,l,k,u))
                    if compare and predict(y)!=b:
                        raise AssertionError(("候选输出不同",m,l,k,u))
                    previous_b, previous_y = b,y
                    count += 1
    print(f"{count} 组成员、次序和逆式通过" + ("，另与候选输出一致" if compare else ""))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--compare", action="store_true")
    verify(parser.parse_args().compare)
