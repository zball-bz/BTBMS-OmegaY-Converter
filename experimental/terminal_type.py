"""从完整字母直接读末位，或从升层词最后一枚字母还原。"""
from __future__ import annotations
from full import template_self as s, double_code as dc, template_y_weak_epsilon as ep
from . import self_front as sf


def tail(c):
    while c and not isinstance(c,ep.Atom):c=c[-1]
    return c.name if c else None


def letter(bt,d):
    t=sf.terminal(bt,d)
    if not t:return None
    if t[0]=='m':return '*'
    return tail(ep.cnf(t[1],s.side(bt)))


def via_lift(bt,h):
    """h 实头，叶为实际代表。"""
    a=s.lift(bt,h)
    if not a.word:return '*'
    j=letter(bt,a.word[-1])
    if j in ('*',None):return None
    k=s.index(bt,j)
    if k<len(a.old):return a.old[k]
    return letter(bt,a.high[k-len(a.old)])
