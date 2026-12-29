"""普通 BTBMS 严格低于 M 的分层表示。以一个自然数记附高开头的连续双宿主列。

尾部各层在空宿主之后从 x+1 开始重新编号，每个槽为 (p, (d, body))。
键按 Python 元组的字典序比较。全程保持零基。见 grades.md。
"""
from __future__ import annotations

from dataclasses import dataclass
from .embedding import LIMIT,bt_standard
from low.native_bt import bt_step
from low.static_norm import rise

BARE = (0, ())

def _delta(x):
    return ((x,()),(x,()))

def _fields(forest):
    for c in forest:
        for p,t in c:
            yield p
            yield from _fields(t)

def _check_body(x,d,tree):
    """在原号上检查连续双列后面的宿主、外名、已删除位置三项约束。"""
    if not tree:return
    first=tree[0]
    if not first or first[0]!=(x,()) or len(first)>1 and first[1][0]>=x:
        raise ValueError("首列不符合单裸宿主入口")
    early=first[1][0] if len(first)>1 else -1
    for p in _fields(tree):
        if x<p<=x+d:
            raise ValueError("后文引用了已经收起的双宿主位置")
        if early<p<x:
            raise ValueError("附高内还有比首个外名更晚的外名")
    for c in tree:
        if not c or c[0][0]<x:
            raise ValueError("高度中有空列或底父越过宿主")
        for k,(p,t) in enumerate(c):
            if p==x and (k or t) or x in _fields(t):
                raise ValueError("尾段在首裸以外碰到了宿主")

def encode(b,*,check=True):
    """从 M 的严格标准前驱取出全部次数，删去相应的物理列并重新编号。"""
    if check and not bt_standard(b):raise ValueError("需要低于 M 的普通标准 BT 项")
    def into(forest,stack):
        result=[]
        start=sum(u>=0 for u in stack)
        for c in forest:
            x=len(stack)
            y=len(result)+start
            stack.append(y)
            col=[]
            for p,h in c:
                if not (0<=p<x and stack[p]>=0):
                    raise ValueError("外名指向不可读的位置")
                d=0
                while d<len(h) and h[d]==_delta(x):d+=1
                tail=h[d:]
                _check_body(x,d,tail)
                body=into(tail,stack+[-1]*d) if tail else ()
                col.append((stack[p],(d,body)))
            result.append(tuple(col))
        return tuple(result)
    return into(b,[])

def decode(code,*,check=False):
    """重新装入次数指定的双列。check 另作标准性和规范读回检验。"""
    def out(forest,stack,start):
        result=[]
        for x,c in enumerate(forest,start):
            col=[]
            for p,(d,body) in c:
                if type(d) is not int or d<0:raise ValueError("次数超出自然数")
                if not 0<=p<len(stack):raise ValueError("父号越界")
                after=out(body,stack+[x],x+d+1) if body else ()
                col.append((stack[p],(_delta(x),)*d+after))
            result.append(tuple(col))
            stack.append(x)
        return tuple(result)
    b=out(code,[],0)
    if check and encode(b)!=code:
        raise ValueError("未能从实际项收回原次数表")
    return b

def _move(forest,fn):
    return tuple(
        tuple((fn(p),(d,_move(t,fn))) for p,(d,t) in c)
        for c in forest
    )

def key(h,x):
    d,forest=h
    return d,_move(forest,lambda p:(0,p) if p<x else (1,p-x))

def strength(column,x):
    """整列在共同栈上的累计查询。"""
    w=()
    for _,h in column:w=rise(w,key(h,x))
    return w

def rest(column,x,query,z):
    """返回普通步中严格越过当前查询的未扫描部分。"""
    u=tuple(key(h,x) for _,h in column)
    v=tuple(key(h,z) for _,h in query)
    i=j=0
    while i<len(u) and j<len(v):
        a,b=u[i],v[j]
        i+=int(a<=b)
        j+=int(b<=a)
    return column[i:]

def _copy(forest,q,j,hole=-1,fill=()):
    if hole<0 and j==0:return forest
    result=[]
    for i,c in enumerate(forest):
        active=hole>=0 and i+1==len(forest)
        if active and hole==0:
            result.extend(fill)
            continue
        col=[]
        for k,(p,(d,t)) in enumerate(c):
            slot=active and k+1==len(c)
            body=_copy(t,q,j,hole-1 if slot else -1,fill)
            col.append((p+j if p>=q else p,(d,body)))
        result.append(tuple(col))
    return tuple(result)

def _at_host(column,x,n):
    p,(d,t)=column[-1]
    if t or d==0:raise ValueError("需要空尾的正次数末槽")
    tail=column[int(column[0][1]==BARE):]
    if not tail:raise ValueError("一裸查询后没有留下活动槽")
    h=(d-1,())
    for _ in range(n):
        new=tail[:-1]+((p,h),)
        shifted=_copy((new,),x,1)[0]
        h=(d-1,(((x,BARE),)+shifted,))
    return column[:-1]+((p,h),)

def step(code,n):
    """直接在次数表上取第 n 支。没有展开双宿主前缀，也不调用 BT 原生步。"""
    if type(n) is not int or n<0:raise ValueError("需要非负下标")
    if not code or not code[-1]:return code[:-1]
    path=[(0,code)]
    while path[-1][1][-1][-1][1][1]:
        s,t=path[-1]
        path.append((s+len(t),t[-1][-1][1][1]))
    idx=len(path)-1
    start,t=path[-1]
    z=start+len(t)-1
    c=t[-1]
    q,(d,_)=c[-1]
    if d:
        return _copy(code,0,0,idx,(_at_host(c,z,n),))
    if idx and len(c)==1 and q+1==start:
        owner=path[-2][1][-1]
        p,(j,_)=owner[-1]
        new=((p,(j,t[:-1])),)*(n+int(len(owner)==1))
        return _copy(code,0,0,idx-1,(owner[:-1]+new,))
    if n==0:return _copy(code,0,0,idx)
    outer=max(i for i,(s,_) in enumerate(path) if s<=q)
    base,term=path[outer]
    i=q-base
    u=c[:-1]
    r=rest(term[i],q,u,z)
    body=term[i+1:]
    if not body:
        raise ValueError("裸槽回到宿主应当已经在特殊步内处理")
    span=z-q
    fill=()
    for k in range(n,0,-1):
        first=_copy((u,),q,(k-1)*span)[0]
        extra=tuple((p,(j,_copy(a,q,k*span))) for p,(j,a) in r)
        fill=(first+extra,)+_copy(body,q,k*span,idx-outer,fill)
    return _copy(code,0,0,idx,fill)

@dataclass(frozen=True)
class Profile:
    positions:int
    removed:int
    highest:int  # 纯 [x,x] 的标号为 1。没有这种列则为 0。
    depth:int
    direct:int
    late:int

def profile(code):
    count=removed=highest=depth=direct=late=0
    def inspect(g,i,k):
        nonlocal count,removed,highest,depth,direct,late
        depth=max(depth,k)
        for x,c in enumerate(g,i):
            count+=1
            for p,(d,t) in c:
                highest=max(highest,d)
                removed+=d
                if t:
                    direct+=int(len(t[0])>1)
                    late+=int(len(t[0])>1 and t[0][1][0]>p)
                    inspect(t,x+1,k+1)
    inspect(code,0,0)
    return Profile(count,removed,highest,depth,direct,late)

def layer(b,*,check=True):
    """使 b ≤ M[n] 的最小 n。只读第一枚非空外列。"""
    if check and not bt_standard(b):
        raise ValueError("不是严格初段中的标准项")
    if len(b)<2 or not b[1]:return 0
    c=b[1]
    t=c[0][1]
    j=0
    while j<len(t) and t[j]==_delta(1):j+=1
    exact=j==len(t) and len(b)==2 and len(c)==1
    return max(0,j-int(exact))

def upper_word(code):
    """只计算每一列的最大查询，不跨栈比较外名。"""
    w=()
    for x,c in enumerate(code):
        z=()
        for p,(j,t) in c:
            z=rise(z,(j,int(bool(t))))
        w=max(w,z)
        for p,(j,t) in c:
            if t:w=max(w,upper_word(t))
    return w


def format_compact(code):
    """直接从次数表打印一基父号，不展开连续宿主双列。"""
    def section(forest, stack, start):
        rows=[]
        for x,c in enumerate(forest,start):
            items=[]
            for p,(d,body) in c:
                if type(d) is not int or d<0 or not 0<=p<len(stack):
                    raise ValueError("次数或父号越界")
                high=""
                if d:
                    high=f"({x},{x})"+(f"{{{d}}}" if d>1 else "")
                if body:high+=section(body,stack+[x],x+d+1)
                items.append(str(stack[p])+("^"+high if high else ""))
            rows.append("("+(",".join(items) or "0")+")")
            stack.append(x)
        return "".join(rows)
    return section(code,[],1) if code else "∅"
