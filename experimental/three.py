"""所有标准三位词 (1,a,b)。只用整数读出末列的费用，保持双列次数压缩。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from math import comb

from full import grades as gr
from experimental.fork_band import V,G

B=gr.BARE

def total(a):
    """第二项为 a 时第三项的最大值，也是选择数。"""
    if type(a)is not int or a<=0:raise ValueError("a 必须为正整数")
    return comb(a+2,3)

def mass(a,j):
    """第 1 列中，累计到 (0,j) 为止的总质量。允许 j=-1。"""
    return a*comb(j+2,2)-2*comb(j+2,3)-(j+1)

@lru_cache(maxsize=16384)
def parameters(a,b):
    """a<b≤H。返回 i,j,k。k=j 表示末分量为单对 (0,j)。"""
    lo,hi=-1,a-2
    if not a<b<=a+mass(a,hi):raise ValueError("第三项不在共同祖先段")
    while hi-lo>1:
        m=(hi+lo)//2
        if b<=a+mass(a,m):hi=m
        else:lo=m
    j=hi
    x=b-a-mass(a,lo)-1
    k=x//(a-j)
    i=x%(a-j)+j-1+int(k==j)
    return i,j,k

def letter(x,e):
    return (e-1,(((x,B),),))if e else B

def pay(g,d,h,x=2,p=0):
    return tuple((g,r)for _,r in V(d,h,x,p))

@dataclass(frozen=True,order=True)
class Three:
    a:int
    b:int

    def __post_init__(self):
        if type(self.b)is not int or not 1<=self.b<=total(self.a):
            raise ValueError("需要 1≤b≤C(a+2,3)")

    def y(self):
        return 1,self.a,self.b

    def table(self):
        from full import weak_y as w
        return w.encode(self.y())

    @property
    def d(self):return self.a-3

    @property
    def top(self):return total(self.a)-self.a+1

    def spec(self):
        a,b=self.a,self.b
        if b<=a:return "flat",None,None,None
        if b==a+1:return "tip",None,None,None
        if b>self.top:return "diagonal",b-self.top-1,None,None
        i,j,k=parameters(a,b)
        if k<j and i==j-1 and k==0:name="alias"
        elif j==a-2:name="crest"
        elif i==j-1+int(k==j):name="rep"
        elif k==j:name="single"
        else:name="paired"
        return name,i,j,k

    def form(self):
        """给出 full.grades 格式，绝不物化开头的双列。"""
        a,b,d=self.a,self.b,self.d
        name,i,j,k=self.spec()
        start=() if a==1 else ((0,letter(1,a-2)),)
        if name=="flat":return (),start,()if b==1 else ((0,letter(2,b-2)),)
        if name=="tip":return (),start,((1,B),)
        if name=="diagonal":return (),((0,(a-2,())),(0,letter(1,i)))
        if name=="crest":
            if k==j:row=V(d,0,1,0)+((0,letter(1,j)),)
            elif i==j:row=V(d,d,1,0)+((0,(k,())),(0,B))
            else:row=V(d,d,1,0)+((0,letter(1,k)),)
            return (),row
        h=j-int(k<j)
        if name=="alias":row=pay(1,d,h)+((1,B),)
        elif name=="rep":row=pay(1,d,h if k<j else 0)+((1,letter(2,k)),)
        else:
            row=pay(1,d,h)
            if k<j:row+=((1,(k,())),)
            if i>h+1:row+=((0,(i-1,())),)
            row+=((0,B),)
        return (),G(d,0),row

    def at(self,bt):return self.bt()if bt else self.y()

    def bt(self):return gr.decode(self.form())

def locate_form(f,a,end=None):
    """给压缩式，返回在第 a 行不高于它的最大三位词及等号。"""
    lo,hi=0,1+(total(a) if end is None else end)
    while hi>lo+1:
        mid=(hi+lo)//2
        if Three(a,mid).form()<=f:lo=mid
        else:hi=mid
    if not lo:return None,False
    point=Three(a,lo)
    return point,point.form()==f

def read_form(f):
    """精确认出三位词的压缩像。不支持任意未校验表的标准判定。"""
    if len(f)not in (2,3)or f[0]:return None
    if not f[1]:a=1
    else:
        d,t=f[1][0][1]
        a=d+2+int(bool(t))
    point,hit=locate_form(f,a)
    return point if hit else None

@lru_cache(maxsize=1024)
def locate(bt,t,a):
    """已经知道第二项 a。供完整词与各个三位分界的比较。"""
    if bt:return locate_form(gr.encode(t,check=False),a)
    if t[:2]<(1,a) or t==(1,a):return None,False
    point=Three(a,total(a)if t[:2]>(1,a)else t[2])
    return point,point.y()==t

def adjacent(bt,t,a):
    u,hit=locate(bt,t,a)
    if hit:return u,None,True
    b=1 if u is None else u.b+1
    return u,Three(a,b) if b<=total(a)else None,False

def compact(f):
    """三位词像的印法。附高去掉最初双列后至多有一列裸槽。"""
    result=[]
    for x,c in enumerate(f,1):
        row=[]
        for p,(d,tail)in c:
            prefix=(f"({x},{x})"+(f"{{{d}}}"if d>1 else ""))if d else ""
            if tail:
                assert len(tail)==1 and all(h==B for _,h in tail[0])
                prefix+="("+",".join(str(q+1)for q,_ in tail[0])+")"
            row.append(str(p+1)+("^"+prefix if prefix else ""))
        result.append("("+(",".join(row)or "0")+")")
    return "".join(result)

def script(v):
    """同一族的上界重放所用参数。"""
    name,i,j,k=v.spec()
    if v.d<1 or not 2*v.a<v.b<=v.top-2*v.d-2:
        raise ValueError("需要三位词的中间分叉")
    return v.form(),name,v.d,j,0 if name=='single' else k,i-1
