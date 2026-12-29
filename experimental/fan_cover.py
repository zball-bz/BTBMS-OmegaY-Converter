"""同根递归地址表的覆盖。每一枚费用标记由实际号、整段前缀和上一组末号确定。"""
from dataclasses import dataclass
from collections import Counter
from random import Random
from full import raw_steps as raw
from experimental.fork_rows_cover import word,write,cn,o
try:
    from experimental.fan import Fan,Pack,Frame,samples,gr,w,plus,bare
except ModuleNotFoundError:
    from fan import Fan,Pack,Frame,samples,gr,w,plus,bare


def read(W,pos):
    return tuple((k,())if p<0 else o.named(pos[p],k)for k,p in W)


def start(v,n,cert=False,limit=20000):
    marks={}
    extra=sum(q.width>1 for q in v.parts)*(n+1)
    f=v.code(n+extra)
    pos=tuple(range(len(f)))
    a=raw.step(v.table(),n)
    ends=v.ends
    for t in range(n+1):
        p=(v.width+1)*t
        for i,z in enumerate(v.parts,1):
            base=p+ends[i-1]+1
            if z.tail:
                J=w.moved(v.data[5][i-1],0,p)
                for k in range(z.width):
                    marks[base+k]=(J,base-1,z.tail)
            if z.width>1:
                g=pos[base]
                cutoff=pos[-(v.m+1)]
                width=cutoff-g
                W=read(v.fees[i-1][:-1],{j:pos[p+ends[j]]for j in range(i)})
                if limit and width*z.width+g>limit:
                    raise ValueError("展示性展开过宽，端点转换不受此限制")
                f=write(f[:cutoff+1],g,W,z.width-1,cert)
                pos=(pos[:base+1]+tuple(g+j*width for j in range(1,z.width))
                  +tuple(x+width*(z.width-1)for x in pos[base+1:-v.m-1]))
    assert len(pos)==len(a)
    return State(v,a,f[:pos[-1]+1],pos,marks)


@dataclass
class State:
    v:Fan
    a:tuple
    f:tuple
    pos:tuple
    marks:dict

    def chart(self,stats):
        self.gam={}
        a=self.a
        for g,(J,anchor,tail)in self.marks.items():
            parent=w.root(J)
            assert a[g][parent]>=J and a[g][anchor]>=J,(g,J,anchor,self.v)
            levels=[]
            for q in range(anchor+1,g):
                charge=a[g][q]
                if charge<plus(J,q,0):continue
                assert self.marks.get(q)==(J,anchor,tail),(q,g,self.v)
                k=w.degree(charge)
                assert charge==plus(J,q,k)
                while levels and levels[-1]<k:levels.pop()
                levels.append(k)
            assert tuple(levels)<tail,(g,J,levels,self.v)
            self.gam[g]=tuple(levels)
            t=tail[cn.first_gap(self.gam[g],tail)]
            cap=plus(J,g,t)
            for c in a[g+1:]:
                assert c[g]<=cap,(self.v,g,c[g],cap)
            stats['marked']+=1

    def price(self,h):
        if not h:return ()
        d=self.v.d
        z=()
        t=d+1
        for i,(_,r,j) in enumerate(h[:-1]):
            assert j<=t,(self.v,h,i,j,t)
            if j<t:z+=(o.named(self.pos[r],t-1),)
            if len(h)==i+2:
                if not i and j==t:return read(self.v.cap,{0:self.pos[r]})
                return z+word((j,)) if j or j==t else z
            u=h[i+1][1]
            J=h[:i+1]+(w.END,)
            if u in self.marks and J==self.marks[u][0]:
                _,a,tail=self.marks[u]
                if j==t or a>r:z+=(o.named(self.pos[a],j-1),)
                if j>1:z+=word((j-1,))
                cnt=cn.first_gap(self.gam[u],tail)
                z+=word(tail[:cnt])
                t=tail[cnt]
            else:
                t=j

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
                charge=self.price(h)
                money[h]=charge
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
            return State(self.v,a,self.f[:pos[-1]+1]if pos else (),pos,marks)
        W=max(self.price(k)for k in a[x][c:])
        assert W<self.price(self.a[x][c]),(self.v,c,W,self.a)
        z=self.pos[c]
        delta=self.pos[-1]-z
        f=write(self.f,z,W,n,cert)
        pos=self.pos[:-1]+tuple(p+k*delta for k in range(1,n+1)for p in self.pos[c:-1])
        for k in range(1,n+1):
            shift=lambda t:t if t<c else t+k*(x-c)
            for g,(J,anchor,t)in self.marks.items():
                if c<=g<x:
                    marks[shift(g)]=(w.moved(J,c,k*(x-c)),shift(anchor),t)
        return State(self.v,a,f[:pos[-1]+1],pos,marks)


def run(D=2,L=2,M=3,cycles=16,seed=12115):
    rng=Random(seed)
    stats=Counter()
    for v in samples(D,L,M,True):
        stats['points']+=1
        for n in range(3):
            t=start(v,n,cert=n==0).check(stats)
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
