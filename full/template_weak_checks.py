"""用原生标准性、语法序交叉核对弱区替换。"""
from collections import Counter
from random import Random
from full.detached_checks import samples
from full.embedding import LIMIT, bt_standard
from low.native_bt import show_bt

try:
    from .template_weak import code, build, names, relabel, finite_labels, compare, admissible, strong_letter, root_letter, anchor
except ImportError:
    from template_weak import code, build, names, relabel, finite_labels, compare, admissible, strong_letter, root_letter, anchor


def check(reps=125, attempts=5):
    rng = Random(14221)
    pairs = Random(31786)
    pool = [t for t in samples(reps) if t] + [((),)*k for k in range(1, 16)]
    top = [t for t in pool if len(t)>1 and all(t[1:])]
    counts = Counter()
    for a in top:
        g = code(a)
        assert build(g) == a
        w = sorted(set(names(g)))
        b = pairs.choice(top)
        assert compare(g, code(b)) == int(a>b)-int(a<b)
        counts["pairs"] += 1
        if not w:
            continue
        assert admissible(g), show_bt(a)
        assert build(g, finite_labels(g)) <= a
        counts["compressed"] += 1
        for i in range(attempts):
            sub = dict(zip(w, sorted(rng.sample(pool, len(w)))))
            t = build(g, sub)
            assert code(t) == relabel(g, sub)
            pred = max(sub.values()) < t
            assert t<LIMIT and bt_standard(t) == pred, (show_bt(a), show_bt(t), pred)
            counts["yes" if pred else "no"] += 1
    return counts


def check_anchors():
    try:
        from .template_support import blocks
    except ImportError:
        from template_support import blocks
    rng = Random(1623)
    pool = [t for t in samples(50) if t]
    counts = Counter()
    for d in sorted({d for t in pool if len(t)>1 and all(t[1:]) for d in blocks(t)}):
        if len(d[0]) == 1 and not d[0][0][1]:
            continue
        g = strong_letter(d)
        assert root_letter(g)
        counts["letters"] += 1
        if not admissible(g):
            counts["requires_prefix"] += 1
        w = sorted(set(names(g)))
        if not w:
            continue
        sub = dict(zip(w, sorted(rng.sample(pool, len(w)))))
        a, t = anchor(g, sub, check=False)
        assert bt_standard(t), show_bt(t)
        counts["anchor"] += 1
    return counts


if __name__ == "__main__":
    print(check())
    print(check_anchors())
