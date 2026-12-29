"""三裸整对后保留第三行的实验读法，未证明。见 third_stack.md。"""
from __future__ import annotations

from functools import lru_cache

from low import bridge as old, plain_y
from low.native_bt import bt_step, parse_bt, reachable
from low.static_norm import normalize

from . import weak_y as wy

B0 = old.BT_MAX
Y0 = old.Y_MAX
BT_TOP = old.BT_OMEGA + parse_bt("(1,1,1)(3,3,3)")
Y_TOP = old.Y_Z + (8,15)


def _reserve(i):
    # 所有真实高度低于这串哨兵；较早的哨兵较高。
    return ((float("inf"), -i),)


@lru_cache(maxsize=128)
def _header(count):
    out = []
    for k in range(count):
        p = 2*k
        out.append(((p-2, ()), (p-2, ())) if k else ())
        out.append(((p, _reserve(k)),))
    return tuple(out)


ZERO = (0, (), 0)


def _succ(k):
    return k[0], k[1], k[2]+1


def _grade(scope):
    return _succ(scope[-1]) if scope else ZERO


def _horizon(grade, d):
    a = list(grade[1])
    while a and a[-1][0]<d:
        a.pop()
    n = a.pop()[1] if a and a[-1][0]==d else 0
    a.append((d,n+1))
    return grade[0], tuple(a),0


def _stack(scope, d, next_d):
    here = _grade(scope)
    full = _horizon(here,d)
    if next_d is not None and next_d>d:
        raise ValueError("回款级别增加")
    return scope+((here,full) if next_d is None else (full,))


def _sup(scope, close):
    here = _grade(scope)
    full = (here[0]+1, (), 0)
    return scope+((here,full) if close else (full,))


def _canon(table, scope, inner=False):
    first = 2*len(scope)
    start = first+2*inner
    def convert(p):
        if p<first and p%2==0:
            return 0,scope[p//2]
        if inner and p==first:
            return 1,0
        if p>=start:
            return 2,p-start
        raise ValueError("保留列被引用")

    return tuple(tuple((convert(p),h) for p,h in c) for c in table[start:])


def _constant(level, count):
    return level, (count, ()), 0


def _mark(scope, index):
    k=2*len(scope)
    level=scope[-1]
    if len(index)==k:
        return _constant(level, ())
    p=k-2
    if len(index)<=k+1 or index[k]!=((p,()),(p,())) or not index[k+1]:
        return level,((),_canon(index,scope)),0
    lead=index[k+1][0][1]
    count=lead[1][0] if lead and lead[0]==_succ(level) and lead[1] else ()
    if count and index[k+1:]==(((k,_constant(_succ(level),count)),),):
        return _constant(level,count)
    return level,(count,_canon(index,scope)),0


def _push(power, h):
    if power and power[-1] < h:
        raise ValueError("三裸尾的子树秩升高")
    power.append(h)


def _signature(groups,remove):
    """上一位末次付款尚待升名时，第一枚空的下一位只完成这次升名。"""
    if remove and not groups[()][0]:
        groups[()].pop(0)
        if not groups[()]:groups.pop(())
    return tuple((d,tuple(groups[d])) for d in sorted(groups,reverse=True))


def _shelf(scope):
    root=_grade(scope)
    return scope+(root,(root[0]+1,(),0),(root[0]+2,(),-2),(root[0]+3,(),-1))


def _bt_count(f,i,p,base=0,scope=()):
    root=((p,()),)*3
    def digit(pos,inner=False):
        if not inner and (pos>=len(f) or f[pos]!=root):
            return None,pos
        x=pos+base
        if not inner and pos+1<len(f) and f[pos+1][:2]==((x,()),(x,())):
            names=_shelf(scope)
            ny=2*len(names)
            end=pos+1
            while end<len(f) and f[end] and f[end][0][0]>=x:end+=1
            def shift(F,tail=True):
                out=[]
                for q,c in enumerate(F):
                    row=[]
                    tri=len(c)==3 and c[1:]==((p,()),(p,()))
                    for k,(r,h) in enumerate(c):

                        last=tail and q+1==len(F) and k+1==len(c)
                        if r==p:
                            z=2*len(scope)+(4 if tri or k>=2 or not last else 0)
                        elif r==x:
                            z=ny if k==0 else ny-2
                        elif r>x:z=ny+r-x
                        elif r<2*len(scope) and r%2==0:z=r
                        else:raise ValueError(("索引非法",r,x,p))
                        row.append((z,shift(h,last)))
                    out.append(tuple(row))
                return tuple(out)
            block=shift(f[pos+1:end], end==len(f) or f[end]!=root)
            return ((1,_bt_height(block,ny,names)),),end
        cell=((pos+base,()),(p,()),(p,()))
        a=pos+1
        terms=[]
        while a<len(f) and f[a]==cell:
            y=a+base
            sub,a=digit(a,True)
            b=a
            while a<len(f) and f[a] and f[a][0][0]>=y:
                a+=1
            if a>b and f[b][0]==(y,()) and len(f[b])>1:
                last_y = a==len(f) or not f[a] or f[a][0][0]<p or f[a][0][0]==p and f[a]!=root
                names=_sup(scope,last_y)
                ny=2*len(names)
                def move(T,final=True):
                    result=[]
                    for j,c in enumerate(T):
                        row=[]
                        for k,(r,u) in enumerate(c):
                            last=final and j+1==len(T) and k+1==len(c)
                            if r==p:
                                z=2*(len(scope) if last else len(names)-1)
                            elif r==y:
                                z=ny
                            elif r>=b+base:
                                z=r-b-base+ny+1
                            elif r%2==0 and r<2*len(scope):
                                z=r
                            else:raise ValueError(("回款根使用其他外名",r,y,p))
                            row.append((z,move(u,last)))
                        result.append(tuple(row))
                    return tuple(result)
                moved=move(f[b:a])
                h = _bt_height(moved,ny,names[:moved[0][1][0]//2+1])
            else:
                block=tuple(((b+base-1,()),) if c==((y,()),) else c for c in f[b:a])
                h = _label(_bt_key(block,base=b+base))
            _push(terms,(0,sub,h))
        return tuple(terms),a

    groups={}
    remove=False
    d,a=digit(i)
    while d is not None:
        x=i+base
        j=a
        while j<len(f) and f[j] and f[j][0][0]>=x:
            j += 1
        following,next_start=digit(j)
        order=_stack(scope,d,following)
        if j>i+1 and following==() and d:
            t=f[j-1]
            while t[-1][1]:t=t[-1][1][-1]
            if t[-1][0]==p and len(t)==2:remove=True
        if j>a and f[a][0]==(x,()) and len(f[a])>1:
            new_x=2*len(order)
            def shift(v,tail=True):
                out=[]
                for ir,c in enumerate(v):
                    col=[]
                    for ic,(r,u) in enumerate(c):
                        last=tail and ir==len(v)-1 and ic==len(c)-1
                        if r==p:
                            z=2*(len(scope) if last else len(order)-1)
                        elif r==x:
                            z=new_x
                        elif r>=a+base:
                            z=new_x+1+r-a-base
                        elif 0<=r<2*len(scope) and r%2==0:
                            z=r
                        else:
                            raise ValueError(("外部父不合格",r,x,p,a,base))
                        col.append((z,shift(u,last)))
                    out.append(tuple(col))
                return tuple(out)
            item=shift(f[a:j])
            h=_bt_height(item,new_x,order[:item[0][1][0]//2+1])
        else:
            part=tuple(((a+base-1,()),) if c==((x,()),) else c for c in f[a:j])
            h=_label(_bt_key(part,base=a+base))
        _push(groups.setdefault(d,[]),h)
        i,d,a=j,following,next_start
    return _signature(groups,remove),i


def _y_count(g,i,p,scope=()):
    root=((p,)*3,False)
    def digit(pos,inner=False):
        if not inner and (pos>=len(g) or g[pos]!=root):
            return None,pos
        if not inner and pos+1<len(g) and g[pos+1][0][:2]==(pos,pos) and not g[pos+1][1]:
            names=_shelf(scope)
            ny=2*len(names)+1
            end=pos+1
            while end<len(g) and g[end][0] and g[end][0][0]>=pos:end+=1
            part=list(_y_header(len(names)+1))
            for q,(c,tag) in enumerate(g[pos+1:end],pos+1):
                row=[]
                tri=len(c)==3 and c[1:]==(p,p)
                for k,r in enumerate(c):

                    last=q+1==end and k+1==len(c) and not tag and (end==len(g) or g[end]!=root)
                    if r==p:
                        z=2*len(scope)+1+(4 if tri or k>=2 or not last else 0)
                    elif r==pos:
                        z=ny if k==0 else ny-2
                    elif r>pos:z=ny+1+r-pos
                    elif r<2*len(scope)+1 and r%2:z=r
                    else:raise ValueError(("索引非法",r,pos,p))
                    row.append(z)
                part.append((tuple(row),tag))
            return ((1,_height(names,_y_key(tuple(part),names,True))),),end
        cell=((pos,p,p),False)
        a=pos+1
        terms=[]
        while a<len(g) and g[a]==cell:
            y=a
            children,a=digit(a,True)
            b=a
            while a<len(g) and g[a][0] and g[a][0][0]>=y:
                a+=1
            if a>b and len(g[b][0])>1:
                last_y = a==len(g) or not g[a][0] or g[a][0][0]<p or g[a][0][0]==p and g[a]!=root
                names=_sup(scope,last_y)
                q=g[b][0][1]
                top=(len(scope) if a==b+1 else len(names)-1) if q==p else q//2
                part=list(_y_header(top+2))
                def map_r(r,last):
                    if r==p:return 2*(len(scope) if last else len(names)-1)+1
                    if r==y:return 2*top+3
                    if r>=b:return r-b+2*top+5
                    if r%2 and r<2*len(scope):return r
                    raise ValueError(("回款根有其他外名",r,y,p))
                for j,(ps,mark) in enumerate(g[b:a],b):
                    part.append((tuple(map_r(r,j+1==a and k+1==len(ps))for k,r in enumerate(ps)),mark))
                sub=names[:top+1]
                h = _height(sub,_y_key(tuple(part),sub,True))
            else:
                part=[((),False)]
                for ps,mark in g[b:a]:
                    if min(ps)<y or y in ps and ps!=(y,):
                        raise ValueError("回款根的森林出现其他外名")
                    part.append((tuple(0 if r==y else r-b+1 for r in ps),mark))
                h=_label(_y_key(tuple(part),detached=True))
            _push(terms,(0,children,h))
        return tuple(terms),a

    groups={}
    remove=False
    d,a=digit(i)
    while d is not None:
        j=a
        while j<len(g) and g[j][0] and g[j][0][0]>=i:
            j += 1
        following,next_start=digit(j)
        order=_stack(scope,d,following)
        if j>i+1 and following==() and d and len(g[j-1][0])==2 and g[j-1][0][-1]==p and not g[j-1][1]:
            remove=True
        if j>a and len(g[a][0])>1:
            q=g[a][0][1]
            top=(len(scope) if j==a+1 else len(order)-1) if q==p else q//2
            part=list(_y_header(top+2))
            def rename(r,last):
                if r==p:return 2*(len(scope) if last else len(order)-1)+1
                if r==i:return 2*top+3
                if r>=a:return r-a+2*top+5
                if r%2 and r<2*len(scope)+1:return r
                raise ValueError(("混合子树使用额外的外名",r,i,p))
            for m,(ps,mark) in enumerate(g[a:j],a):
                part.append((tuple(rename(r,m==j-1 and t+1==len(ps))for t,r in enumerate(ps)),mark))
            sub=order[:top+1]
            h=_height(sub,_y_key(tuple(part),sub,True))
        else:
            part=[((),False)]
            for ps,mark in g[a:j]:
                if min(ps)<a and ps!=(i,):
                    raise ValueError("三裸树中有外部名字")
                part.append((tuple(0 if r==i else r-a+1 for r in ps),mark))
            h=_label(_y_key(tuple(part),detached=True))
        _push(groups.setdefault(d,[]),h)
        i,d,a=j,following,next_start
    return _signature(groups,remove),i


def _label(table):
    if not table:
        return ()
    lead = table[1][0][1] if len(table) > 1 and table[1] else ()
    index = lead[1] if lead else ()
    if index and table == ((), ((0, (ZERO,index,0)),)):
        return (ZERO,index,0)
    return (ZERO, index, 1, table)


def _height(scope, table):
    level=len(scope)
    grade=_grade(scope)
    """首个强点以前的弱部已经在较低的层次表示。"""
    w = 2*level + 2
    if len(table[w])>2 and table[w][:2] == ((w-2, ()), (w-4, ())):
        return grade+(1,),(),1,_canon(table,scope,True)
    if table[w] != ((w-2, ()), (w-4, ())):
        raise ValueError("高度的第一行和旧名不匹配")
    index = ()
    if len(table) > w+1 and table[w+1][0][0] == w:
        lead = table[w+1][0][1]
        if lead and lead[0] == grade:
            index = lead[1]
    if index and table[w+1:] == (((w, (grade,index,0)),),):
        return (grade,index,0)
    return (grade, index, 1, _canon(table, scope, True))


def _bt_wrap(forest, root, level):
    """早根 0,2,...,2*level−2 不动，当前根重基到 2*level。"""
    def move_parent(p):
        if 0 <= p < 2*level and p%2 == 0:
            return p
        if p < root:
            raise ValueError("局部表中有无法重基的父")
        return p-root + 2*level

    def move(f):
        return tuple(tuple((move_parent(p), move(h)) for p, h in c)
                     for c in f)

    return move(forest)


def _bt_height(h, owner, scope):
    level=len(scope)
    # 在宿主和第一内列之间另空出一列给虚拟保留号。
    def rename(p):
        if 0 <= p < 2*level and p%2 == 0:
            return p
        if p < owner:
            raise ValueError("高度中有无法重基的父")
        return 2*level if p == owner else p-owner + 2*level+1

    def move(f):
        return tuple(tuple((rename(p), move(v)) for p, v in c) for c in f)

    wrapped = _header(level+1) + move(h)
    return _height(scope, _bt_key(wrapped, scope, True))


@lru_cache(maxsize=4096)
def _bt_key(forest, scope=(), inner=False, base=0):
    depth=len(scope)
    header = _header(depth + inner)
    out = list(header)
    for j,g in enumerate(scope):
        if g[-1]==-2 and j+1==depth and inner:
            out[2*j+2]=((2*j,()),)*3
        if g[-1]==-1:
            out[2*j]=((2*j-2,()),)*3
            if j+1<depth+inner: out[2*j+2]=((2*j,()),(2*j,()),(2*j-2,()))
    if inner:
        for q in sorted({c[2][0] for c in forest[len(header):] if len(c)==3 and c[2][0]%2==0 and c[2][0]<2*depth}):
            for k in range(q+2,2*depth+1,2):
                out[k]=((k-2,()),(k-2,()),(q,()))
    positions = {i:i for i in range(len(header))}
    guards = {}
    i = len(header)
    if depth and not inner:
        # 三裸尾在局部下标中等效于一个合成首段。
        p = i-2
        count, next_i = _bt_count(forest,i,p,base,scope[:-1])
        if count:
            out.extend([((p,()),(p,())), ((i,_constant(_grade(scope),count)),)])
            i = next_i
    while i < len(forest):
        z = i + base
        column = forest[i]
        positions[z] = len(out)
        j = i+1
        if base and column == ((base-1, ()),):
            out.append(())
            i = j
            continue

        row = []
        for p, h in column:
            if p < base:
                raise ValueError("本层有无法解析的外引用")
            if not (h and len(h[0]) >= 2 and h[0][0] == (z, ()) and all(not b for a,b in h[0])):
                row.append((positions[p], _label(_bt_key(h, base=z+1))))
                continue

            q = h[0][1][0]
            if not base <= q <= p:
                raise ValueError("外名不在本层可用的根上")
            source = forest[p-base]
            own = q == p and len(source) == 2 and all(not v for _, v in source)
            if own:
                q = source[1][0]
            if depth and q>=2*depth and q not in guards and q!=p:
                links=[]
                top=q
                while top >= 2*depth:
                    links.append(top)
                    cc=forest[top-base]
                    if len(cc)<2:raise ValueError(("旧点没有第二行",top,q,p))
                    top=cc[1][0]
                parents=scope[:top//2+1]
                aliases={}
                for a in reversed(links):
                    aliases[a]=2*len(parents)
                    parents+=(_grade(parents),)
                def subst(r,owner):
                    if r<2*depth:return r
                    if r in aliases:return aliases[r]
                    if r>=owner:return r-owner+2*len(parents)
                    raise ValueError(("遗失早名",r,q,p))
                def shifted(T,owner):
                    return tuple(tuple((subst(r,owner),shifted(h,owner)) for r,h in c)for c in T)
                if own:
                    while j<len(forest) and forest[j] and forest[j][0][0]>=p:j+=1
                    sub=parents+(_grade(parents),)
                    local=_header(len(sub))+shifted(forest[p-base+2:j],p)
                    index=_bt_key(local,sub)
                    value=_mark(sub,index)
                else:
                    value=_bt_height(shifted(h,z),2*len(parents),parents)
            elif 0 <= q < 2*depth and q%2 == 0:
                # 当前已保留的外名，或下一根的本名标记。
                level = q//2 + 1
                if own:
                    if p+1 != z or len(h) != 1 or len(column) != 1:
                        raise ValueError("本名记号须紧接宿主且独占一列")
                    parent_scope=scope[:level]
                    guards[p] = parent_scope+(_grade(parent_scope),)
                    count, j = _bt_count(forest,j,p,base,parent_scope)
                    value = _constant(_grade(parent_scope), count)
                else:
                    value = _bt_height(h, z, scope[:level])
            elif q == p:
                if len(h) != 1 or len(column) != 1:
                    raise ValueError("首枚孤立记号不完整")
                count, j = _bt_count(forest,j,p,base)
                value = _constant(ZERO, count)
                guards[q] = (ZERO,)
            else:
                if row or p+1 != z or source != ((q, ()), (q, ())):
                    raise ValueError("外部完整段必须从双裸列开始")
                blank = q not in guards
                if blank:
                    src=forest[q-base]
                    if len(src)<2: raise ValueError(("缺少早根",q,p,src))
                    top=src[1][0]
                    while top>=2*depth:
                        top=forest[top-base][1][0]
                    parents=scope[:top//2+1]
                    sub=parents+(_grade(parents),)
                else:
                    sub=guards[q]
                level=len(sub)-1
                while j < len(forest) and forest[j] and forest[j][0][0] >= p:
                    j += 1
                if blank:
                    def bump(T):
                        return tuple(tuple((r+(r>q),bump(h)) for r,h in c) for c in T)
                    tail = _bt_wrap(bump(forest[q-base+1:j]),q,level)
                else:
                    tail = _bt_wrap(forest[q-base+2:j], q, level)
                local = _header(level+1) + tail
                index = _bt_key(local, sub)
                row.append((positions[p], _mark(sub, index)))
                break
            row.append((positions[p], value))
        out.append(tuple(row))
        i = j

    return normalize(tuple(out), verify=True)


@lru_cache(maxsize=128)
def _y_header(count):
    out = [((), False)]
    for k in range(count):
        p = 2*k + 1
        out.append(((p-2, p-2) if k else (0,), False))
        out.append(((p,) * (3 if k else 2), False))
    return tuple(out)


def _y_local(g, root, scope, end):
    level=len(scope)-1
    def rename(p):
        if 1 <= p < 2*level+1 and p%2:
            return p
        if p == root:
            return 2*level+1
        if p < root+4:
            raise ValueError("段内提前使用父")
        return p-root+2*level-1

    part = list(_y_header(level+1))
    for parents, high in g[root+4:end]:
        part.append((tuple(rename(p) for p in parents), high))
    return _y_key(tuple(part), scope)


def _group(target, g, j, level):
    first = j
    names = {k:k for k in range(1,2*level,2)}
    names[first] = len(target)
    q = g[j+1][0][1]
    if q not in names:
        raise ValueError("同一高度中出现了更晚的外名")
    target.append(((2*level+1,)+tuple(names[u]for u in g[j+1][0][1:]), False))
    j += 1
    if j + 1 == len(g) or not g[j+1][0] or g[j+1][0][0] < j:
        j += 1
    while j < len(g) and g[j][0] and g[j][0][0] >= first:
        parents, tag = g[j]
        names[j] = len(target)
        target.append((tuple(names[a] for a in parents), tag))
        j += 1
    return j


def _y_height(supported, ordinary, scope):
    level=len(scope)
    table = list(_y_key(tuple(supported), scope, True))
    start = len(table)
    for c in ordinary:
        if not c:
            table.append(((2*level, ()),))
        else:
            table.append(tuple((p+start, h) for p, h in c))
    return _height(scope, normalize(tuple(table), verify=True))


def _pack_y(g, scope=(), inner=False):
    depth=len(scope)
    g=list(g)
    for j,nm in enumerate(scope):
        if nm[-1]==-2 and j+1==depth and inner:
            g[2*j+3]=((2*j+1,)*3,False)
            g[2*j+4]=((2*j+3,)*4,False)
        if nm[-1]==-1:
            g[2*j+1]=((2*j-1,)*3,False)
            g[2*j+2]=((2*j+1,)*4,False)
            if j+1<depth+inner:
                g[2*j+3]=((2*j+1,2*j+1,2*j-1),False)
                g[2*j+4]=((2*j+3,)*4,False)
    first=2*depth+3
    if inner:
        for q in sorted({c[2] for c,main in g[first:] if not main and len(c)==3 and c[2]%2 and c[2]<2*depth+1}):
            for k in range(q+2,2*depth+2,2):
                g[k]=((k-2,k-2,q),False)
                g[k+1]=((k,)*4,False)
    guards = {}
    atoms = []
    names = {}
    i = 0
    while i < len(g):
        # 在相对表开头复原与 BT 同一枚合成首段。
        if depth and not inner and i == 2*depth+1:
            q = i-2
            count,next_i = _y_count(g,i,q,scope[:-1])
            if count:
                atoms.extend([((q,q),None), ((i,i,i),_constant(_grade(scope),count))])
                i = next_i
                continue
        p, tag = g[i]
        names[i] = len(atoms)
        j = i+1
        exponent = None
        if 0 < i <= 2*(depth+inner) and i%2 == 0:
            exponent = _reserve(i//2-1)
        elif tag:
            anchor = p[0]
            if any(a != anchor for a in p):
                raise ValueError("无所属主列的副列")

            def paired(k):
                return (
                    k+1 < len(g)
                    and len(p) >= 2
                    and g[k] == ((i,) + p[1:], True)
                    and not g[k+1][1]
                    and len(g[k+1][0]) >= 2
                    and g[k+1][0][0] == k
                )

            supported = None
            if paired(j):
                q = g[j+1][0][1]
                own = q == anchor and len(g[anchor][0]) == 2
                if own:
                    q = g[anchor][0][1]
                if depth and q>=2*depth+1 and q not in guards and q!=anchor:
                    links=[]
                    top=q
                    while top>=2*depth+1:
                        links.append(top)
                        cc=g[top][0]
                        if len(cc)<2:raise ValueError(("Y旧点没有第二行",q,top,anchor))
                        top=cc[1]
                    parents=scope[:top//2+1]
                    aliases={}
                    for aa in reversed(links):
                        aliases[aa]=2*len(parents)+1
                        parents+=(_grade(parents),)
                    if own:
                        j+=2
                        while j<len(g) and g[j][0] and g[j][0][0]>=anchor:j+=1
                        sub=parents+(_grade(parents),)
                        part=list(_y_header(len(sub)))
                        def subst(r):
                            if r<2*depth+1:return r
                            if r in aliases:return aliases[r]
                            if r==anchor:return 2*len(parents)+1
                            if r>=anchor+4:return r-anchor+2*len(parents)-1
                            raise ValueError(("Y遗失早名",r,q,anchor))
                        for ps,high in g[anchor+4:j]:
                            part.append((tuple(subst(r) for r in ps),high))
                        exponent=_mark(sub,_y_key(tuple(part),sub))
                    else:
                        level=len(parents)
                        sub=parents
                        supported=list(_y_header(level+1))
                        rem={}
                        while paired(j):
                            first=j
                            rem[j]=len(supported)
                            def rename(r):
                                if r<2*depth+1:return r
                                if r in aliases:return aliases[r]
                                return rem[r]
                            supported.append(((2*level+1,)+tuple(rename(r)for r in g[j+1][0][1:]),False))
                            j+=1
                            if j+1==len(g) or not g[j+1][0] or g[j+1][0][0]<j:j+=1
                            while j<len(g) and g[j][0] and g[j][0][0]>=first:
                                ps,high=g[j]
                                rem[j]=len(supported)
                                supported.append((tuple(rename(r) for r in ps),high))
                                j+=1
                elif 1 <= q < 2*depth+1 and q%2:
                    sub=scope[:(q+1)//2]
                    level = (q+1)//2
                    if own:
                        if i != anchor+1:
                            raise ValueError("本标记须紧接两行宿主")
                        parent_scope=scope[:level]
                        count,j = _y_count(g,j+2,anchor,parent_scope)
                        exponent = _constant(_grade(parent_scope), count)
                        guards[anchor] = parent_scope+(_grade(parent_scope),)
                    else:
                        supported = list(_y_header(level+1))
                        while paired(j):
                            j = _group(supported, g, j, level)
                elif q == anchor:
                    count,j = _y_count(g,j+2,q)
                    exponent = _constant(ZERO, count)
                    guards[q] = (ZERO,)
                else:
                    if i != anchor+1 or g[anchor] != ((q,q), False):
                        raise ValueError("带外名的副列和最初的段首不匹配")
                    j += 2
                    while j < len(g) and g[j][0] and g[j][0][0] >= anchor:
                        j += 1
                    if q not in guards:
                        src=g[q][0]
                        if len(src)<2:raise ValueError(("Y缺少早根",q,anchor,src))
                        top=src[1]
                        while top>=2*depth+1:
                            top=g[top][0][1]
                        parents=scope[:top//2+1]
                        sub=parents+(_grade(parents),)
                        tail=tuple((tuple(r+3 if r>q else r for r in ps),high) for ps,high in g[q+1:j])
                        fake=tuple(g[:q+1])+(((),False),)*3+tail
                        exponent=_mark(sub,_y_local(fake,q,sub,j+3))
                    else:
                        sub=guards[q]
                        exponent = _mark(sub, _y_local(g, q, sub, j))
            if exponent is None:
                private = []
                while (j < len(g) and g[j][1] and
                       g[j][0][0] == i and g[j][0][-1] == anchor):
                    k = j+1
                    while k < len(g) and g[k][0] and g[k][0][0] >= j:
                        k += 1
                    delta = len(private)-j
                    private.append(((), False))
                    for t, high in g[j+1:k]:
                        if any(a < j for a in t):
                            raise ValueError("副列的子树越出本段")
                        private.append((tuple(a+delta for a in t), high))
                    j = k
                if supported is None and not any(t for t, _ in private):
                    private.append(((), False))
                ordinary = _y_key(tuple(private))
                exponent = (_y_height(supported, ordinary, sub)
                            if supported is not None else _label(ordinary))
        atoms.append((tuple(names[a] for a in p), exponent))
        i = j
    return tuple(atoms)

@lru_cache(maxsize=2048)
def _y_key(g, scope=(), inner=False, detached=False):
    depth=len(scope)
    atoms = _pack_y(g, scope, inner)
    roots = plain_y.row_roots(atoms)
    count = len(atoms)
    # end[i] 为底树子树右端，第一个不再经过 i 的列。
    end = [i + 1 for i in range(count)]
    for j in reversed(range(count)):
        p, _ = atoms[j]
        if p:
            end[p[0]] = max(end[p[0]], end[j])
    heads = {}
    omitted = set()
    names = {}
    out = []
    for j, (p, h) in enumerate(atoms):
        if h is not None:
            heads[p[0]] = j
        if j in omitted:
            continue
        names[j] = len(out)
        col = []
        for r, (u, q) in enumerate(zip(p, roots[j])):
            a = heads.get(q)
            e = ()
            if a is not None and j < end[a]:
                if r + 1 < len(p) or h is not None or j + 1 < end[a]:
                    e = atoms[a][1]
                elif (
                    j + 1 < count
                    and atoms[j + 1][1] is not None
                    and atoms[j + 1][0][0] == q
                ):
                    # 跨入下一主分支时，用下一主列的宽度。
                    e = atoms[j + 1][1]
                    if end[j + 1] == j + 2:
                        omitted.add(j + 1)
            parent = names[u]
            while col and col[-1][0] == parent and col[-1][1] < e:
                col.pop()
            col.append((parent, e))
        out.append(tuple(col))

    if depth or detached:
        # 上一步保留的虚拟根只服务于读行名，静态表内不再保留。
        out = [
            () if c == ((0, ()),) else tuple((p - 1, h) for p, h in c) for c in out[1:]
        ]
    return normalize(tuple(out), verify=True)



@lru_cache(maxsize=4096)
def y_key(y):
    return _y_key(old.plain_y.encode(y))


def to_BT(y, *, check=True, fast=True):
    y = tuple(y)
    if y <= Y0:
        return old.to_BT(y, check=check)
    if y > Y_TOP or check and not wy.standard(y):
        raise ValueError("需要闭段以内的标准 Y 词")
    if y == Y_TOP:
        return BT_TOP
    key = y_key(y)
    if fast:
        try:
            from experimental.ladder import predict
            b = predict(y, check=True)
            if B0 < b < BT_TOP and _bt_key(b) == key:
                return b
        except (ImportError, ArithmeticError, ValueError, AssertionError, KeyError, IndexError, RecursionError):
            pass
    return old._locate(BT_TOP, key, bt_step, _bt_key)


def from_BT(b, *, check=True):
    if b <= B0:
        return old.from_BT(b, check=check)
    if b > BT_TOP or check and not reachable(BT_TOP, b):
        raise ValueError("需要闭段以内的标准 BT 项")
    if b == BT_TOP:
        return Y_TOP
    return old._locate(Y_TOP, _bt_key(b), lambda w, n: wy.step(w, n, check=False), y_key)


def replay(count=30):
    """从两棵真树分别取前驱，再核对无候选捷径的往返。"""
    from random import Random

    from full.embedding import bt_standard
    from low.native_bt import _prefix, _word

    if not wy.standard(Y_TOP) or not bt_standard(BT_TOP):
        raise AssertionError("端点不标准")
    for n in range(8):
        a = _bt_key(bt_step(BT_TOP, n))
        b = y_key(wy.step(Y_TOP, n))
        if a != b:
            raise AssertionError(("对应", n))
    carried = parse_bt("(0)(1^(2,1))(1,1,1)(3,1,1)(3,1)(1,1,1)")
    first = from_BT(carried)
    if first != old.Y_Z+(8,12,11,8) or to_BT(first, fast=False)!=carried:
        raise AssertionError("两级交界上的首次升名不一致")
    if not _bt_key(bt_step(carried, 1)) < _bt_key(carried):
        raise AssertionError("首次升名的支未下降")
    random = Random(912244)
    pairs = set()
    for j in range(count):
        if j % 2:
            y = Y_TOP
            for _ in range(random.randrange(1, 6)):
                y = wy.step(y, random.choice((0, 1, 1, 2, 3)), check=False)
                if len(y) > 49:
                    y = y[:random.randrange(15, 48)]
                if y <= Y0:
                    break
            if y <= Y0:
                continue
            b = to_BT(y, fast=False)
            if from_BT(b) != y:
                raise AssertionError(("Y", y, b))
        else:
            b = BT_TOP
            for _ in range(random.randrange(1, 6)):
                b = bt_step(b, random.choice((0, 1, 1, 2, 3)))
                if sum(1 for _ in _word(b)) > 64:
                    b = _prefix(b, random.randrange(15, 63))
                if b <= B0:
                    break
            if b <= B0:
                continue
            y = from_BT(b)
            if to_BT(y, fast=False) != b:
                raise AssertionError(("BT", b, y))
        pairs.add((b, y))
    ordered = sorted(pairs)
    if any(u[1] >= v[1] for u, v in zip(ordered, ordered[1:])):
        raise AssertionError("顺序不一致")
    print(f"首八支的对应通过，另核对了 {len(pairs)} 个不同的点的两向定位及次序")


if __name__ == "__main__":
    replay()
