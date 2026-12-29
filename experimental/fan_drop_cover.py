"""主根末位下降的实际重复与起点价格。"""
from random import Random
from collections import Counter
from full import raw_steps as raw
from low.native_bt import bt_step,reachable
try:
    from experimental.fan_drop import Drop,inputs,w,gr
    from experimental.fan_cover import State,write,read,start
except ModuleNotFoundError:
    from fan_drop import Drop,inputs,w,gr
    from fan_cover import State,write,read,start


class Plus:
    def __init__(self,v):self.q=v
    def __getattr__(self,k):return getattr(self.q.v,k)
    def table(self):return self.q.table()
    def code(self,n):return gr.step(self.q.form(),n)


def begin(q,n,cert=False,limit=20000):
    v=q.v
    if q.case=='plus':return start(Plus(q),n,cert,limit)
    t=raw.step(q.table(),n)
    assert q.case=='body'
    extra=(n+1)*sum(z.width>1 for z in v.parts[q.c:])+int(q.c>1 and v.parts[0].width>1)
    pre=v.parts[0].width-1 if q.c==1 else 0
    m=v.m
    c=q.c
    delta=m+1-c
    width=v.width-q.yroot+1
    idx=n+extra+pre
    f=gr.step(q.form(),idx)
    if cert:assert bt_step(q.bt(),idx)==gr.decode(f)
    if not pre:pos=tuple(range(len(f)))
    else:
        pos=(0,)+tuple(1+i*delta for i in range(pre))+tuple(range(1+pre*delta,len(f)))
    marks={}
    ends=v.ends
    for repeat in range(n+1):
        def move(r):return r if r<q.yroot else r+repeat*width
        for s,z in enumerate(v.parts,1):
            if s<c and repeat or not z.tail:continue
            orig=v.ends[s-1]+1
            a=move(orig-1)
            J=w.moved(v.data[5][s-1],q.yroot,repeat*width)
            for k in range(z.width):
                if repeat and orig+k<q.yroot:continue
                marks[move(orig+k)]=(J,a,z.tail)
            if z.width==1 or s==c:continue
            base=move(orig)
            g=pos[base]
            cut=pos[-delta]
            dist=cut-g
            W=read(v.fees[s-1][:-1],{j:pos[move(ends[j])]for j in range(s)})
            if limit and dist*z.width+g>limit:raise ValueError("展示性展开宽度已到限")
            f=write(f[:cut+1],g,W,z.width-1,cert)
            pos=pos[:base+1]+tuple(g+j*dist for j in range(1,z.width))+tuple(x+dist*(z.width-1)for x in pos[base+1:-delta])
    assert len(pos)==len(t),(q.label(),n,len(pos),len(t))
    return State(v,t,f[:pos[-1]+1],pos,marks)


def run(D=2,L=2,M=3,cycles=12,seed=433):
    r=Random(seed);out=Counter()
    for q in inputs(D,L,M):
        if q.case!='body':continue
        out[q.case]+=1
        for n in range(3):
            z=begin(q,n,cert=n==1).check(out)
            out['starts']+=1
            for i in range(cycles):
                if not z.a:break
                k=r.choice((0,0,1,1,2))if len(z.f)<160 and len(z.a)<20 else 0
                z=z.move(k,out,n==0 and i<2)
                if z.a:z.check(out)
                out['moves']+=1
    return dict(out)


if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
