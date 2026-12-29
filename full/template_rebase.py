"""把 BT ε 点改写为全双裸根块词。"""
from __future__ import annotations
from functools import lru_cache
from low.native_bt import _word, _copy, show_bt
from full.embedding import bt_standard
from experimental.fan_epsilon import is_epsilon
if __package__:
    from .template_support import ROOT, InvalidBlock, analyze, blocks, place
    from .template_graft import HEAD
else:
    from template_support import ROOT, InvalidBlock, analyze, blocks, place
    from template_graft import HEAD


def split(t):
    j = next((i for i,c in enumerate(t) if c == HEAD), len(t))
    h=t[:j]
    return h, blocks(t)[len(blocks(h)):]


def hat(h):
    if not h[1:] or any(c==HEAD for c in h):
        raise ValueError("须用非平凡的全高前缀")
    def go(f, last):
        out=[]
        for i,c in enumerate(f):
            row=[]
            for j,(p,g) in enumerate(c):
                end=last and i+1==len(f) and j+1==len(c)
                old=end and not g and not p and j==1 and not c[0][1]
                row.append((0 if old else p+1,go(g,end)))
            out.append(tuple(row))
        return tuple(out)
    return (HEAD,)+go(h[1:],True)


@lru_cache(maxsize=16384)
def encode(t):
    """t 须为真标准 ε 点，允许单独空根作为底。"""
    h,rest=split(t)
    if h==ROOT:
        return rest
    d=hat(h)
    return rest if rest and d<rest[0] else (d,)+rest


def above(c,d):
    i=next((j for j,z in enumerate(c) if z<=d),len(c))
    return c[:i]


@lru_cache(maxsize=16384)
def needed(d, check=True):
    if not d or d[0]!=HEAD:
        raise InvalidBlock("字母首列须为双裸")
    r=analyze(d,check)
    return above(encode(r.minimum),d)


def permits(c,check=True):
    try:
        return (all(a>=b for a,b in zip(c,c[1:]))
                and all(needed(d,check)<=c[:i] for i,d in enumerate(c)))
    except InvalidBlock:
        return False


def decode(c,check=True):
    """不必搜索原生分支。check=False 须预先确认许可和支撑。"""
    if not c:
        return ROOT
    if check and not permits(c):
        raise InvalidBlock("不是合法的降序双裸字母词")
    b=analyze(c[0],check).minimum
    if b==ROOT or hat(b)!=c[0]:
        b=place(b,c[0])
    for d in c[1:]:
        b=place(b,d)
    return b


@lru_cache(maxsize=16384)
def letter_leaves(d):
    """d 已许可。所有弱区名字都来自某个真实实例。"""
    if __package__:
        from . import template_weak as tw, template_y_weak_epsilon as ep
    else:
        import template_weak as tw, template_y_weak_epsilon as ep
    return frozenset(a for v in tw.names(tw.code(ROOT+d))
                     for a in ep.leaves(ep.cnf(v, "bt")))


def needed_from_leaves(d):
    return max((above(encode(e), d) for e in letter_leaves(d)), default=())


def permits_leaves(c, check=True):
    """仅用字母许可、次序及 ε 叶与整词的严格比较。"""
    if any(d < e for d,e in zip(c,c[1:])):
        return False
    for d in c:
        if not d or d[0] != HEAD:
            return False
        if check:
            try:
                analyze(d)
            except InvalidBlock:
                return False
        if any(encode(e) >= c for e in letter_leaves(d)):
            return False
    return True


def leaves_of_word(c):
    return frozenset(e for d in c for e in letter_leaves(d))


def main():
    from argparse import ArgumentParser
    from low.native_bt import parse_bt
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("term",help="一基印法的 BT ε 项")
    args=parser.parse_args()
    t=parse_bt(args.term)
    if not bt_standard(t) or not (is_epsilon(t) or t==ROOT):
        parser.error("需要界内标准的 ε 项或单独空根")
    c=encode(t)
    for i,d in enumerate(c,1):
        print("字母",i,show_bt(ROOT+d))
        print("  最小起点",show_bt(analyze(d).minimum))
        print("  严格支撑",tuple(show_bt(ROOT+e) for e in needed(d)))
        print("  ε 叶",tuple(show_bt(e) for e in sorted(letter_leaves(d))))
    print("解码",show_bt(decode(c)))


if __name__=="__main__":
    main()
