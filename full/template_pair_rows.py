"""双裸初段去掉完整弱区后，直接按两行或三行父号换侧。"""
from full import double_code as dc, strong as st, weak_y as wy
from full import template_y_weak as yy, template_weak as tw, template_y_weak_epsilon as ep
from full import template_support as ts, template_graft as tg, graft_y as gy
from low import plain_y

Y_LIMIT=(4,8)
Y_THREE=(4,8,16)
B_THREE=(tg.HEAD,((1,()),)*4)
B_LIMIT=(tg.HEAD,((1,()),)*3)
Y_THETA=(4,9,14,16)
B_THETA=(tg.HEAD,((1,(((2,()),(0,())),)),))


def two_rows(t,source):
    """t 已用有限正数安置所有弱区。"""
    if source=="y":
        rows=wy.rows(t,check=False)
        return ts.ROOT+tuple(tuple((p-1,()) for _,p in c) for c in rows[2:])
    if source!="bt":
        raise ValueError("侧别须为 y 或 bt")
    base=(((),False),((0,),False))
    return plain_y.decode(base+tuple((tuple(p+1 for p,h in c),False) for c in t[1:]))


def translate_letter(d,source,translate_leaf,*,three=False):
    """只在已许可的双裸字母上使用，叶名均为本侧普通标准代表。"""
    if source=="y":
        if not d or d[0]!=4 or d>=(Y_THREE if three else Y_LIMIT):raise ValueError("超出指定字母段")
        start=yy.code(st.BASE+d,check=False)
        end="bt"
    elif source=="bt":
        if not d or d[0]!=tg.HEAD or d>=(B_THREE if three else B_LIMIT):raise ValueError("超出指定字母段")
        start=tw.code(ts.ROOT+d)
        end="y"
    else:raise ValueError("侧别须为 y 或 bt")
    op=yy if source=="y" else tw
    other=tw if source=="y" else yy
    vals=op.finite_labels(start)
    prompt=op.build(start,vals)
    small=two_rows(prompt,source)
    g=other.code(small)
    mapping={}
    for v,tag in vals.items():
        a=ep.cnf(v,source)
        t=ep.restore_cnf(a,end,{x:translate_leaf(x) for x in ep.leaves(a)})
        mapping[(((),)*len(tag) if source=="y" else (1,)*len(tag))]=t
    return other.build(g,mapping)[1 if source=="y" else 2:]


def bound(source,theta,*,three=False):
    if source=="y":
        u=Y_THREE if three else Y_LIMIT
        return gy.star(Y_THETA,u) if theta else u
    u=B_THREE if three else B_LIMIT
    return tg.star(B_THETA,u) if theta else u


def transfer(d, source, translate_leaf, *, theta=False,three=False):
    if not theta:
        return translate_letter(d,source,translate_leaf,three=three)
    if source=="y":p,q=Y_THETA,B_THETA
    else:p,q=B_THETA,Y_THETA
    if not p<=d<bound(source,True,three=three):raise ValueError("不在指定 Θ 字母段")
    b=source=="bt"
    t=dc.tree(b,d)
    a=ep.cnf(t.exponent,source)
    v=ep.restore_cnf(a,"y" if b else "bt",{x:translate_leaf(x) for x in ep.leaves(a)})
    add=gy.star if b else tg.star
    w=q
    for child in t.children:
        w=add(w,translate_letter(dc.pack(b,child),source,translate_leaf,three=three))
    if v:w=(gy.weak if b else tg.weak)(w,v)
    return w
