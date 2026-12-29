"""单一任意次数开口的分解。"""
from __future__ import annotations
from full.embedding import bt_standard, LIMIT
from low.native_bt import parse_bt,show_bt,_copy
from functools import lru_cache
if __package__:
    from . import template_support as ts, template_graft as tg
else:
    import template_support as ts, template_graft as tg


def wrap(block, t, owner):
    parent=(owner,())
    first=block[0]
    source=block if first[0][1] else (first[1:],)+block[1:]
    z=ts.move(source,1,t)
    return ((parent,)+z[0],)+z[1:]


def plug(d,es=(),v=(),issuer=1):
    h=(((issuer,()),)*2,)*d
    for e in es:
        h+=wrap(e,issuer+len(h)+1,issuer)
    h+=tuple(c or ((issuer,()),) for c in _copy(v,0,issuer+1+len(h)))
    return h


def single(d,es=(),v=()):
    return ts.ROOT+(((0,plug(d,es,v)),),)


def proper(e):
    return bool(e and e[0] and e[0][0][0]==0 and e[0]!=((0,()),))


def test(d,es=(),v=(),check=True):
    t=single(d,es,v)
    if t>=LIMIT or any(a<b for a,b in zip(es,es[1:])):return False
    if v and not bt_standard(v):return False
    if v>=t:return False
    for e in es:
        if not proper(e):return False
        try:z=ts.analyze(e,check)
        except ts.InvalidBlock:return False
        if max(ts.ROOT+e,z.minimum)>=t:return False
    return True


def split(t):
    assert len(t)==2 and len(t[1])==1 and t[1][0][0]==0
    a=t[1][0][1]
    d=0
    while d<len(a) and a[d]==((1,()),)*2:d+=1
    k=d;es=[]
    while k<len(a) and len(a[k])>1:
        l=k+1
        while l<len(a) and a[l][0][0]>1:l+=1
        e=a[k][1:] if a[k][1][1] else ((0,()),)+a[k][1:]
        body=ts.move((e,)+a[k+1:l],2+k,1)
        es.append(body)
        k=l
    v=tuple(() if c==((1,()),) else _copy((c,),0,-k-2)[0] for c in a[k:])
    return d,tuple(es),v

def bare(n):
    return tuple((0,())for _ in range(n))


def column(entries):
    return tuple((0,plug(d,es,v))for d,es,v in entries)


def extract_height(h,issuer=1):
    if issuer!=1:
        return split(ts.ROOT+(((0,_copy(h,1,1-issuer)),),))
    return split(ts.ROOT+(((0,h),),))


def price_floor(v,d):
    return tg.support_floor(v,d)


def min_charge(entries,*,check=True):
    c=column(entries)
    if not c or not c[0][1] or any(a<b for a,b in zip(c,c[1:])):
        raise ts.InvalidBlock("需要以正高开始的有序根列")
    q=(c,)
    s=ts.ROOT
    for d,es,v in entries:
        if d<0 or any(a<b for a,b in zip(es,es[1:])):raise ts.InvalidBlock("次数或子块顺序不合格")
        for e in es:
            if not proper(e) or e>=q:raise ts.InvalidBlock("内字母越过所在列")
            a=ts.analyze(e,check).minimum
            s=max(s,price_floor(a,q))
        if v:
            if check and not bt_standard(v):raise ts.InvalidBlock("普通尾未通过标准性")
            s=max(s,price_floor(v,q))
    return s


def low(c,p):
    return bool(c and c[0]==(p,()) and (len(c)==1 or c[1][0]==0))


def unwrap(blob,start,p):
    c=blob[0]
    if not low(c,p) or len(c)<2:
        raise ts.InvalidBlock("不是外名开口")
    e=(c[1:] if c[1][1] else ((0,()),)+c[1:],)+blob[1:]
    d=ts.move(e,start,1)
    if not proper(d) or wrap(d,start,p)!=blob:
        raise ts.InvalidBlock("开口含有未被包住的外名")
    return d


def peel_all(d):
    if not proper(d):raise ts.InvalidBlock("不是强根块")
    j=next((i for i,c in enumerate(d[1:],1) if low(c,1)),len(d))
    h=d[:j]
    children=[]
    while j<len(d) and low(d[j],1) and len(d[j])>=2:
        k=j+1
        while k<len(d) and d[k] and d[k][0][0]>1:k+=1
        children.append(unwrap(d[j:k],j+1,1))
        j=k
    v=tuple(() if c==((1,()),) else _copy((c,),0,-j-1)[0] for c in d[j:])
    if join_all(h,children,v)!=d:raise ts.InvalidBlock("末弱区外名不合格")
    return h,tuple(children),v


def join_all(h,es,v):
    out=h
    for e in es:out+=wrap(e,1+len(out),1)
    return out+tuple(c or ((1,()),)for c in _copy(v,0,len(out)+1))


@lru_cache(maxsize=8192)
def support_all(d):
    h,es,v=peel_all(d)
    if not es and not v:return ts.analyze(h).minimum
    if any(a<b for a,b in zip(es,es[1:])) or any(e>=d for e in es):
        raise ts.InvalidBlock("子字母次序不合格")
    if v and not bt_standard(v):
        raise ts.InvalidBlock("末弱区不标准")
    return max([ts.analyze(h).minimum,price_floor(v,d)]+[price_floor(support_all(e),d) for e in es])


def open_column(c):
    """从标准式首个正高根列取出全部价格。c 已在位置 1。"""
    if not c or c[0][1]==() or any(p!=0 for p,h in c):
        raise ValueError("需要首槽正高的根列")
    entries = tuple(extract_height(h) for p,h in c)
    if column(entries)!=c:
        raise ts.InvalidBlock("非规定的根价开口")
    return entries


def header_ok(c):
    """按各开口单独验证首列，而非检查该列的整个原生路径。"""
    try:
        return min_charge(open_column(c))==ts.ROOT
    except (ValueError,ts.InvalidBlock):
        return False


def direct_lift(entries):
    """返回最小起点及实际的第一实例。"""
    a=min_charge(entries)
    return a,ts.place(a,(column(entries),))


def _ep():
    from full import template_y_weak_epsilon as ep
    return ep


def _seq(t):
    return (t,) if isinstance(t,_ep().Atom) else t


def _number(v):
    return v[0] if len(v)==1 and isinstance(v[0],_ep().Atom) else tuple(v)


def _charge_block(e):
    ep=_ep()
    f,ch,v=peel_all(e)
    h=ep.Atom((1,f))
    low=_charge_old(v)
    tail=tuple(map(_charge_block,ch))+_seq(low)
    if tail and ep.compare_cnf(tail[0],h)>0:
        return _number(tail)
    return _number((h,)+tail)


def _charge_old(v):
    ep=_ep()
    a=ep.cnf(v,"bt")
    return ep.rename_cnf(a,{z:(0,z) for z in ep.leaves(a)})


def form(entries):
    """(10) 的联合高叶语法；(0,E) 是旧叶，(1,f) 是真正的首段名。"""
    return tuple((d,_number(tuple(map(_charge_block,es))+_seq(_charge_old(v)))) for d,es,v in entries)


def read_word(t):
    ep=_ep()
    seq=_seq(t)
    i=0;ch=[]
    while i<len(seq):
        a=seq[i]
        k,f=max(ep.leaves(a),default=(0,()))
        if not k:break
        body=_seq(a)
        if body[0]==ep.Atom((1,f)):
            body=body[1:]
        sub,u=read_word(_number(body))
        ch.append(join_all(f,sub,u))
        i+=1
    tail=_number(seq[i:])
    if not ep.valid_cnf(tail) or any(k for k,e in ep.leaves(tail)):
        raise ts.InvalidBlock("高字母未按正规形排序")
    tab={z:z[1] for z in ep.leaves(tail)}
    return tuple(ch),ep.restore_cnf(tail,"bt",tab)


def unform(code):
    return tuple((d,*read_word(t)) for d,t in code)


def supports(code):
    """每枚出现过的叶的实际支撑表。"""
    tags={z for d,t in code for z in _ep().leaves(t)}
    return {tag:(ts.place(support_all(tag[1]),tag[1]) if tag[0] else tag[1]) for tag in tags}


def compare(a,b):
    """比较两列的 (10) 正规码。"""
    ep=_ep()
    for (d,t),(e,u) in zip(a,b):
        if d!=e:return int(d>e)-int(d<e)
        c=ep.compare_cnf(t,u)
        if c:return c
    return int(len(a)>len(b))-int(len(a)<len(b))


if __name__=="__main__":
    from argparse import ArgumentParser
    p=ArgumentParser(description=__doc__)
    p.add_argument("word",help="两枚外列的 BT 词")
    w=parse_bt(p.parse_args().word)
    if len(w)!=2 or w[0]:
        p.error("需要单根加一枚正高根列")
    e=open_column(w[1])
    a,t=direct_lift(e)
    raw=form(e)
    assert unform(raw)==e
    print("各槽次数",tuple(d for d,_,_ in e))
    print("最小起点",show_bt(a))
    print("第一实例",show_bt(t))
    for (k,z),b in sorted(supports(raw).items()):
        print("高名" if k else "旧叶",show_bt(ts.ROOT+z if k else z),"支撑",show_bt(b))
