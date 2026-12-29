"""多层开放价格中的不增闭材料。每个限制和运算均按本侧的标准项表示。"""
from dataclasses import dataclass
from itertools import product
from collections import Counter
from random import Random

from full import weak_y as wy, ordinal_y as ar, grades as gr
from full.closed_fees import canonical
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step, show_bt
from experimental.pure_rows import fee
from experimental.diagonal import Point
if __package__:
    from .m_multi import Branch
else:
    from m_multi import Branch
bare=gr.BARE


def key(p,x,d):
    return (d,(((x,bare),(p,bare)),))


def wrap(bt,material):
    if bt:return tuple(material) if any(material) else ((),)+tuple(material)
    return tuple(k for z in ar.components(material) for k in canonical(z))


def insert(t,x,d):
    u=gr.encode(t,check=False)
    shift=gr._move(u,lambda j:x+1+j)
    return d,tuple(c or ((x,bare),) for c in shift)


def remove(h,x):
    c=tuple(() if a==((x,bare),) else a for a in h[1])
    c=gr._move(c,lambda j:j-x-1)
    if not any(c):c=c[:-1]
    return gr.decode(c)


@dataclass(frozen=True,order=True)
class Frame:
    levels:tuple
    copies:int
    number:int

    @property
    def base(self):return Branch(self.levels,self.copies,self.number)

    @property
    def d(self):return self.levels[-1]-1

    @property
    def P(self):return self.levels[:-1]

    def slots(self,mats,*,form=None):
        s=self.copies-1
        k=self.number
        x=self.copies+k
        if form=='high':
            word=key(s,x,self.d),key(0,x,self.d)
        elif form=='low':
            word=key(s,x,self.d),(self.d,())
        else:
            word=(key(s,x,self.d),)+tuple(insert(t,x,self.d) for t in mats)
        for j in range(k-1,-1,-1):
            pos=self.copies+j
            word=((self.d,(((pos,bare),)+fee(s,self.P)+tuple((s,a)for a in word),)),)
        return ((),)+tuple(fee(i,self.levels)for i in range(s))+(fee(s,self.P)+tuple((s,h)for h in word),)

    def high(self,bt,*,raw=False):
        if bt:return gr.decode(self.slots((),form='high'))
        y=self.base.raw() if raw else self.base.y()
        return y+(y[-1]+2,)

    def raw(self,thin):
        """先去掉末用户，取足主辅对，逐组安装薄片。"""
        thin=tuple(thin)
        if not thin:raise ValueError("需要至少一件材料")
        pure=self.base.raw()
        z=wy.step(pure,len(thin)-1,check=False)
        start=len(pure)-3
        out=list(z[:start])
        for i,t in enumerate(thin):
            q,g=z[start+2*i:start+2*i+2]
            out.extend((q,g))
            u=2*g-q-(self.copies+1)*self.d
            out.extend(n+u-1 for n in t)
        return tuple(out)

    def build(self,bt,mats,*,check=False):
        mats=tuple(map(tuple,mats))
        if not mats or any(a<b for a,b in zip(mats,mats[1:])):raise ValueError("需要非空、不增的材料列")
        if mats[0]>=self.high(bt):raise ValueError("超出共根回放的上界")
        if bt:
            y=gr.decode(self.slots(tuple(wrap(True,t)for t in mats)))
            if check:assert bt_standard(y)
        else:
            w=self.raw(tuple(wrap(False,t)for t in mats))
            if self.number==0 and len(mats)==1 and not mats[0]:
                y=self.base.base.block.y()
            else:
                prefix=self.base.base.block.y()
                y=prefix+(prefix[-1]+1,)+w[1:]
            if check:assert y==normalize(w) and wy.standard(y),(self,mats,w,y,normalize(w))
        return y



    def read(self,bt,t):
        """同侧卸下。返回 None 表示局部上端，空材料仍是 ((),)。"""
        t=tuple(t)
        if t==self.high(bt):return None
        if not self.build(bt,((),))<=t<self.high(bt):raise ValueError("不在装入区间")
        if bt:
            c=gr.encode(t,check=False)[-1][len(self.P):]
            for j in range(self.number):
                if len(c)!=1 or len(c[0][1][1])!=1:raise ValueError("开放层不符")
                c=c[0][1][1][0][1+len(self.P):]
            ans=tuple(remove(h,self.copies+self.number)for p,h in c[1:])
        elif self.number==0 and t==self.base.base.block.y():
            ans=((),)
        else:
            start=len(self.base.y())-3
            cur=start
            ans=[]
            while cur<len(t):
                if cur+1==len(t):raise ValueError("缺少高孩子")
                q,g=t[cur:cur+2]
                u=2*g-q-(self.copies+1)*self.d
                cur+=2
                nxt=next((a for a in range(cur,len(t))if t[a]<u),len(t))
                block=tuple(z-u+1 for z in t[cur:nxt])
                if not ar.is_thin(block):raise ValueError("没有薄森林表示")
                ans.append(normalize(block))
                cur=nxt
            ans=tuple(ans)
        if not ans or self.build(bt,ans)!=t:raise ValueError("装回失败")
        return ans


def read(bt,t):
    t=tuple(t)
    if bt:
        z=gr.encode(t,check=False)
        if len(z)<2:raise ValueError("缺少外列")
        P=()
        c=z[-1]
        while c and not c[0][1][1]:
            P+=(c[0][1][0],)
            c=c[1:]
        if not c:raise ValueError("没有开放槽")
        d=c[0][1][0];k=0
        while len(c)==1:
            h=c[0][1][1]
            if len(h)!=1:raise ValueError("开放列数不对")
            c=h[0][1+len(P):]
            k+=1
        a=Frame(P+(d+1,),len(z)-1,k)
    elif 2 not in t:
        p=Point.from_y(t)
        a=Frame(p.levels,p.copies,0)
    else:
        p=Point.from_y(t[:t.index(2)-1])
        k=0
        a=Frame(p.levels,p.copies,k)
        i=len(a.base.y())-3
        d=a.d
        while i+3<len(t):
            u=2*t[i+1]-t[i]-(p.copies+1)*d
            if t[i+2]!=u or t[i+3]<=u+1:break
            k+=1;i+=3
        a=Frame(p.levels,p.copies,k)
        if k:
            prev=Frame(p.levels,p.copies,k-1)
            if t==prev.high(False):a=prev
    return a,a.read(bt,t)


def action(bt,t,convert):
    """识别这一层并对严格较小的各件材料使用给定的反向函数。"""
    a,b=read(bt,t)
    if b is None:return a.high(not bt)
    if any(not k<t for k in b):raise ValueError("材料非严格下降")
    return a.build(not bt,tuple(convert(k)for k in b))


def test():
    stats=Counter()
    for P in [(),(1,),(2,), (2,1),(3,2)]:
        for d,r,N in product(range(P[-1]if P else 2),(1,2,3),range(3)):
            q=Frame(P+(d+1,),r,N)
            bt,y=q.high(True),q.high(False)
            assert bt_standard(bt) and wy.standard(y) and normalize(q.high(False,raw=True))==y
            for n in range(3):
                a,b=bt_step(bt,n),bt_step(bt,n+1)
                assert gr.decode(q.slots((a,)))==b,(q,n,show_bt(b),show_bt(gr.decode(q.slots((a,)))))
                x=q.high(False,raw=True)
                assert wy.step(x,n+1,check=False)==q.raw((wy.step(x,n,check=False),)),(q,n)
                stats['replay']+=1
            for m in [((),),((1,),),((1,2),(1,)),((1,),()),((),()),((1,3,),),((1,3,5),(1,2))]:
                got=q.build(False,m,check=True)
                assert read(False,got)==(q,m)
                stats['Y']+=1
                b=tuple(((),)*len(z) for z in m)
                x=q.build(True,b,check=True)
                assert read(True,x)==(q,b)
                stats['BT']+=1
            assert read(True,bt)==(q,None) and read(False,y)==(q,None)
            stats['instances']+=1
    return stats



def strong_cases():
    counts=Counter()
    for P,d,r in [((),0,1),((),1,2),((2,),1,1),((1,),0,2),((3,2),1,1)]:
        for n in range(3):
            a=Frame(P+(d+1,),r,n)
            for is_bt in (False,True):
                x=a.base.at(is_bt)
                y=a.high(is_bt)
                for i in range(3):
                    block=(x,a.base.at(is_bt),a.build(is_bt,((),)),())
                    u=a.build(is_bt,block,check=True)
                    assert read(is_bt,u)==(a,block)
                    x=a.build(is_bt,(x,),check=True)
                    assert x<y and x>block[0] and read(is_bt,x)==(a,(block[0],))
                    counts['iterations']+=1
                    counts['width']=max(counts['width'],len(show_bt(u))if is_bt else len(u))
    return counts


def paired():
    metrics=Counter()
    for L in [(1,),(2,),(3,2),(2,1),(3,2,1)]:
        for r,n in product((1,2),range(3)):
            a=Frame(L,r,n)
            y=a.base.y();b=a.base.bt()
            Y={y:b,(1,):((),),():()}
            B={v:k for k,v in Y.items()}
            for _ in range(3):
                yy=a.build(False,(y,y,(1,),()),check=True)
                bb=a.build(True,(b,b,((),),()),check=True)
                assert action(False,yy,Y.__getitem__)==bb
                assert action(True,bb,B.__getitem__)==yy
                Y[yy]=bb;B[bb]=yy
                y=yy;b=bb
                metrics["pairs"]+=1
                metrics["Y_width"]=max(metrics["Y_width"],len(y))
                metrics["BT_text"]=max(metrics["BT_text"],len(show_bt(b)))
    return metrics


if __name__=="__main__":
    import sys
    print(globals()[sys.argv[1]]())
