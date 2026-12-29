"""跨侧 ε 叶的有限名字判据与两个可显式配对的区间。"""
from __future__ import annotations
from math import isqrt
from functools import lru_cache
from full import double_code as dc, strong as st, ordinal_y as oy, weak_y as wy
from full import template_y_weak as yy, template_weak as tw, template_y_weak_epsilon as ep
from full import template_support as ts, template_graft as tg, graft_y as gy
from low.native_bt import parse_bt, show_bt


def padded(y):
    """无弱区的 Y 强词嵌入。输入为普通的非平凡单根标准词。"""
    if len(y)<2 or 1 in y[1:]:
        raise ValueError("需要至少两位的单根词")
    a=wy.encode(y)
    low=wy.extend((),0,0)
    b=((),)+tuple((low,)+tuple(wy.moved(h,0,1) for h in c) for c in a)
    return wy.decode(b,check=False)


def raw_support(side,t):
    return frozenset(ep.support(ep.code(t,side),side))


@lru_cache(maxsize=8192)
def block_support(side,d):
    ws=tw.names(tw.code(ts.ROOT+d)) if side=="bt" else yy.names(yy.code(st.BASE+d,check=False))
    return frozenset(x for v in ws for x in ep.leaves(ep.cnf(v,side)))


def coded_support(side,t):
    return frozenset(x for d in dc.encode(side=="bt",t,check=False)
                     for x in block_support(side,d))


def probe(indices):
    """有否使用最小名、有否使用正平方名。"""
    return 0 in indices,any(j>0 and isqrt(j)**2==j for j in indices)


def detect(indices, i, bound):
    """移位后仅调用平方名谓词，恢复任意指定位置的出现位。"""
    if not 0<=i<=bound:
        raise ValueError("位置不在约定有限区间内")
    a=(bound+2)**2-i
    return probe({j+a for j in indices})[1]


def small(side,j):
    """自然数 j 对应的第 j 枚 ε 叶。"""
    return ep.epsilon(j,side)


def initial(side,j):
    if side=="y":
        return (4,)+(7,)*j
    return (tg.HEAD,)+(((1,()),(1,())),)*j


def cutoff(side):
    return (4,7,8) if side=="y" else (tg.HEAD,((1,()),(1,())),((2,()),))


def theta_head(side):
    return (4,9,14,16) if side=="y" else parse_bt("(0)(1,1)(2^(3,1))")[1:]


def theta_cutoff(side):
    return (tg.star if side=="bt" else gy.star)(theta_head(side),cutoff(side))


def grade(side,h):
    j=len(h)-1
    if j<0 or h!=initial(side,j):
        raise ValueError("超出已配对的连续同胞首段")
    return j


def convert_letter(source,d,translate_leaf,*,theta=False):
    """映射低于 (4,7,8) 的字母，或 Θ 区间内的对应字母。"""
    bt=source=="bt"
    target="y" if bt else "bt"
    def visit(n,outer=False):
        if outer and theta:
            if n.head!=theta_head(source):raise ValueError("不是 Θ 的指定首段")
            h=theta_head(target)
        else:h=initial(target,grade(source,n.head))
        y=ep.cnf(n.exponent,source)
        v=ep.restore_cnf(y,target,{x:translate_leaf(x) for x in ep.leaves(y)})
        return dc.Node(h,tuple(visit(k) for k in n.children),v)
    return dc.pack(not bt,visit(dc.tree(bt,d),True))


def tail(source,t,translate_leaf,translate_anchor=None,*,theta=False):
    """输入为本侧实际 ε 代表，Y 须已取相对强词。高前缀用给定标定。"""
    bt=source=="bt"
    c=dc.encode(bt,t)
    lo=theta_head(source) if theta else initial(source,0)
    hi=theta_cutoff(source) if theta else cutoff(source)
    if not c or c[-1]<lo:
        raise ValueError("输入不属于指定初段族")
    j=next((i for i,d in enumerate(c) if d<hi),len(c))
    if j:
        if translate_anchor is None:
            raise ValueError("需要高前缀的标定")
        base=dc.encode(not bt,translate_anchor(dc.decode(bt,c[:j])))
    else:
        base=()
    low=tuple(convert_letter(source,d,translate_leaf,theta=theta) for d in c[j:])
    return dc.decode(not bt,base+low)
