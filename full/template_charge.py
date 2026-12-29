"""在 ε 叶中只给真正的首段编号，任意递归子树用普通康托尔式编码。"""
from __future__ import annotations
from functools import lru_cache
from full import double_code as dc
if __package__:
    from . import template_y_weak_epsilon as ep
    from . import template_promote as pb,template_promote_y as py
    from . import template_weak as tw,template_y_weak as yy
else:
    import template_y_weak_epsilon as ep,template_promote as pb,template_promote_y as py
    import template_weak as tw,template_y_weak as yy

yy=py.yy
tw=pb.tw
def parts(t):
    return (t,) if isinstance(t,ep.Atom) else t

def number(s):
    return s[0] if len(s)==1 and isinstance(s[0],ep.Atom) else s

def step(head,kids,tail):
    v=ep.Atom(head)
    seq=kids+parts(tail)
    if seq and ep.compare_cnf(seq[0],v)>0:return number(seq)
    return number((v,)+seq)

def scan(side,d):
    bt=side=='bt'
    hi=set();lo=set()
    def row(t):
        lo.update(ep.leaves(ep.cnf(t,side)))
    def visit(k):
        hi.add(k.head);row(k.exponent)
        for t in k.children:visit(t)
    g=(pb.promote if bt else py.cut)(d)
    for w in set((tw if bt else yy).names(g)):
        row(w.ordinary)
        for e in w.kids:visit(dc.tree(bt,e))
    return g,tuple(sorted(lo)),tuple(sorted(hi))

def code(side,d):
    g,old,high=scan(side,d)
    a={z:i for i,z in enumerate(old)};b={h:len(old)+i for i,h in enumerate(high)}
    def label(v):return ep.rename_cnf(ep.cnf(v,side),a)
    def visit(k):return step(b[k.head],tuple(visit(x)for x in k.children),label(k.exponent))
    def val(w):return number(tuple(visit(dc.tree(side=='bt',e))for e in w.kids)+parts(label(w.ordinary)))
    op=tw if side=='bt'else yy
    return op.relabel(g,{w:val(w)for w in set(op.names(g))}),old,high

def up(side,d):
    g,old,high=code(side,d)
    if side=="y":
        m={i:ep.epsilon(i,side)for i in range(len(old)+len(high))}
        tab={w:ep.restore_cnf(w,side,m)for w in set(yy.names(g))}
        t=yy.build(yy.relabel(g,tab))
        return dc.decode(False,py.encode(t)),old,high
    if len(g)==1:return ((),),old,high
    return ep.realize(g,"bt",ep.finite_leaves(g,"bt")),old,high


def unpack(side,t,old,high):
    """从上层的实际 ε 点读回，假定使用的叶依次为 ε_0,ε_1,...。"""
    bt=side=="bt"
    if bt:
        g=tw.code(t)
    else:
        g=py.restore(dc.encode(False,t))
    op=tw if bt else yy
    layer=pb.Layer if bt else py.Layer
    low_bound=len(old)
    rank={ep.epsilon(i,side):i for i in range(low_bound+len(high))}
    def low(v):
        return ep.restore_cnf(number(v),side,dict(enumerate(old)))
    def top(t):
        return max(ep.leaves(t),default=-1)
    def read(t):
        seq=parts(t)
        i=0
        kids=[]
        while i<len(seq) and top(seq[i])>=low_bound:
            e=seq[i]
            h=top(e)
            atoms=parts(e)
            if atoms[0]==ep.Atom(h):
                atoms=atoms[1:]
            children,v=read(number(atoms))
            kids.append(dc.Node(high[h-low_bound],children,v))
            i+=1
        return tuple(kids),low(seq[i:])
    def witness(w):
        e=ep.rename_cnf(ep.cnf(w,side),rank)
        children,v=read(e)
        return layer(tuple(dc.pack(bt,x) for x in children),v)
    local=op.relabel(g,{w:witness(w) for w in set(op.names(g))})
    return (pb.install if bt else py.join)(local)


def handle(side,i):
    """第 i 枚无叶首段。"""
    if side=="y":
        return (4,)+(7,)*i
    return (pb.gt.HEAD,)+(((1,()),(1,())),)*i


def handle_rank(side,h):
    i=len(h)-1
    if h!=handle(side,i):
        raise ValueError("出现了非连续同胞的首段")
    return i


def finite_handles(side,d):
    """取出无 ε 叶片内使用的全部低首段下标。"""
    _,low,high=scan(side,d)
    if low:
        raise ValueError("仍含有普通 ε 叶")
    return tuple(handle_rank(side,x) for x in high)


def insert_handles(side,t):
    """t 是只用有限 ε 下标的 ε 点或底。将 ε 名换成普通的连续同胞首段。"""
    support=ep.support(ep.code(t,side),side) if t!=dc.first(side=="bt") else ()
    def index(x):
        if side=="bt":
            if len(x)<2 or any(z!=pb.gt.HEAD for z in x[1:]):
                raise ValueError("出现无限下标的 ε 点")
            return len(x)-2
        y=py.st.form(x,check=False)
        if len(y)<3 or any(z!=4 for z in y[2:]):
            raise ValueError("出现无限下标的 ε 点")
        return len(y)-3
    sizes=tuple(map(index,support))
    g=(tw if side=="bt" else yy).code(t)
    ranks={x:ep.epsilon(i,side) for i,x in enumerate(support)}
    def shrink(w):
        return ep.restore_cnf(ep.cnf(w,side),side,ranks)
    op=tw if side=="bt" else yy
    finite=op.build(op.relabel(g,{v:shrink(v)for v in set(op.names(g))}))
    return unpack(side,finite,(),tuple(handle(side,i)for i in sizes))


def erase_handles(side,d):
    """上一步的逆变换。"""
    ns=finite_handles(side,d)
    t,lo,hi=up(side,d)
    if not ns:return t
    change={ep.epsilon(j,side):ep.epsilon(i,side) for j,i in enumerate(ns)}
    return ep.realize(ep.code(t,side),side,change,check=False)


def _finite_index(side,x):
    if side=="bt":
        if len(x)<2 or any(z!=pb.gt.HEAD for z in x[1:]):
            raise ValueError("需要有限下标 ε 叶")
        return len(x)-2
    t=py.st.form(x,check=False)
    if len(t)<3 or any(j!=4 for j in t[2:]):
        raise ValueError("需要有限下标 ε 叶")
    return len(t)-3


def expand_pure(side,t):
    """把每个有限下标 ε 叶变为 g_{i+1}，无叶普通尾也展开成 g_0 树。"""
    bt=side=="bt"
    g=tw.code(t) if bt else py.restore(dc.encode(False,t))
    op=tw if bt else yy
    layer=pb.Layer if bt else py.Layer

    def item(a):
        xs=parts(a)
        keys=set(ep.leaves(a))
        j=0
        if keys:
            h=max(keys)
            j=1+_finite_index(side,h)
            if xs[0]==ep.Atom(h):
                xs=xs[1:]
        return dc.Node(handle(side,j),tuple(map(item,xs)),())

    def rename(w):
        a=ep.cnf(w,side)
        return layer(tuple(dc.pack(bt,item(u)) for u in parts(a)),())

    return (pb.install if bt else py.join)(
        op.relabel(g,{w:rename(w) for w in set(op.names(g))}))


def contract_pure(side,d):
    bt=side=="bt"
    op=tw if bt else yy
    g=(pb.promote if bt else py.cut)(d)

    def read(t):
        if t.exponent:
            raise ValueError("仍有普通弱区")
        j=handle_rank(side,t.head)
        kids=tuple(map(read,t.children))
        return step(ep.epsilon(j-1,side),kids,()) if j else number(kids)

    def rename(w):
        if w.ordinary:
            raise ValueError("仍有普通弱区")
        v=number(tuple(read(dc.tree(bt,e)) for e in w.kids))
        return ep.restore_cnf(v,side)

    z=op.build(op.relabel(g,{w:rename(w) for w in set(op.names(g))}))
    return z if bt else dc.decode(False,py.encode(z))


def pure_indices(side,d):
    """只扫普通首段长度，未使用 ε 支撑转换。"""
    bt=side=="bt"
    g=(pb.promote if bt else py.cut)(d)
    indices=set()
    def add(t):
        if t.exponent:
            raise ValueError("有普通弱区")
        j=handle_rank(side,t.head)
        if j:
            indices.add(j-1)
        for u in t.children:add(u)
    for w in set((tw if bt else yy).names(g)):
        if w.ordinary:raise ValueError("有普通弱区")
        for e in w.kids:add(dc.tree(bt,e))
    return frozenset(indices)
