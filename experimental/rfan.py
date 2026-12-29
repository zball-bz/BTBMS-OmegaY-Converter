"""多层复制背景中的同根任意地址表。仅测试候选的 Y≤BT。"""
from dataclasses import dataclass
from collections import Counter
from random import Random
from full import raw_steps as raw
from experimental.fan import Fan,Pack,Frame,samples,gr,w,plus,bare
from experimental.fan_cover import read, State as Parent
from experimental.fork_rows_cover import word,write,cn,o
from full.embedding import bt_standard
from low.native_bt import show_bt


def wrap(h,d,q):
 H=plus((),0,d+1)
 t=w.moved(h,0,q)
 return H[:-1]+(t[1:]if h[0][2]==d+1 else t)


def table(v,r):
 H=plus((),0,v.d+1)
 A=(H,)*(r+1)+tuple(wrap(h,v.d,r) for h in v.layout())
 return tuple(A[:i] for i in range(len(A)+1))


def form(v,r):
 D=(v.d+1,())
 early=((),)+tuple(((i,D),) for i in range(r))
 raw=v.rows(r)
 return early+tuple(c+(((r-1,D),)if i+1<len(raw)else())for i,c in enumerate(raw))


def candidate(v,r,bt=True):
    if type(r)is not int or r<1:raise ValueError("需要正的全额层数")
    return gr.decode(form(v,r))if bt else w.decode(table(v,r))


def read_lift(bt,obj):
    try:
        if bt:
            t=gr.encode(obj,check=False)
            D=t[1][0][1]
            if not D[0] or D[1]:return None
            r=0
            while r+1<len(t) and t[r+1]==((r,D),):r+=1
            if r<1 or r+1>=len(t):return None
            old=((),)+tuple(c if j==len(t)-1 else c[:-1]for j,c in enumerate(t)if j>r)
            old=gr._move(old,lambda x:x-r)
            v=Fan.read_form(old)
            return (v,r) if v and form(v,r)==t else None
        t=w.encode(obj,check=False)
        H=t[1][0]
        r=0
        while r<len(t[-1])and t[-1][r]==H:r+=1
        r-=1
        if r<1 or r+1>=len(t):return None
        old=[H]
        for h in t[-1][r+1:]:
            if not h or h[:1]!=H[:1] or len(h)<3 or h[1][1]<r:return None
            tail=w.moved(h[1:],r,-r)
            old.append(tail if h[1][1]==r else H[:-1]+tail)
        v=Fan.read_table(tuple(tuple(old[:i])for i in range(len(old)+1)))
        return (v,r) if v and table(v,r)==t else None
    except (IndexError,ValueError,AssertionError):return None


def transpose_candidate(bt,obj):
    v=read_lift(bt,obj)
    if not v:raise ValueError("不在多层地址模板内")
    return candidate(*v,not bt)


def test_forms(D=2,L=2,M=3,seed=53475):
    out={}
    rng=Random(seed)
    for v in samples(D,L,M):
        r=rng.randint(1,3)
        y=candidate(v,r,False);b=candidate(v,r,True)
        assert w.standard(y) and bt_standard(b)
        assert read_lift(False,y)==read_lift(True,b)==(v,r),(v,r,y,show_bt(b))
        out[y]=b
    seq=sorted(out)
    assert [out[x]for x in seq]==sorted(set(out.values()))
    return len(seq)


def start(v,r,n,cert=False,limit=40000):
    marks={}
    extra=sum(q.width>1 for q in v.parts)*(n+1)
    f=gr.step(form(v,r),n+extra)
    pos=tuple(range(len(f)))
    a=raw.step(table(v,r),n)
    ends=v.ends
    if v.top and v.m==1:raise ValueError('use Relay for this case')
    for t in range(n+1):
        p=r+(v.width+1)*t
        for i,z in enumerate(v.parts,1):
            base=p+ends[i-1]+1
            if z.tail:
                J=wrap(v.data[5][i-1],v.d,p)
                for k in range(z.width):
                    marks[base+k]=(J,base-1,z.tail)
            if z.width>1:
                g=pos[base]
                cutoff=pos[-(v.m+1)]
                width=cutoff-g
                W=read(v.fees[i-1][:-1],{j:pos[p+ends[j]]for j in range(i)})
                if limit and width*z.width+g>limit:raise ValueError("报告长度上限")
                f=write(f[:cutoff+1],g,W,z.width-1,cert)
                pos=(pos[:base+1]+tuple(g+j*width for j in range(1,z.width))
                  +tuple(x+width*(z.width-1)for x in pos[base+1:-v.m-1]))
    assert len(pos)==len(a)
    return State(v,a,f[:pos[-1]+1],pos,marks,r)


@dataclass
class State(Parent):
    r:int=1

    def chart(self,stats):
        super().chart(stats)
        self.hi={}
        for j,c in enumerate(self.a):
            for p,b in enumerate(c):
                H=plus((),p,self.v.d+1)
                if b!=H:continue
                t=tuple(i for i,k in enumerate(c) if k==H)
                assert len(t)<=self.r+1
                self.hi[j]=t

    def price(self,h,x=None,i=None):
        if h and len(h)==2 and h[0][2]==self.v.d+1:
            row=self.hi[x]
            if len(row)==self.r+1 and i==row[-1]:return read(self.v.cap,{0:self.pos[i]})
            return ((self.v.d+1,()),)
        return super().price(h)

    def check(self,stats):
        self.chart(stats)
        assert len(self.a)==len(self.pos) and len(self.f)==self.pos[-1]+1
        assert all(i<j for i,j in zip(self.pos,self.pos[1:]))
        nodes=[]
        for x,c in enumerate(self.f):
            row=[]
            w0=()
            if c:assert c[0][1]!=bare
            for p,v in c:
                w0=o.add(w0,gr.key(v,x))
                row.append((p,w0))
            nodes.append(row)
        for x,c in enumerate(self.a):
            money={}
            for i,h in enumerate(c):
                if not h:continue
                charge=self.price(h,x,i)
                money[h]=min(charge,money.get(h,charge))
                y=self.pos[x]
                while y>self.pos[i]:
                    y=next((p for p,u in nodes[y] if u>=charge),-1)
                assert y==self.pos[i],(self.v,x,i,h,charge,y,self.pos,o.disp(self.f[:10]))
                stats['charges']+=1
            order=[money[h]for h in sorted(money)]
            assert all(a<b for a,b in zip(order,order[1:])),(self.v,x,money)
        return self

    def move(self,n,stats,cert=False):
        x=len(self.a)-1
        c=w.bad_root(self.a[-1])
        a=raw.step(self.a,n)
        marks={g:t for g,t in self.marks.items()if g<x}
        if not n or c<0:
            pos=self.pos[:-1]
            return State(self.v,a,self.f[:pos[-1]+1]if pos else (),pos,marks,self.r)
        W=max(self.price(k)for k in a[x][c:])
        assert W<self.price(self.a[x][c],x,c),(self.v,c,W,self.a)
        z=self.pos[c]
        delta=self.pos[-1]-z
        f=write(self.f,z,W,n,cert)
        pos=self.pos[:-1]+tuple(p+k*delta for k in range(1,n+1)for p in self.pos[c:-1])
        for k in range(1,n+1):
            shift=lambda t:t if t<c else t+k*(x-c)
            for g,(J,anchor,t)in self.marks.items():
                if c<=g<x:
                    marks[shift(g)]=(w.moved(J,c,k*(x-c)),shift(anchor),t)
        return State(self.v,a,f[:pos[-1]+1],pos,marks,self.r)


def run(D=2,L=2,M=3,cycles=16,seed=12115):
    rng=Random(seed)
    stats=Counter()
    for v in samples(D,L,M,True):
        r=rng.randrange(1,5)
        if v.top and v.m==1:continue
        assert bt_standard(gr.decode(form(v,r))), (v,r,form(v,r))
        if len(table(v,r))<9:assert w.standard(w.decode(table(v,r))), (v,r)
        stats['points']+=1
        for n in range(3):
            t=start(v,r,n,cert=n==0).check(stats)
            stats['starts']+=1
            stats['max']=max(stats['max'],len(t.f))
            for i in range(cycles):
                if not t.a:break
                k=0 if len(t.f)>160 or len(t.a)>22 else rng.choice((0,0,1,1,2))
                t=t.move(k,stats,n==0 and i<3)
                if t.a:t.check(stats)
                stats['steps']+=1
    return dict(stats)


if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
