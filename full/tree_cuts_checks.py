"""穷举少量高字段，检验开启位置和区间引理。"""
from bisect import bisect_left
from functools import cache
from itertools import product

EMPTY = ((), 0)


@cache
def forests(size):
    if not size:
        return ((),)
    return tuple(
        ((children, h),) + rest
        for n in range(size)
        for children, h, rest in product(forests(n), range(3), forests(size-n-1))
        if not rest or (children, h) >= rest[0]
    )


def fields(s):
    for j, (children, h) in enumerate(s):
        for path, value in fields(children):
            yield (j,) + path, value
        yield (j,), h


def opening(s, path):
    j = path[0]
    children = s[j][0]
    if len(path) == 1:
        changed = children + (EMPTY,)
    else:
        changed = opening(children, path[1:])
    y = changed, 0
    while j and s[j-1] < y:
        j -= 1
    return s[:j] + (y,)


def verify(limit=5):
    all_words = sorted(s for n in range(limit+1) for s in forests(n))
    small = {
        h: [s for s in all_words if all(k < h for _, k in fields(s))]
        for h in range(3)
    }
    count = pairs = 0
    for s in all_words:
        for path, h in fields(s):
            up = opening(s, path)
            if not s < up:
                raise AssertionError(("未上升", s, path, up))
            i = bisect_left(small[h], s)
            if i < len(small[h]) and small[h][i] < up:
                raise AssertionError(("区间", s, up, small[h][i]))
            # 相邻同胞在相同孩子结构下遇到第一处不同的高度。
            for j, p in enumerate(path):
                parent = s
                for r in path[:j]:
                    parent = parent[r][0]
                if p and parent[p-1][0] == parent[p][0]:
                    target = path[:j] + (p-1,) + path[j+1:]
                    if opening(s, target) != up:
                        raise AssertionError(("同胞", s, path, target))
                    pairs += 1
            count += 1
    print(f"{len(all_words)} 个有序森林，{count} 个开启区间，{pairs} 组同胞字段，全部通过")


if __name__ == "__main__":
    verify()
