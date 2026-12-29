"""核查共同最高行以下各个提前退父偏移。"""
try:
    from .global_middle import *
    from .global_fork_cover import Frame,align,read,write
except ImportError:
    from global_middle import *
    from global_fork_cover import Frame,align,read,write


def start(obj,n,cert=False,limit=60000):
    marks={}
    v=obj.v
    r=obj.r
    assert obj.groups
    extra=sum(q.width>1 for q in v.parts)*(n+1)
    f=obj.branch(n+extra+bool(obj.head))
    a=raw.step(obj.table(),n)
    f,pos=align(obj,f,obj.r+1+v.m+(n+extra)*obj.step_width,cert)
    ends=v.ends
    head=tuple((k,())for k in obj.head)
    for t in range(n+1):
        p=obj.q+obj.true_width*t
        source=obj.p if obj.stop else p-r
        for i,z in enumerate(v.parts,1):
            base=p+ends[i-1]+1
            if z.tail:
                J=local_address(v.data[5][i-1],v.d,p,source)
                for k in range(z.width):
                    marks[base+k]=(J,base-1,z.tail)
            if z.width>1:
                g=pos[base]
                cutoff=pos[-obj.step_width]
                width=cutoff-g
                W=head+read(v.fees[i-1][:-1],{j:pos[p+ends[j]]for j in range(i)})
                if limit and width*z.width+g>limit:raise ValueError("报告长度上限")
                f=write(f[:cutoff+1],g,W,z.width-1,cert)
                pos=(pos[:base+1]+tuple(g+j*width for j in range(1,z.width))
                  +tuple(x+width*(z.width-1)for x in pos[base+1:-obj.step_width]))
    assert len(pos)==len(a),(len(pos),len(a),obj,n)
    return Frame(v,a,f[:pos[-1]+1],pos,marks,obj)


def run(D=2,L=2,M=3,N=300,seed=485,cycles=18):
    stats=Counter();rng=Random(seed)
    source=list(entries(D,L,M))
    rng.shuffle(source)
    for z0 in source:
        if stats['rows']>=N:break
        if z0.local.case!='plus' or z0.v.top and z0.v.m==1:continue
        x=Shift(z0,rng.randrange(z0.r))
        stats['rows']+=1
        if x.local.i<=x.d:stats['lower']+=1
        for n in range(3):
            try:
                z=start(x,n,not n and stats['rows']%8==1).check(stats)
                for i in range(cycles):
                    if not z.a:break
                    k=0 if len(z.f)>350 or len(z.a)>24 else rng.choice((0,0,1,1,2,3))
                    z=z.move(k,stats,n==0 and i==0 and stats['rows']%5==1)
                    if z.a:z.check(stats)
                    stats['moves']+=1
            except:print('case',x,n);raise
    return stats


if __name__=='__main__':print(run())
