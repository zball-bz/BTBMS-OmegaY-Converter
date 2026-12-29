"""核对记录中各强字段的实际开启位置及其价格首批的上界。"""
from collections import Counter
from random import Random

from . import tree_shift as reader, weak_y as wy
from .tree_cuts_checks import fields
from .return_tree_checks import terms
from low.native_bt import bt_step
from low.native_bt import _prefix, _word


EMPTY = ((), ())


def opening(s, path):
    j = path[0]
    children = s[j][0]
    if len(path) == 1:
        changed = children + (EMPTY,)
    else:
        changed = opening(children, path[1:])
    y = changed, ()
    while j and s[j-1] < y:
        j -= 1
    return s[:j] + (y,)


def ungroup(s):
    return tuple((children, h) for children, group in s for h in group)


def visit(value, counts):
    if not value:
        return
    grade, index, flag, *cols = value
    if index:
        roots = ungroup(index[0])
        if roots:
            counts['roots'] += 1
        for position, h in fields(roots):
            if not h:
                continue
            counts['nonempty'] += 1
            if h[0] == reader._succ(grade):
                expected = (reader._succ(grade), (), 1, ((((1, 0), ()), ((0, grade), ())),))
                if h != expected:
                    raise AssertionError(("旧名改回", position, h, expected))
                counts["corrected"] += 1
            if h[0] > reader._succ(grade):
                cut = opening(roots, position)
                expected = reader._succ(reader._horizon(grade, cut))
                if h[0] != expected:
                    raise AssertionError(("实际开启级别", position, roots, h[0], expected))
                counts['opened'] += 1
                if h[1]:
                    child = ungroup(h[1][0])
                    if child >= cut:
                        raise AssertionError(("越过本次开启", position, roots, child))
                    counts['later'] += 1
            visit(h, counts)
        cols.append(index[1])
    for table in cols:
        for col in table:
            for _, h in col:
                visit(h, counts)


def verify():
    counts = Counter()
    words = set(terms())
    for u in range(1, 7):
        b = bt_step(reader.BT_TOP, u)
        for j in range(6):
            v = bt_step(b, j)
            words.add(v)
            if len(v) < 24:
                words.update(bt_step(v, n) for n in range(4))
    random = Random(271771)
    ywords = set()
    for times in range(500):
        b = reader.BT_TOP
        y = reader.Y_TOP
        for depth in range(7):
            n = random.choice((0, 1, 1, 2, 2, 3))
            b = bt_step(b, n)
            y = wy.step(y, n, check=False)
            if len(tuple(_word(b))) > 58:
                b = _prefix(b, random.randrange(21, 53))
            if len(y) > 49:
                y = y[:random.randrange(22, 48)]
            if b > reader.B0:
                words.add(b)
            if y > reader.Y0:
                ywords.add(y)
            if b <= reader.B0 or y <= reader.Y0:
                break
    for node in sorted(words):
        for col in reader._bt_key(node):
            for _, h in col:
                visit(h, counts)
    for node in sorted(ywords):
        for col in reader.y_key(node):
            for _, h in col:
                visit(h, counts)
    print(len(words), len(ywords), dict(counts))


if __name__ == "__main__":
    verify()
