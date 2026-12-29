"""只在一个实际本名标记处补一枚根，并直接比较补根与真实展开。"""
from __future__ import annotations

from collections import Counter

from low.native_bt import bt_step, show_bt
from .embedding import bt_standard


def mark(p):
    return ((p, (((p+1, ()), (p, ())),)),)


def root(p, n):
    return ((p, ()),)*n


def elevate(t, p, d):
    """附加一枚 d 行入口。这里仅处理明确指定的根。"""
    x = p + 2
    if x >= len(t) or len(t[x]) <= d or t[x] != root(p, len(t[x])):
        return t
    end = x + 1
    while end < len(t):
        c = t[end]
        if c and (c[0][0] >= x or (len(c)>d and c==root(p,len(c)))):
            end += 1
        else:
            break

    def move(T, active, tail):
        out = []
        for j, c in enumerate(T):
            row = []
            for k, (r, h) in enumerate(c):
                last = tail and j+1 == len(T) and k+1 == len(c)
                if r >= x:
                    s = r+2
                elif active and r == p and not (last and k+1 <= d):
                    s = x
                else:
                    s = r
                row.append((s, move(h, active, last)))
            out.append(tuple(row))
        return tuple(out)

    body = root(p,d), mark(x)
    return t[:x]+body+move(t[x:end], True, True)+move(t[end:], False, True)


def verify():
    counts = Counter()
    for d in range(3,7):
        if d == 3:
            p, pre = 0, ((),mark(0))
        else:
            p, pre = 2, ((),mark(0),root(0,d-1),mark(2))
        x = len(pre)
        for k in range(d+1,d+5):
            first = pre + (root(p,k),)
            for n in range(1,5):
                left = bt_step(elevate(first,p,d), n)
                right = bt_step(first, n+1 if k==d+1 else n)
                right = elevate(right,p,d)
                if left != right:
                    raise AssertionError(("首根",d,k,n,show_bt(left),show_bt(right)))
                counts["首根"] += 1

            for t in range(2,k+1):
                for r in range(1,t):
                    word = first+(root(x,r)+root(p,t-r),)
                    if d==3 and not bt_standard(word):
                        raise AssertionError(("原表",show_bt(word)))
                    for n in range(1,5):
                        left = bt_step(elevate(word,p,d),n)
                        right = bt_step(word,n)
                        if t <= d:
                            for z in range(len(right)-2,p,-1):
                                if right[z+1] == mark(z):
                                    right = elevate(right,z,d)
                        right = elevate(right,p,d)
                        if left != right:
                            raise AssertionError(("末根",d,k,t,r,n,show_bt(left),show_bt(right)))
                        counts["末名保留" if t<=d else "末名移位"] += 1
                        if d==3:
                            counts["标准起点的真步"] += 1
    print(dict(counts))


if __name__ == "__main__":
    verify()
