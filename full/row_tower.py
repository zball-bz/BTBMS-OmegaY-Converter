"""同一根上更高的行及相邻标记的实验候选。见 row_tower.md。"""
from __future__ import annotations

from functools import lru_cache

from low import bridge as old, plain_y
from low.native_bt import bt_step, parse_bt, reachable
from low.static_norm import normalize

from . import weak_y as wy

B0 = old.BT_MAX
Y0 = old.Y_MAX
BT_TOP = old.BT_OMEGA + parse_bt("(1^(3))")
Y_TOP = old.Y_Z + (9,)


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


def _uniform(out,header):
    """只统一虚拟根之间的强度，另保留更高的保留列。"""
    if header>2:
        for p in range(2,header,2):
            out[p]=((p-2,_reserve(header+1)),)
    return normalize(tuple(out), verify=True)


def _roots(atoms,header):
    roots=[]
    for p,_ in atoms:
        roots.append(tuple(a if a<header or len(roots[a])==r else roots[a][r] for r,a in enumerate(p)))
    return roots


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


def _shelf(scope):
    """按实际根、二行临时名、三行临时名的顺序补入虚拟前缀。"""
    root=_grade(scope)
    return scope+(root,(root[0]+1,(),0),(root[0]+2,(),0))


def _inflate(f,i,p,base,r0):
    """高于当前入口的纯重根按行数补成相邻的标记链。"""
    # r0 是本次直接使用的最小宽度，x 为插入第一根的绝对列号。
    if i<len(f) and len(f[i])>r0 and all(slot==(p,()) for slot in f[i]):
        x=i+base
        arity=len(f[i])
        offset=2*(arity-r0)
        def role(d):return x+2*(d-r0) if d>=r0 else p
        # 同族新根给自己的行数，片内实父给严格大的值，离开此片时取零。
        def local(k):
            if k>=len(f) or not f[k]:return 0
            cell=f[k]
            if cell[0][0]>=x:return arity+1
            if all(slot==(p,()) for slot in cell):return len(cell)
            return 0
        def shifted(T,limit,next_row,final):
            result=[]
            for a,c in enumerate(T):
                row=[]
                for k,(r,h) in enumerate(c):
                    last=final and a+1==len(T) and k+1==len(c)
                    if r>=x:v=r+offset
                    elif r==p and limit>r0:
                        # 跨到较低的同根区域时，只撤回真正的末笔。
                        target=limit if not last else min(limit,max(k+1,next_row,r0))
                        v=role(target-1)
                    else:v=r
                    row.append((v,shifted(h,limit,next_row,last)))
                result.append(tuple(row))
            return tuple(result)
        prefix=[]
        for d in range(r0,arity):
            t=role(d)
            prefix.extend([((role(d-1),()),)*d, ((t,(((t+1,()),(t,())),)),)])
        z=i
        limit=arity
        while local(z)>r0:
            limit=min(limit,local(z))
            prefix.extend(shifted(f[z:z+1],limit,local(z+1),True))
            z+=1
        f2=f[:i]+tuple(prefix)+shifted(f[z:],0,0,True)
        return f2,offset
    return f,0


def _bt_count(f,i,p,base=0,scope=()):
    """同一根上相邻的所有三裸合成一张相对高度表。"""
    f2,offset=_inflate(f,i,p,base,3)
    if offset:
        value,j=_bt_count(f2,i,p,base,scope)
        return value,j-offset
    root=((p,()),)*3
    if i==len(f) or f[i]!=root:return (),i
    q=i+base
    j=i+1
    while j<len(f) and f[j] and (f[j]==root or f[j][0][0]>=q):j+=1
    names=_shelf(scope)
    owner=2*len(names)
    A=2*len(scope)
    first=j
    while first>i and f[first-1]==root:first-=1
    # 最后一次二行付款后若只余空三裸，首份只解除末名改回。
    close=j
    if first<j and first>i:
        t=f[first-1]
        while t[-1][1]:t=t[-1][1][-1]
        if len(t)==2 and t[-1][0]==p:close=j-1
    # x 和其所有后裔仍是实点，原来使用 x 的两笔仍指向 x。
    def shift(T,final):
        result=[]
        for a,c in enumerate(T):
            if c==root:
                result.append(((owner,()),(A+4,()),(A+4,())))
                continue
            tri=len(c)==3 and c[1:]==((p,()),(p,()))
            row=[]
            for k,(r,h) in enumerate(c):
                last=final and a+1==len(T) and k+1==len(c)
                if r==p:

                    if k not in (1,2) or h:raise ValueError(("越级父",p,k,c))
                    z=A+(4 if tri or k==2 else 0 if last else 2)
                elif r>=q:z=owner+1+r-q
                elif 0<=r<A and r%2==0:z=r
                else:raise ValueError(("未收录旧名",r,p,q))
                row.append((z,shift(h,last)))
            result.append(tuple(row))
        return tuple(result)
    shifted=shift(f[i:close],close==j)
    return (_bt_height(shifted,owner,names),),j


def _y_count(g,i,p,scope=()):
    """Y 版在相对高度首列另为虚拟宿主保留一位。"""
    root=((p,)*3,False)
    if i==len(g) or g[i]!=root:return (),i
    j=i+1
    while j<len(g) and g[j][0] and (g[j]==root or g[j][0][0]>=i):j+=1
    names=_shelf(scope)
    owner=2*len(names)+1
    A=2*len(scope)+1
    first=j
    while first>i and g[first-1]==root:first-=1
    # 最后一次二行付款后若只余空三裸，首份只解除末名改回。
    close=j
    if first<j and first>i:
        ps,tag=g[first-1]
        if len(ps)==2 and ps[-1]==p and not tag:close=j-1
    supported=list(_y_header(len(names)+1))
    for a,(ps,tag) in enumerate(g[i:close],i):
        if (ps,tag)==root:
            supported.append(((owner,A+4,A+4),False))
            continue
        tri=len(ps)==3 and ps[1:]==(p,p) and not tag
        row=[]
        for k,r in enumerate(ps):
            last=a+1==j and k+1==len(ps) and not tag
            if r==p:

                if k not in (1,2):raise ValueError(("Y越级父",p,k,ps))
                z=A+(4 if tri or k==2 else 0 if last else 2)
            elif r>=i:z=owner+2+r-i
            elif 0<r<A and r%2:z=r
            else:raise ValueError(("Y未收录旧名",r,p,i))
            row.append(z)
        supported.append((tuple(row),tag))
    return (_height(names,_y_key(tuple(supported),names,True)),),j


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
    # 首高以前还有第三行或第二父接正幂，保留整个首列。
    if len(table[w])>=2 and table[w][0] == (w-2, ()) and table[w][1][0]==w-4 and (len(table[w])>2 or table[w][1][1]):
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
    positions = {i:i for i in range(len(header))}
    guards = {}
    i = len(header)
    # 宽入口的整个后段已放入本名价格；只有普通入口另读三裸。
    if depth and not inner and len(scope[-1])==3:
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
            if not (h and len(h[0]) >= 2 and h[0][0] == (z, ())):
                row.append((positions[p], _label(_bt_key(h, base=z+1))))
                continue

            q = h[0][1][0]
            if not base <= q <= p:
                raise ValueError("外名不在本层可用的根上")
            source = forest[p-base]
            own = q == p and len(source) >= 2 and all(not v for _, v in source)
            if own:
                q = source[1][0]
            if depth and q>=2*depth and q not in guards and q!=p:
                links=[]
                top=q
                while top >= 2*depth:
                    links.append(top)
                    cc=forest[top-base]
                    if cc and cc[0][1]:
                        top=cc[0][0]
                    else:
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
                    sub=parents+(_grade(parents)+((2,)if len(source)>2 else ()),)
                    local=_header(len(sub))+shifted(forest[p-base+2:j],p)
                    if len(source)>2:local,_=_inflate(local,2*len(sub),2*len(sub)-2,0,len(source)+1)
                    index=_bt_key(local,sub)
                    value=_mark(sub,index) if len(source)==2 else (sub[-1],((),_canon(index,sub)),0)
                else:
                    value=_bt_height(shifted(h,z),2*len(parents),parents)
            elif 0 <= q < 2*depth and q%2 == 0:
                # 当前已保留的外名，或下一根的本名标记。
                level = q//2 + 1
                if own:
                    if p+1 != z or len(h) != 1 or len(column) != 1:
                        raise ValueError("本名记号须紧接宿主且独占一列")
                    parent_scope=scope[:level]
                    guards[p] = parent_scope+(_grade(parent_scope)+((2,)if len(source)>2 else ()),)
                    if len(source)==2:
                        count,j = _bt_count(forest,j,p,base,parent_scope)
                        value=_constant(_grade(parent_scope),count)
                    else:
                        while j<len(forest) and forest[j] and forest[j][0][0]>=p:j+=1
                        sub=guards[p]
                        local=_header(len(sub))+_bt_wrap(forest[p-base+2:j],p,level)
                        local,_=_inflate(local,2*len(sub),2*len(sub)-2,0,len(source)+1)
                        entry=_bt_key(local,sub)
                        value=(sub[-1],((),_canon(entry,sub)),0)
                else:
                    value = _bt_height(h, z, scope[:level])
            elif q == p:
                if len(h) != 1 or len(column) != 1:
                    raise ValueError("首枚孤立记号不完整")
                count, j = _bt_count(forest,j,p,base)
                value = _constant(ZERO, count)
                guards[q] = (ZERO,)
            else:
                if row or p+1 != z:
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

    return _uniform(out,len(header))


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
    guards = {}
    atoms = []
    names = {}
    i = 0
    while i < len(g):
        # 在相对表开头复原与 BT 同一枚合成首段。
        if depth and not inner and len(scope[-1])==3 and i == 2*depth+1:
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
                own = q == anchor and len(g[anchor][0]) >= 2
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
                        sub=parents+(_grade(parents)+((2,)if len(g[anchor][0])>2 else ()),)
                        part=list(_y_header(len(sub)))
                        def subst(r):
                            if r<2*depth+1:return r
                            if r in aliases:return aliases[r]
                            if r==anchor:return 2*len(parents)+1
                            if r>=anchor+4:return r-anchor+2*len(parents)-1
                            raise ValueError(("Y遗失早名",r,q,anchor))
                        for ps,high in g[anchor+4:j]:
                            part.append((tuple(subst(r) for r in ps),high))
                        index=_y_key(tuple(part),sub)
                        exponent=_mark(sub,index) if len(g[anchor][0])==2 else (sub[-1],((),_canon(index,sub)),0)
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
                        guards[anchor] = parent_scope+(_grade(parent_scope)+((2,)if len(g[anchor][0])>2 else ()),)
                        j+=2
                        if len(g[anchor][0])==2:
                            count,j = _y_count(g,j,anchor,parent_scope)
                            exponent = _constant(_grade(parent_scope), count)
                        else:
                            while j<len(g) and g[j][0] and g[j][0][0]>=anchor:j+=1
                            sub=guards[anchor]
                            index=_y_local(g,anchor,sub,j)
                            exponent=(sub[-1],((),_canon(index,sub)),0)
                    else:
                        supported = list(_y_header(level+1))
                        while paired(j):
                            j = _group(supported, g, j, level)
                elif q == anchor:
                    count,j = _y_count(g,j+2,q)
                    exponent = _constant(ZERO, count)
                    guards[q] = (ZERO,)
                else:
                    if i != anchor+1:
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
    roots = _roots(atoms,2*(depth+inner)+1 if depth else 0)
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
    return _uniform(out,2*(depth+inner))



@lru_cache(maxsize=4096)
def y_key(y):
    return _y_key(old.plain_y.encode(y))


@lru_cache(maxsize=8192)
def _y_step(y, n):
    return wy.step(y, n, check=False)


@lru_cache(maxsize=8192)
def _bt_step(b, n):
    return bt_step(b, n)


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
    return old._locate(BT_TOP, key, _bt_step, _bt_key)


def from_BT(b, *, check=True):
    if b <= B0:
        return old.from_BT(b, check=check)
    if b > BT_TOP or check and not reachable(BT_TOP, b):
        raise ValueError("需要闭段以内的标准 BT 项")
    if b == BT_TOP:
        return Y_TOP
    return old._locate(Y_TOP, _bt_key(b), _y_step, y_key)


def replay(count=8):
    """高行端点的原生夹逼。"""
    for n in range(count):
        y = wy.step(Y_TOP, n)
        b = to_BT(y, fast=False)
        lo = bt_step(BT_TOP, n+1)
        hi = bt_step(BT_TOP, n+2)
        if not lo < b < hi or from_BT(b) != y:
            raise AssertionError(("首支夹逼", n))
        if n:
            z = y[:-3]
            if to_BT(z, fast=False) != lo or from_BT(lo) != z:
                raise AssertionError(("去最后标记", n))
    print(f"核对 {count} 组夹逼支以及去掉最后标记的逆向定位")


if __name__ == "__main__":
    replay()
