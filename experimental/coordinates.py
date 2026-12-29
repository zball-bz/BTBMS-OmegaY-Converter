"""在任意高度定位，输出超大对角串与根部的重复写法。"""

from __future__ import annotations

from experimental import cnf_upper as cnf, high_roots as root, root_stack, root_release, dormant, dormant_diagonal as tagged
from experimental.diagonal import Point
from experimental import three
from experimental import subrelay, bare_profile as bp, zero_layers as zr
from full import flat_cuts as fc
from full import closed_fees as fees, marked_cuts as mc
from experimental.relay_rows import Relay, locate_relay, identify
from experimental.active_points import Active,locate_active
from full import barriers, calibrated as ca, weak_y as wy
from full.embedding import bt_standard
from full.fan import Inconsistent
from low import bridge as low


def levels(s):
    text=s.strip().replace("，",",")
    if text in ("∅","()","[]",""):return ()
    nums=tuple(map(int,text.strip("()[]").split(",")))
    if min(nums)<0:raise ValueError("只接受非负整数")
    return nums


def _delta(x,k):
    return (f"({x},{x})"+(f"{{{k}}}" if k>1 else "")) if k else ""


def anchor_text(v):
    cnf._valid(v)
    if not v:return "(0)"
    parts=[]
    for j,d in enumerate(v):
        h=_delta(2,d-1)+"(2)" if d and j+1==len(v) else _delta(2,d)
        parts.append("1"+("^"+h if h else ""))
    return "(0)("+",".join(parts)+")"


def root_text(q):
    """直接由压缩参数得到一基印法。不展开 Δ 的次数。"""
    x=2
    heads=[]
    for d,n in q.runs:
        for _ in range(n):
            heads.append(_delta(x,d-1)+f"({x},1")
            x+=d
    s=_delta(x,q.tail)
    for a in reversed(heads):
        s=a+("^"+s if s else "")+")"
    return "(0)(1"+("^"+s if s else "")+")"


def point_text(q):
    v,r=q.levels,q.copies
    if not r:return anchor_text(v)
    if not v:return "(0)"*(r+1)
    out=["(0)"]
    for x in range(1,r+1+int(not v[-1])):
        tail=(x==r and v[-1]>0)
        terms=[]
        for d in (v[:-1] if tail else v):
            h=_delta(x+1,d)
            terms.append(str(x)+("^"+h if h else ""))
        if tail:
            k=_delta(x+1,v[-1]-1)
            terms.extend((f"{x}^{k}({x+1},{x})",f"{x}^{k}({x+1})"))
        out.append("("+",".join(terms)+")")
    return "".join(out)


def stack_text(rows):
    """行内正次数为价格。下一行安装在本行最后一枚双裸处。"""
    x=2
    layers=[]
    for i,r in enumerate(rows):
        head=[str(owner)] if i else []
        prefix=[_delta(x,d) for d in r[:-1]]
        last=_delta(x,r[-1]-(i+1<len(rows)))
        layers.append((head,prefix,last))
        owner=x
        x+=r[-1]
    body=""
    for head,fees,end in reversed(layers):
        parts=head+["1"+("^"+h if h else "") for h in fees+[end+body]]
        body="("+",".join(parts)+")"
    return "(0)"+body


def anchor(v, r=0, *, compact=False):
    q=Point(tuple(v),r)
    y=q.y()
    if ca.locate(False,y,check=False)!=(q,True) or not wy.standard(y):
        raise Inconsistent("对角列反读失败")
    if compact:b=point_text(q)
    else:
        z=q.bt()
        if not bt_standard(z) or ca.locate(True,z,check=False)!=(q,True):
            raise Inconsistent("对角点未通过原生检验")
        b=low.show_bt(z)
    return {"levels":q.levels,"copies":r,"y":low.show_y(y),"bt":b}



def tag_text(q):
    v=q.levels
    prefix="(0)"+"".join(f"(1^{_delta(j,q.d)}({j}))" for j in range(2,q.r+2))
    x=q.r+2
    if v:
        pieces=[]
        for i,k in enumerate(v):
            a=_delta(x,k-1)+f"({x})"if i==len(v)-1 and k else _delta(x,k)
            pieces.append("1"+("^"+a if a else ""))
        prefix+="("+",".join(pieces)+")"
    return prefix


def tag_report(q,compact):
    y=q.y()
    if not wy.standard(y)or tagged.locate(False,y)!=(q,True):
        raise Inconsistent("标记对角点的 Y 端未通过检验")
    if compact:b=tag_text(q)
    else:
        t=q.bt()
        if not bt_standard(t)or tagged.locate(True,t)!=(q,True):
            raise Inconsistent("标记对角点的 BT 端未通过检验")
        b=low.show_bt(t)
    return dict(offset=q.d,marks=q.r,levels=q.levels,y=low.show_y(y),bt=b,
                relation="=")


def tip_text(d):
    return tag_text(tagged.Tag(d,1,()))+"(2)"


def gate(d,compact):
    v=barriers.v_point(d)
    if compact:
        g=_delta(2,d)
        if not d:
            l=u="(0)(1^(2)(2))"
        else:
            l=u=f"(0)(1^{g}(2,1),1^{g},1)"
        b=tip_text(d)
    else:
        l,u=map(low.show_bt,barriers.v_bounds(d))
        b=low.show_bt(dormant.tip(d)[1])
    return dict(offset=d,y=low.show_y(v),lo=l,hi=u,tip_y=low.show_y((1,d+3,d+4)),tip_bt=b)


def structural(q,y,compact):
    """在压缩坐标中也能识别大于六位点的旧根部错误。"""
    rows=root_stack.as_stack(q).rows
    if not compact or sum(sum(row)for row in rows)<1024:
        b=q.bt()
        if not bt_standard(b):raise Inconsistent("子序的 BT 端未通过标准性")
        return ca.compare(y,b)
    v=rows[0]
    if v[-1]>=2:
        r=int(len(rows)!=2 or rows[1]!=(0,))
        point=Point(v,r)
        w,hit=ca.locate(False,y)
        if w!=point:return 1 if w>point else -1
        if hit:return -1
        i,_=locate_active(False,y,w)
        if i:return 1
    return None


def _structure_result(mode,bt,y,order,**fields):
    status="两个子序中的配对，完整秩尚未确定"
    connector="  ⇄  "
    if order is not None:
        connector={1:"  <  ",0:"  =  ",-1:"  >  "}[order]
        status=("这条旧配对与完整秩冲突，已按新分界改列严格不等式"
                if order else "由已知分界验证的相同秩")
    return dict(mode=mode,bt=bt,y=y,rank_comparison=order,exact=order==0,status=status,
                result=bt+connector+y,**fields)



def active_text(q):
    """不展开次数。每个完整块和末列均以一基父号显示。"""
    out=["(0)"]
    for j in range(1,q.copies+2):
        last=j>q.copies
        a=j+1
        slots=[f"{j}^{_delta(a,k)}" for k in(q.head if last else q.levels)]
        if last:slots.extend((f"{j}^{_delta(a,q.d)}({a},{j})",f"{j}^{_delta(a,q.degree)}",str(j)))
        out.append("("+",".join(slots)+")")
    return "".join(out)


def active_report(q,compact):
    y=q.y()
    if not wy.standard(y)or ca.locate(False,y)!=(q.parent,False)or locate_active(False,y,q.parent)!=(q.degree,True):
        raise Inconsistent("带最低行出边的 Y 词未复原")
    if compact:b=active_text(q)
    else:
        z=q.bt()
        if not bt_standard(z)or ca.locate(True,z)!=(q.parent,False)or locate_active(True,z,q.parent)!=(q.degree,True):
            raise Inconsistent("BT 分界未复原")
        b=low.show_bt(z)
    return dict(levels=q.levels,copies=q.copies,degree=q.degree,bt=b,y=low.show_y(y),
                raw_y=low.show_y(q.raw()),exact=True)



def relay_text(q):
    r=q.copies
    j=r+1
    x=j+1
    out=active_text(Active(q.levels,r,q.d if isinstance(q,Relay) else q.grade))
    # 末尾的一枚裸换为第二次数串及相应的结尾。
    out=out[:-len(str(j))-1]
    terms=[]
    for i,k in enumerate(q.inner):
        final=i==len(q.inner)-1
        h=_delta(x,k-1)+f"({x})" if final and not q.plus else _delta(x,k)
        terms.append(str(j)+("^"+h if h else ""))
    if q.plus:terms.append(str(j))
    return out+",".join(terms)+")"


def relay_report(q,compact):
    y=q.y()
    if not wy.standard(y) or identify(False,y)!=q:
        raise Inconsistent("第二次数串没有从 Y 侧复原")
    if compact:b=relay_text(q)
    else:
        z=q.bt()
        if not bt_standard(z) or identify(True,z)!=q:
            raise Inconsistent("第二次数串没有从 BT 侧复原")
        b=low.show_bt(z)
    return dict(levels=q.levels,copies=q.copies,inner=q.inner,plus=q.plus,
                bt=b,y=low.show_y(y),exact=True)


def branch_report(d,k,j,compact):
    y=barriers.branch_at(False,d,k,j)
    if not wy.standard(y):raise Inconsistent("原始支的标准词未通过检验")
    if compact:
        parts=["(0)"]
        for i in range(1,j+1):
            x=i+1
            parts.append(f"({i}^{_delta(x,d)}({x},{i}),{i}^{_delta(x,k)})")
        x=j+2
        u=_delta(x,d)
        parts.append(f"({j+1}^{u}({x},{j}),{j+1}^{u}({x}))")
        b="".join(parts)
    else:
        t=barriers.branch_at(True,d,k,j)
        if not bt_standard(t):raise Inconsistent("原始支的 BT 像不是标准式")
        b=low.show_bt(t)
    return dict(offset=d,degree=k,branch=j,bt=b,y=low.show_y(y),exact=True)



def ledge(d,compact=False):
    if not d:
        return dict(offset=0,y=low.show_y(barriers.A0),bt=low.show_bt(barriers.B0),relation="=",exact=True)
    q=Active((d+1,),1)
    return dict(active_report(q,compact),offset=d,relation="=")


def marks_text(q):
    out=["(0)"]
    rows=[((d,),True)for d in q.marks]+[((0,),False)]*q.bare
    if q.tail:rows.append((q.tail,bool(q.tail[-1])))
    for x,(row,end) in enumerate(rows,2):
        a=[]
        for i,k in enumerate(q.prefix+row):
            if end and i==len(q.prefix)+len(row)-1:
                h=_delta(x,k if len(row)==1 and x<=len(q.marks)+1 else k-1)+f"({x})"
            else:h=_delta(x,k)
            a.append("1"+("^"+h if h else ""))
        out.append("("+",".join(a)+")")
    if q.tip:out.append(f"({len(rows)+1})")
    return "".join(out)


def marks_report(q,compact):
    y=q.y()
    if not wy.standard(y):raise Inconsistent("标叶的 Y 端未通过检验")
    if compact:b=marks_text(q)
    else:
        z=q.bt()
        if not bt_standard(z):raise Inconsistent("标叶的 BT 端未通过检验")
        b=low.show_bt(z)
    return dict(prefix=q.prefix,marks=q.marks,tail=q.tail,bare=q.bare,tip=q.tip,
                y=low.show_y(y),bt=b,exact=True)


def subreport(q,compact):
    if isinstance(q,Relay):return relay_report(q,compact)
    y=q.y()
    if not wy.standard(y) or subrelay.identify(False,y)!=q:raise Inconsistent("活动档内的 Y 词没有复原")
    r=q.copies
    j=r+1
    x=j+1
    k=q.grade
    crest=isinstance(q,subrelay.Crest)
    if compact:
        if not crest:
            b=relay_text(q)
        else:
            b=active_text(q.base)
            b=b[:-len(str(j))-2]+f"({x}))"
    else:
        z=q.bt()
        if not bt_standard(z) or subrelay.identify(True,z)!=q:raise Inconsistent("活动档内的 BT 式没有复原")
        b=low.show_bt(z)
    return dict(levels=q.levels,copies=q.copies,degree=k,crest=crest,
                inner=() if crest else q.inner,plus=None if crest else q.plus,
                bt=b,y=low.show_y(y),exact=True)


def flat_report(q,compact):
    y=q.y()
    if not wy.standard(y):raise Inconsistent("行表没有给出标准 Y 词")
    if compact:
        out=["(0)"]
        for x,w in enumerate(q.rows,2):
            row=[]
            for i,k in enumerate(w):
                h=(_delta(x,k-1)+f"({x})" if k and i==len(w)-1 else _delta(x,k))
                row.append("1"+("^"+h if h else ""))
            out.append("("+",".join(row)+")")
        if q.tip:out.append(f"({len(q.rows)+1})")
        b="".join(out)
    else:
        z=q.bt()
        if not bt_standard(z):raise Inconsistent("行表没有给出标准 BT 表")
        b=low.show_bt(z)
    return dict(rows=q.rows,tip=q.tip,y=low.show_y(y),bt=b,exact=True)


def profile_report(q,compact):
    if compact:
        out=["(0)"]
        for x,z in enumerate(q.D,2):
            a=[f"1^{_delta(x,e)}"for e in q.P]
            a.append(f"1^{_delta(x,z)}({x})")
            out.append("("+",".join(a)+")")
        for x,h in enumerate(q.h,len(q.D)+2):
            a=[f"1^{_delta(x,e)}"for e in q.P]+["1"]*h
            out.append("("+",".join(a)+")")
        b="".join(out)
    else:
        z=q.bt()
        if not bt_standard(z):raise Inconsistent("不同裸尾的 BT 表非标准")
        b=low.show_bt(z)
    y=q.y()
    if not wy.standard(y):raise Inconsistent("不同裸尾的 Y 词非标准")
    return dict(prefix=q.P,marks=q.D,widths=q.h,bt=b,y=low.show_y(y),exact=True)


def zero_report(q,compact):
    v=q.levels
    y=q.y()
    r=q.copies
    m=getattr(q,"m",None)
    if compact:
        out=["(0)"]
        for i in range(1,r+2):
            k=i+1
            tail=i==r+1
            a=[f"{i}^{_delta(k,e)}"for e in (v[:-1] if tail else v)]
            if tail:
                a.append(f"{i}^{_delta(k,v[-1]-1)}({k},{i})")
                a+=([str(i)]*(m+1) if m else [f"{i}^({k})"])
            out.append("("+",".join(a)+")")
        b="".join(out)
    else:
        z=q.bt()
        if not bt_standard(z):raise Inconsistent("多裸行不是标准 BT 项")
        b=low.show_bt(z)
    if not wy.standard(y):raise Inconsistent("多裸行不是标准 Y 词")
    return dict(levels=v,copies=r,bare=m+1 if m else None,bt=b,y=low.show_y(y),exact=True)


def pocket_report(d,kind="root",n=None,*,compact=False,shared=False):
    f=fees.Shared if shared else fees
    y=f.orbit(False,d,n) if n is not None else getattr(f,kind)(False,d)
    if compact:
        if n is not None or kind=="first":
            n=n or 0
            j=2+n*(d+2)
            def body(j,tail):
                k=f"{j-1}^{_delta(j,d)}({j},{j-1})," if shared else ""
                return k+f"{j-1}^{_delta(j,d)}({j}){tail}"
            tail=body(j,f"({j})")
            for _ in range(n):
                j-=d+2
                tail=body(j,"("+tail+")")
            b="(0)("+tail+")"
        else:
            k="1^"+_delta(2,d)+"(2,1)"
            b="(0)("+k+(","+k if shared else ",1^(2)" if kind=="after" else "")+")"
    else:
        z=f.orbit(True,d,n) if n is not None else getattr(f,kind)(True,d)
        if not bt_standard(z):raise Inconsistent("外名或闭材料未通过 BT 检验")
        b=low.show_bt(z)
    if not wy.standard(y):raise Inconsistent("闭材料或外名的 Y 端未通过检验")
    return dict(offset=d,kind="orbit" if n is not None else kind,branch=n,
                shared=shared,y=low.show_y(y),bt=b,exact=True)


def _fee_candidates(bt,d,t,compact,*,shared=False):
    f=fees.Shared if shared else fees
    for kind in ("root","first"):
        yield getattr(f,kind)(bt,d),lambda kind=kind:pocket_report(d,kind,compact=compact,shared=shared)
    if not f.first(bt,d)<t<f.root(bt,d):return
    a,h=0,len(t) if not bt else 1
    if bt:
        u=t
        i=int(shared)
        while len(u)>1 and len(u[1])>i and len(u[1][i][1])>=d+2:
            u=u[1][i][1][d:]
            h+=1
    while a+1<h:
        i=(a+h)//2
        if f.orbit(bt,d,i)<=t:a=i
        else:h=i
    for i in [a,a+1]:
        w=f.orbit(bt,d,i)
        yield w,lambda i=i:pocket_report(d,n=i,compact=compact,shared=shared)
        if w==t:return
    if compact and not bt and d>4096:return
    s,e=f.floor(bt,d,t)
    from convert import _derive
    from experimental.graded_trees import Outside
    try:u=_derive(bt,s)[0]
    except Outside:return
    for j in range(1 if e else 2):
        m=s+((() if bt else 1),)*j
        other=u+((1 if bt else ()),)*j
        value=f.build(bt,d,m)
        peer=f.build(not bt,d,other)
        y,b=(peer,value)if bt else(value,peer)
        yield value,lambda y=y,b=b:dict(kind="closed_fee",y=low.show_y(y),bt=low.show_bt(b),exact=True)


def high_report(d,r,compact):
    """单个整高或 K 后接一裸。"""
    y=barriers.high_cut(False,d,r)
    if compact:
        u=_delta(2,d+1) if r else _delta(2,d)+"(2,1),1"
        b="(0)(1^"+u+")"
    else:b=low.show_bt(barriers.high_cut(True,d,r))
    return dict(y=low.show_y(y),bt=b,d=d,kind="pure" if r else "single_bare",exact=True)


def whole_text(h):
    """完整行或直接 Y 支的 BT 端。一次性按物理宿主计算，不展开双列。"""
    v,r=h.levels,h.copies
    tail=getattr(h,"step",None)
    d=v[-1]-1
    out=["(0)"]
    for x in range(1,r+1):
        if x!=r or tail is None:
            out.append("("+",".join(f"{x}^"+_delta(x+1,e) for e in v)+")")
            continue
        a=x+1+tail*(d+1)
        inner=""
        for j in range(tail,-1,-1):
            line=[f"{x}^"+_delta(a,e) for e in v[:-1]]
            L=_delta(a,d)
            if j==tail:
                line.extend([f"{x}^{L}({a},{x})",f"{x}^{L}({a})({a})"])
            else:line.append(f"{x}^{L}({a},{inner})")
            inner=",".join(line)
            a-=d+1
        out.append("("+inner+")")
    return "".join(out)


def whole_report(h,compact):
    y=h.y()
    text=whole_text(h)if compact else low.show_bt(h.bt())
    if not wy.standard(y):raise Inconsistent("完整行的 Y 端未通过标准判定")
    return dict(y=low.show_y(y),bt=text,levels=h.levels,copies=h.copies,
        branch=getattr(h,"step",None),kind="whole",exact=True)


def nested_report(tag,compact):
    name,d,*r=tag
    y=barriers.nf.at(False,tag)
    if not compact:b=low.show_bt(barriers.nf.at(True,tag))
    else:
        f="1^"+_delta(2,d)+"(2,1)"
        if name=="inner_parent":row=f+f"({d+3},1)"
        elif name=="many":row=",".join([f]*r[0])
        elif name=="many_sup":row=f+"(2)"
        elif name in ("row_head","upper_pair"):
            row="1^"+_delta(2,d)+"(2,1)"*(r[0] if r else 2)
        elif name=="row_sup":row=f+f"({3+d})"
        elif name=="stage":
            a=3+d
            s="1^"+_delta(a,d)+f"({a},1)"
            if r[0]:s+=",1^"+_delta(a,r[0])
            row="1^"+_delta(2,d)+"(2,"+s+",1)"
        else:raise ValueError("未知内层参数")
        b="(0)("+row+")"
    return dict(y=low.show_y(y),bt=b,kind=name,parameter=r,d=d,exact=True)


def three_report(q,compact):
    f=q.form()
    if three.read_form(f)!=q:raise Inconsistent("三位词压缩表反读失败")
    kind,i,j,k=q.spec()
    b=three.compact(f)if compact else low.show_bt(q.bt())
    return dict(y=low.show_y(q.y()),bt=b,kind=kind,third=q.b,
                index=(i,j,k),maximum=three.total(q.a),exact=True)


def _derived_term(bt,t):
    from convert import _derive
    from experimental.graded_trees import Outside
    try:other=_derive(bt,t)[0]
    except Outside:return None
    y,b=(other,t)if bt else(t,other)
    return dict(y=low.show_y(y),bt=low.show_bt(b),exact=True,kind="derived")


def joint_report(q,compact):
    from full.grades import format_compact
    from experimental.middle_active import identify as joint_read
    if joint_read(False,q.y())!=q:raise Inconsistent("未能还原中间收尾的活动点")
    b=format_compact(q.form()) if compact else low.show_bt(q.bt())
    return dict(kind="middle_active",levels=q.levels,copies=q.copies,grade=q.grade,
                inner=q.inner,stop=q.stop,y=low.show_y(q.y()),bt=b,exact=True)

def middle_report(q,compact):
    from full.grades import format_compact
    from experimental.middle_relay import identify as middle_read
    if middle_read(False,q.y())!=q:raise Inconsistent("未能读回保留的最高行")
    b=format_compact(q.form())if compact else low.show_bt(q.bt())
    return dict(kind="middle",levels=q.levels,copies=q.copies,inner=q.inner,stop=q.stop,y=low.show_y(q.y()),bt=b,exact=True)


def lifted_report(p,compact):
    from full.grades import format_compact,encode
    b=format_compact(encode(p.bt(),check=False)) if compact else low.show_bt(p.bt())
    return dict(kind="second_limit" if p.offset is not None else "second_tree",
                y=low.show_y(p.y()),bt=b,offset=p.offset,exact=True)


def second_report(q,compact):
    from full.grades import format_compact
    b=format_compact(q.compact()) if compact else low.show_bt(q.bt())
    return dict(kind="second_diagonal",d=q.d,first=q.first,row=q.row,y=low.show_y(q.y()),bt=b,exact=True)


def copy_row_report(row,c,compact):
    from full.grades import format_compact
    from experimental.copy_row import Band
    f=row.form(c)
    if row.read_form(f)!=c:raise Inconsistent("末位终段的反读失败")
    b=format_compact(f) if compact else low.show_bt(row.bt(c))
    ans=dict(kind="copied_digit",levels=row.levels,copies=row.r,minimum=row.begin,
             maximum=row.end,count=row.num,y=low.show_y(row.y(c)),bt=b,exact=True)
    if row.r:
        upper=Band(row.levels,row.r)
        if c>=upper.begin:
            local,shift=upper.slot(c)
            if f!=upper.form(c):raise Inconsistent("局部三位式与整行费用不符")
            ans.update(local=local,shift=shift)
    return ans


def plateau_report(p,compact):
    from full.grades import format_compact
    from full.plateau import Plateau
    f=p.form()
    if Plateau.from_form(f)!=p:raise Inconsistent("单根复制行的反读失败")
    return dict(kind="plateau",degree=p.D,copies=p.r,minimum=1,maximum=p.maximum,
                last=p.c,y=low.show_y(p.y()),bt=format_compact(f) if compact else low.show_bt(p.bt()),exact=True)


def _candidates(bt,t,point,compact):
    from full.four import Four, neighbors as short_neighbors
    from full.grades import format_compact
    for item in short_neighbors(bt,t):
        z=item.at(bt)
        def show(item=item):
            if not isinstance(item,Four):return three_report(item,compact)
            return dict(kind="four",y=low.show_y(item.y()),rule=item.kind,
                        bt=format_compact(item.form())if compact else low.show_bt(item.bt()),
                        exact=True)
        yield z,show
        if z==t:return
    v,r=point.levels,point.copies
    if not v:return
    d=v[-1]-1
    if d>=0 and r and len(v)==1:
        from full.plateau import Plateau
        for z in Plateau(v[0],r,1).neighbors(bt,t):
            if z is not None:
                a=z.at(bt)
                yield a,lambda z=z:plateau_report(z,compact)
                if a==t:return
    if d>=0 and r and len(v)>1:
        from full.copied_digit import DigitRow
        band=DigitRow(v,r)
        for c in band.neighbors(bt,t)[:2]:
            if c is not None:
                a=band.at(bt,c)
                yield a,lambda c=c:copy_row_report(band,c,compact)
                if a==t:return
    if d>=0 and r:
        from experimental.middle_relay import Middle,adjacent
        for h in adjacent(bt,t,point):
            if h:
                a=h.at(bt)
                yield a,lambda h=h:(middle_report if isinstance(h,Middle)else relay_report)(h,compact)
                if a==t:return
    if d>=1 and r:
        from experimental.middle_active import Joint,adjacent as active_pair
        for h in active_pair(bt,t,point):
            if h:
                a=h.at(bt)
                if isinstance(h,Joint):show=joint_report
                elif isinstance(h,Active):show=active_report
                else:show=subreport
                yield a,lambda h=h,show=show:show(h,compact)
                if a==t:return
    if d>=0 and r==1 and len(v)==1:
        from full.second_intervals import neighbors
        if not compact or d<=4096:
            from experimental.lifted_bounds import locate as lifted_locate
            box=lifted_locate(t,bt,d,check=False)
            for h in (box.below,box.above):
                if h:
                    u=h.at(bt)
                    yield u,lambda h=h:lifted_report(h,compact)
                    if u==t:return
        for q in neighbors(bt,d,t):
            u=q.at(bt)
            yield u,lambda q=q:second_report(q,compact)
            if u==t:return
    if not r and len(v)==1:
        low_point,high_point,e=three.adjacent(bt,t,v[0]+2)
        for candidate in (low_point,high_point):
            if candidate is not None:
                yield candidate.at(bt),lambda candidate=candidate:three_report(candidate,compact)
        if e:return
        if v[0]:
            new=barriers.fork_cuts.read(bt,t)
            if new is not None:
                yield t,lambda:barriers.fork_cuts.show(new,compact)
                return
    if not r and len(v)>1 and v[-1]:
        new=barriers.fork_cuts.lift(bt,t,v)
        if new is not None:
            yield t,lambda:barriers.fork_cuts.show(new,compact)
            return
    k,hit=locate_active(bt,t,point)
    if k:
        active=Active(v,r,k)
        yield active.at(bt),lambda:active_report(active,compact)
        if hit:return
        q,hit=barriers.after_active(bt,t,point,k)
        if q is not None:
            yield q.at(bt),lambda:subreport(q,compact)
            if hit:return
        if not isinstance(q,subrelay.Crest):
            if q is None:
                z=Relay(v,r,(0,)) if k==d else subrelay.Cascade(v,r,k,(0,))
            elif isinstance(q,Relay):z=q.next()
            else:z=subrelay.Cascade(v,r,k,q.inner+(0,)if q.plus else q.inner)
            yield z.at(bt),lambda:subreport(z,compact)
            return
    elif not r:
        a,b,e=fc.locate(bt,t,v,verify=True)
        yield a.at(bt),lambda:flat_report(a,compact)
        if e:return
        if b is not None:
            yield b.at(bt),lambda:flat_report(b,compact)
            return
    if d>=0 and not k:
        row,e=zr.locate_bare(bt,t,point)
        if row is not None:
            yield row.at(bt),lambda:zero_report(row,compact)
            if e:return
        if not isinstance(row,zr.Top):
            nxt=row.next()if row is not None else zr.LayerZero(v,r,1)
            yield nxt.at(bt),lambda:zero_report(nxt,compact)
    if k<d:
        end=Active(v,r,k+1)
        yield end.at(bt),lambda:active_report(end,compact)
    if r and d>=0 and not k:
        a,b,e=barriers.pc.locate(bt,t,v,r)
        for h in (a,b):
            if h is not None:yield h.at(bt),lambda h=h:whole_report(h,compact)
        if e:return
    if len(v)>1:return
    if d>=0 and not r and not k:
        yield barriers.high_cut(bt,d,r),lambda:high_report(d,r,compact)
    if not d:
        if not r:
            cut=barriers.v_bounds(0)[0] if bt else barriers.v_point(0)
            yield cut,lambda:dict(y=low.show_y(barriers.v_point(0)),bt="(0)(1^(2)(2))")
        elif r==1:
            yield barriers.B0 if bt else barriers.A0,lambda:ledge(0,compact)
    if r==1 and d>=0 and not k:
        yield from _fee_candidates(bt,d,t,compact,shared=True)
        for x,tag in barriers.nf.landmarks(bt,d,t):
            yield x,lambda tag=tag:nested_report(tag,compact)
            if t==x:return
    if not r and k<d:
        j,e=barriers.branch_location(bt,t,d,k+1)
        if j:
            yield barriers.branch_at(bt,d,k+1,j),lambda:branch_report(d,k+1,j,compact)
            if e:return
        yield barriers.branch_at(bt,d,k+1,j+1),lambda:branch_report(d,k+1,j+1,compact)
        if not k and not j:yield from _fee_candidates(bt,d,t,compact)


def _locate(bt,t,compact):
    op="locate-bt" if bt else "locate-y"
    point,exact=ca.locate(bt,t)
    v,r=point.levels,point.copies
    q=Point(v,r+1)
    a=anchor(v,r,compact=compact)
    b=anchor(v,r+1,compact=compact)
    name="y" if bt else "bt"
    lo,hi=(point.bt(),q.bt()) if bt else (point.y(),q.y())
    if not exact:
        for x,show in _candidates(bt,t,point,compact):
            if x==t:
                a=show()
                exact=True
                break
            if lo<x<t:a,lo=show(),x
            if t<x<hi:b,hi=show(),x
    if not exact and (bt or max(v,default=0)<=4096):
        direct=_derived_term(bt,t)
        if direct is not None:
            a=direct
            exact=True
    x,z=a[name],b[name]
    left=right="<"
    return dict(mode=op,levels=v,copies=r,lower=a,upper=b,exact=exact,
        bounds=None if exact else (x,left,right,z),
        status="按两向秩界定位，依据待复核的纸面推导",
        result=x if exact else f"{x}  {left}  对应项  {right}  {z}")


def report(op,s,compact=False):
    def done(data):
        if compact:
            data["notation"]="(x,x){k} 表示把括号中的同一列在高度内连写 k 次。"
        return data

    if op in ("general","general-bt","no2","no2-bt","tree-y","tree-bt","open-y","open-bt",
              "group-y","group-bt","serial","serial-bt"):
        from full.grades import format_compact,encode
        bt=op.endswith("-bt")
        t=low.parse_bt(s) if bt else low.parse_y(s)
        proven=op.startswith("group-")
        data={}
        if proven:
            from full.return_rows import Relay as Return,translate as switch
            value=switch(t,bt)
            v=Return.read(bt,t,check=False)
            data=dict(levels=v.levels,groups=v.groups,stop=v.stop,limit=v.limit,
                      indices="父号参数从 0 起，BT 文本从 1 起")
            status="同列多次退父，依据待复核的双向纸面推导"
        elif op.startswith("general"):
            from .graded_letters import invert,predict
            value=invert(t) if bt else predict(t)
            status="通用双向算法，已核对两端标准性和字面往返，等秩证明稿待独立复核"
            data=dict(proof="PROOF.md",proof_status="draft")
        elif op.startswith("no2"):
            from .high_slice import no_two
            from .naked_reverse import invert as no_two_inverse
            value=no_two_inverse(t) if bt else no_two(t)
            if not bt and no_two_inverse(value,check=False)!=t:
                raise ArithmeticError("整数对反读没有还原原词")
            status="不含 2 的三类附高算法，已核对标准性和字面往返，任意项等秩待证"
        elif op.startswith("tree-"):
            from .branching import translate as tree
            value=tree(t,bt)
            status="无 2 的分支试算，已验标准性和往返，任意项等秩待证"
        elif op.startswith("open-"):
            from .branch_letters import translate as opened
            value=opened(t,bt)
            status="保留两层低地址的试算，已验标准性和往返，任意项等秩待证"
        else:
            from .serial_letters import invert,predict
            value=invert(t) if bt else predict(t)
            status="至 1,4 的字母算法，已检验标准性和字面往返，整段等秩待证"
        y,b=(value,t) if bt else (t,value)
        z=low.show_y(y)
        a=format_compact(encode(b,check=False)) if compact else low.show_bt(b)
        return done(dict(mode=op,exact=proven,status=status,y=z,bt=a,
                         roundtrip=True,result=z+("  ↔  " if proven or op.startswith("general") else "  ?  ")+a,**data))
    if op in ("rising","rising-bt"):
        from .positive_triangle import Triangle,translate,atom_count
        from full.grades import format_compact,encode
        if op=="rising":
            y=low.parse_y(s)
            b=translate(y)
        else:
            b=low.parse_bt(s)
            y=translate(b,True)
        f=encode(b,check=False)
        z=low.show_y(y)
        a=format_compact(f)if compact else low.show_bt(b)
        trail=[]
        if len(y)>=2:Triangle.from_y(y).form(trail)
        return done(dict(mode=op,exact=False,status="严格递增词的实验公式，已验字面往返，一般等秩性待证",
                         y=z,bt=a,roundtrip=True,atoms=atom_count(f),
                         restorations=sum(e[0]=="restore"for e in trail),
                         final_cut=next((e[-1] for e in trail if e[0]=="settle"),None),
                         projections=sum(e[0]=="project"for e in trail),
                         result=z+"  ?  "+a))
    if op in ("four","four-bt"):
        from full.four import Four
        from full.grades import format_compact
        if op=="four-bt":
            actual=low.parse_bt(s)
            if not bt_standard(actual):raise ValueError("需要原生标准 BT 项")
            r=Four.read(True,actual)
            if not r:raise ValueError("输入不是四位词公式中的一项")
        else:r=Four.parse(s)
        f=r.form()
        if Four.from_form(f)!=r:raise Inconsistent("四位公式的反读失败")
        y=low.show_y(r.y())
        b=format_compact(f) if compact else low.show_bt(r.bt())
        rating="derived" if r.a<=3 and r.status=="paid" else r.status
        title={"paid":"第四位正出价，双向纸面稿中的位表反射待复核",
               "zero":"零次直接列，静态末切的反向证明尤其需要复核",
               "derived":"四位词公式，双向纸面推导待复核"}[rating]
        return done(dict(mode=op,exact=True,y=y,bt=b,first=r.a,third=r.b,
                         minimum=1,maximum=r.maximum,last=r.c,rule=r.kind,
                         status=title,roundtrip=True,result=y+" ↔ "+b))
    if op=="four-low":
        from full.four_words import Row
        from full.grades import format_compact
        r=Row.parse(s)
        f=r.form()
        if Row.from_form(f)!=r:raise Inconsistent("四位下段的反读失败")
        y=low.show_y(r.y())
        b=format_compact(f) if compact else low.show_bt(r.bt())
        return done(dict(mode=op,exact=True,y=y,bt=b,first=r.a,third=r.b,
                         minimum=1,maximum=r.end,last=r.c,
                         status="四位词末数至第三位加一，纸面推导待复核",result=y+" ↔ "+b))
    if op=="plateau":
        from full.plateau import Plateau
        data=plateau_report(Plateau.parse(s),compact)
        return done(dict(data,mode=op,status="单根任意正复制数的整行，纸面推导待复核",result=data["y"]+" ↔ "+data["bt"]))
    if op=="ridge-row":
        from .ridge_line import RidgeLine
        from full.grades import format_compact
        r=RidgeLine.parse(s)
        f=r.form()
        if RidgeLine.from_form(f)!=r:raise Inconsistent("首复制点行的反读失败")
        y=low.show_y(r.y())
        b=format_compact(f) if compact else low.show_bt(r.bt())
        return done(dict(mode=op,exact=True,y=y,bt=b,first=r.a,third=r.H,
                         minimum=1,maximum=r.maximum,last=r.c,
                         status="首复制点的整行，纸面推导待复核",result=y+" ↔ "+b))
    if op=="descending-row":
        from experimental.descending_row import Line
        from full.grades import format_compact
        q=Line.parse(s)
        f=q.form()
        if Line.from_form(f)!=q:raise Inconsistent("不增前缀行的反读失败")
        b=format_compact(f) if compact else low.show_bt(q.bt())
        y=low.show_y(q.y())
        return done(dict(mode=op,exact=True,y=y,bt=b,prefix=q.prefix,minimum=1,
                         maximum=q.maximum,last=q.last,status="不增前缀全部末数，纸面推导待复核",
                         result=y+" ↔ "+b))
    if op=="copy-row":
        from full.copied_digit import DigitRow
        row,c=DigitRow.parse(s)
        a=copy_row_report(row,c,compact)
        return done(dict(a,mode=op,status="固定前缀的末位终段，纸面推导待复核",result=a["y"]+" ↔ "+a["bt"]))
    if op=="middle":
        from experimental.middle_relay import Middle
        prefix,sep,tail=s.partition("/")
        head,at,copies=prefix.partition("@")
        inner,more,stop=tail.partition("/")
        if not(at and sep and more):raise ValueError("应写 主次数串@复制数/第二次数串/末父（零基）")
        if "/" in stop:
            from experimental.middle_active import Joint
            rest,stop=stop.split("/")
            v=Joint(levels(head),int(copies),int(inner),levels(rest),int(stop))
            a=joint_report(v,compact)
        else:
            v=Middle(levels(head),int(copies),levels(inner),int(stop))
            a=middle_report(v,compact)
        return done(dict(a,mode=op,status="中间收尾的纸面推导，待复核",result=a["y"]+" ↔ "+a["bt"]))
    if op=="packets":
        from .root_packets import Packet
        z=Packet.parse(s)
        f=z.form()
        if Packet.read_form(f)!=z or Packet.read_y(z.y())!=z:raise Inconsistent("同根外名列未能反读")
        y=low.show_y(z.y())
        b=three.compact(f)if compact else low.show_bt(z.bt())
        return done(dict(mode=op,y=y,bt=b,parameters=z.label(),exact=True,result=b+"  =  "+y,
            status="多枚同根外名列的双向纸面推导，待复核"))
    if op=="tip-row":
        parts=levels(s)
        if len(parts)==4 and parts[0]==1 and parts[2]==parts[1]+1:parts=(parts[1],parts[-1])
        if len(parts)!=2:raise ValueError("需给出 a,c 或 1,a,a+1,c")
        lib=barriers.fork_cuts
        z=lib.TipRow(*parts)
        f=z.form()
        if z!=lib.TipRow.read_form(f):raise Inconsistent("压缩式未还原四位词")
        b=three.compact(f)if compact else low.show_bt(z.bt())
        y=low.show_y(z.y())
        return done(dict(bt=b,y=y,exact=True,mode=op,result=b+"  =  "+y,maximum=lib.maximum(z.a),status="四位词尖点行的双向纸面推导，待复核"))
    if op in ("fork-forest","tip-path"):
        lib=barriers.fork_cuts
        if op=="fork-forest":
            z=lib.Forest.parse(s.removesuffix("*"))
            if s.endswith("*"):z=lib.Exit(z)
        else:
            z=lib.TipPath.parse(s)
            if not z.positive:raise ValueError("纯次数串末位为 0 时只证了上界")
        a=lib.show(z,compact)
        return done(dict(a,mode=op,result=a["bt"]+"  =  "+a["y"],status="同根分叉后的末段纸面推导，待复核"))
    if op=="spine":
        spec,sep,b=s.partition('@')
        z=barriers.fork_cuts.Spine.parse(spec)
        if sep:z=z.branch(int(b))
        a=barriers.fork_cuts.show(z,compact)
        return done(dict(a,mode=op,result=a["bt"]+"  =  "+a["y"],status="递降次数主线的纸面推导，待复核"))
    if op=="fork-tail":
        z=barriers.fork_cuts.Tail.parse(s)
        a=barriers.fork_cuts.show(z,compact)
        return done(dict(a,mode=op,result=a["bt"]+"  =  "+a["y"],status="末组对角串的纸面推导，待复核"))
    if op=="early":
        left,sep,right=s.partition("/")
        lib=barriers.fork_cuts
        z=lib.Early(levels(left),*levels(right)) if sep and right!="*" else lib.Edge(levels(left))
        a=lib.show(z,compact)
        return done(dict(a,mode=op,result=a["bt"]+"  =  "+a["y"],status="向早组付款的纸面推导，待复核"))
    if op in ("fork","one-list","fork-row","fusion","nested","mix","fan","fan-return","crest","crest-levels"):
        left,sep,right=s.partition("|")
        head=levels(left)if sep else ()
        if sep:s=right
        lib=barriers.fork_cuts
        if op=="fork":
            core,sep,num=s.partition("@")
            z=lib.Series.parse(core)
            if sep:z=z.branch(int(num))
        elif op=="crest":z=lib.Crest.parse(s)
        elif op=="crest-levels":z=lib.Levels.parse(s)
        elif op=="fan":z=lib.Fan.parse(s)
        elif op=="fan-return":
            z=lib.Return.parse(s)
            if head and z.case=="bare":z=lib.Edge(head+(z.d+1,));head=()
        elif op=="mix":z=lib.Mix.parse(s)
        elif op=="nested":
            d,t,h,k,r=levels(s)
            z=lib.OpenFork(d,t,h,k,r)
        elif op=="fusion":
            params,U,V=s.split("/")
            d,h,r=levels(params)
            z=lib.Fusion(d,h,levels(U),levels(V),r)
        else:
            params,row=s.split("/")
            spec=levels(params)
            if op=="one-list":
                d,i=spec
                z=lib.OneList(d,levels(row),i)
            else:
                d,j,i=spec
                z=lib.Row(d,j,levels(row),i)
        if head:z=lib.fp.Lift(head,z)
        a=lib.show(z,compact)
        return done(dict(a,mode=op,result=a["bt"]+"  =  "+a["y"],status="分组式的双向纸面推导，待复核"))
    if op=="three":
        data=levels(s)
        if len(data)==3 and data[0]==1:data=data[1:]
        if len(data)!=2:raise ValueError("需要 a,b 或 1,a,b")
        q=three.Three(*data)
        a=three_report(q,compact)
        return done(dict(a,mode=op,result=a["bt"]+"  =  "+a["y"],status="三位标准词的纸面推导，待复核"))
    if op in ("stack-fee","many","same-high"):
        left,sep,right=s.partition(",")
        d=int(left)
        if d<0 or not sep:raise ValueError("需要两个参数 d,k")
        if op=="stack-fee":tag=("stage",d,int(right))
        elif right=="*":tag=("many_sup" if op=="many" else "row_sup",d)
        else:
            m=int(right)
            if m<=0:raise ValueError("重复数应为正")
            tag=("many" if op=="many" else "row_head",d,m)
        a=nested_report(tag,compact)
        return done(dict(a,mode=op,status="外名及其内层的双向秩界，纸面推导待复核",
                         result=a["y"]+" ↔ "+a["bt"]))
    if op=="whole":
        head,sep,n=s.strip().partition("/")
        v,has,r=head.partition("@")
        v,r=levels(v),int(r)if has else 1
        h=barriers.pc.Branch(v,r,int(n))if sep else barriers.pc.Pure(v,r)
        a=whole_report(h,compact)
        return done(dict(a,mode=op,status="完整纯高行和直接 Y 支，纸面推导待复核",
            result=a["y"]+" ↔ "+a["bt"]))
    if op in ("pure","single-bare"):
        a=high_report(int(s),int(op=="pure"),compact)
        return done(dict(a,mode=op,status="三列组和一裸的双向秩界，纸面推导待复核",
            result=a["y"]+" ↔ "+a["bt"]))
    if op=="flat":
        word=s.strip()
        tip=word.endswith("*")
        q=fc.RowPoint(tuple(levels(z) for z in word.removesuffix("*").split("/")),tip)
        a=flat_report(q,compact)
        return done(dict(a,mode=op,status="各列独自定次数的根孩子表，证明稿待复核",
            result=a["y"]+" ↔ "+a["bt"]))
    if op=="bare-profile":
        p,_,width=s.strip().partition("/")
        v,_,m=p.partition("@")
        a=profile_report(bp.Profile(levels(v),levels(m),levels(width)),compact)
        return done(dict(a,mode=op,status="同一公共头上的多种裸尾长度，证明稿待复核",result=a["y"]+" ↔ "+a["bt"]))
    if op=="bare-row":
        p,_,width=s.strip().partition("/")
        v,has,r=p.partition("@")
        v,r=levels(v),int(r) if has else 0
        if width=="*" and v and v[-1]==1:
            a=dict(anchor(v,r+1,compact=compact),exact=True)
        else:
            z=zr.Top(v,r) if width=="*" else zr.LayerZero(v,r,int(width)-1)
            a=zero_report(z,compact)
        return done(dict(a,mode=op,status="外名后的多裸或其极限，证明稿待复核",result=a["y"]+" ↔ "+a["bt"]))
    if op in ("pocket","shared-pocket"):
        shared=op=="shared-pocket"
        ds,sep,tail=s.strip().partition("@")
        if shared and tail=="I":raise ValueError("共享版不使用 I 选项")
        a=pocket_report(int(ds),"after" if tail=="I" else "root",
                        int(tail) if sep and tail!="I" else None,compact=compact,shared=shared)
        return done(dict(a,mode=op,status="外名和相邻闭高度，等秩推导待复核",
                    result=a["y"]+" ↔ "+a["bt"]))
    if op=="marks":
        pre,sep,tail=s.strip().partition("/")
        head,at,ds=pre.partition("@")
        tip=tail.endswith("*")
        tail=tail.removesuffix("*")
        copies=int(tail[1:]) if tail.startswith("b") else 0
        z=mc.Cut(levels(head) if at else (),levels(ds if at else head),
                 () if copies else levels(tail),copies,tip)
        a=marks_report(z,compact)
        return done(dict(a,mode=op,status="带公共头的分档标叶与末裸同胞，等秩推导待复核",
                    result=a["y"]+" ↔ "+a["bt"]))
    if op=="relay":
        pre,sep,inner=s.strip().partition("/")
        if not sep or not inner:raise ValueError("应写 次数串@复制数/可选活动次数/第二次数串，可附末尾负号")
        word,has,r=pre.partition("@")
        theta=levels(word)
        if not theta:raise ValueError("外次数串不可为空")
        r=int(r) if has else 0
        grade,mid,li=inner.partition("/")
        k=int(grade) if mid else theta[-1]-1
        if mid:inner=li
        plus=not inner.endswith("-")
        if inner=="*":
            if k==theta[-1]-1:
                v=anchor(theta,r+1,compact=compact)
                a=dict(v,exact=True)
            else:a=subreport(subrelay.Crest(theta,r,k),compact)
        else:
            ds=levels(inner.removesuffix("-").removesuffix("+"))
            q=(Relay(theta,r,ds,plus) if k==theta[-1]-1
               else subrelay.Cascade(theta,r,k,ds,plus))
            a=subreport(q,compact)
        return done(dict(a,mode=op,status="复制区间内的第二次数串，等秩推导待复核",
                    result=a["y"]+" ↔ "+a["bt"]))
    if op=="raw-branch":
        params=levels(s)
        if len(params)!=3:raise ValueError("需要 档号,第二次数,正支号")
        a=branch_report(*params,compact)
        return done(dict(a,mode=op,status="六位式在标准化前的真实正支，等秩稿待复核",
                    result=a["y"]+" ↔ "+a["bt"]))
    if op=="active":
        path,_,k=s.partition("/")
        word,has,r=path.partition("@")
        v=Active(levels(word),int(r)if has else 0,int(k) if k else None)
        a=active_report(v,compact)
        return done(dict(a,mode=op,status="带最低行出边的分界，两向证明稿待复核",
                    result=a["y"]+" ↔ "+a["bt"]))

    if op=="tag":
        marks,sep,values=s.partition("/")
        x=levels(marks)
        if len(x)!=2:raise ValueError("应写 档号,重复数/弱降次数串，斜杠和次数串可以一起省去")
        q=tagged.Tag(*x,levels(values)if sep else ())
        a=tag_report(q,compact)
        exact=a["relation"]=="="
        return done(dict(a,mode=op,exact=exact,
                    status="带孤立高叶的对角点，等秩证明稿待复核"if exact else "当前只有从 Y 到 BT 的上界",
                    result=a["y"]+(" ↔ " if exact else " ≤ ")+a["bt"]))
    if op=="gate":
        v=gate(int(s),compact)
        y=v["y"]
        proof=(v["lo"]+" = "+y if v["hi"]==v["lo"] else v["lo"]+" ≤ "+y+" ≤ "+v["hi"])
        return done(dict(v,mode=op,exact=v["lo"]==v["hi"],status="重复串的极限和六位词的秩界，待复核",
                      result=v["tip_y"]+" = "+v["tip_bt"]+" < "+proof))

    if op=="ledge":
        a=ledge(int(s),compact)
        return done(dict(a,mode=op,status="八位词的两向秩推导，待复核",
            result=a["y"]+"  "+a["relation"]+"  "+a["bt"]))
    if op=="anchor":
        digits,sep,number=s.partition("@")
        v=anchor(levels(digits),int(number) if sep else 0,compact=compact)
        return done(dict(v,mode=op,status="对角点及复制点等秩的纸面推导，待复核",
                   result=v["y"]+" ↔ "+v["bt"]))
    if op in ("stack","unstack"):
        if op=="stack":
            q=root_stack.Stack(tuple(levels(t) for t in s.split("/")))
        else:q=root_stack.from_y(low.parse_y(s))
        y=q.y()
        if root_stack.from_y(y)!=q or not wy.standard(y):
            raise Inconsistent("Y 端未通过标准性及反读")
        seq="/".join(",".join(map(str,u)) for u in q.rows)
        order=structural(q,y,compact)
        if compact:b=stack_text(q.rows)
        else:
            t=q.bt()
            if root_stack.from_bt(t)!=q or not bt_standard(t):
                raise Inconsistent("BT 端未通过标准性及反读")
            b=low.show_bt(t)
        result=_structure_result(op,b,low.show_y(y),order,rows=q.rows)
        if op=="unstack":result["result"]=seq+"  "+result["result"]
        return done(result)
    if op=="walk":
        path=levels(s)
        if not path:raise ValueError("需要从 M 出发的支号串")
        state=root_release.start(path[0])
        history=[state.status]
        for i in path[1:]:
            if state.status=="interval":raise ValueError("该处只有相邻支之间的代表，不能把它当成一次真步")
            if state.status=="terminal":raise ValueError("该路径已到本算法的终止面")
            state=state.check(i)
            history.append(state.status)
        y=state.y()
        z=state.bt()
        if root_release.to_bt(y)!=z or root_release.to_y(z)!=y:raise Inconsistent("支项没有通过回读和高位分界")
        b=low.show_bt(z)
        return _structure_result(op,b,low.show_y(y),ca.compare(y,z),path=path,states=history)
    if op=="root":
        path=levels(s)
        if not path:raise ValueError("输入 M 的首支号和可选的后续支号")
        q=root.start(path[0],path[1:])
        y=q.y()
        if root.from_y(y)!=q or not wy.standard(y):
            raise Inconsistent("根部 Y 标准性或逆读不合")
        order=structural(q,y,compact)
        if compact:b=root_text(q)
        else:
            z=q.bt()
            if root.from_bt(z)!=q or not bt_standard(z):
                raise Inconsistent("根部 BT 标准性或逆读不合")
            b=low.show_bt(z)
        return done(_structure_result(op,b,low.show_y(y),order,path=path,relative_y=low.show_y(q.raw())))
    bt=op=="locate-bt"
    t=(low.parse_bt if bt else low.parse_y)(s)
    if not t:return {"mode":op,"status":"空项","result":"∅","exact":True}
    return done(_locate(bt,t,compact))
