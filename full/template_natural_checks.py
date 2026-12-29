"""核对子字母表、有限叶探针及 Θ 导数层的高名字。"""
from collections import Counter
from random import Random
from math import isqrt
from full import blocks,common
from full.normal_y import normalize
from experimental.fan_epsilon import exp_bt
if __package__:
    from .template_natural import *
else:
    from template_natural import *


def anchors():
    ys=[initial("y",0),initial("y",1),cutoff("y"),theta_head("y")]
    for j in range(4):
        ys.append(dc.pack(False,dc.Node(theta_head("y"),(dc.Node(initial("y",0)),)*j)))
    ys.append(dc.pack(False,dc.Node(theta_head("y"),(dc.Node(initial("y",1)),))))
    out={small("y",j):small("bt",j) for j in range(4)}
    for d in ys:
        b=cutoff("bt") if d==cutoff("y") else convert_letter("y",d,out.__getitem__,theta=d>=theta_head("y"))
        yt=dc.decode(False,(d,))
        bt=dc.decode(True,(b,))
        out[normalize(yt)]=bt
    for j in range(1,4):
        y=normalize(dc.decode(False,(theta_head("y"),)*j))
        b=dc.decode(True,(theta_head("bt"),)*j)
        out[y]=b
    out[normalize(dc.decode(False,(theta_cutoff("y"),)))]=dc.decode(True,(theta_cutoff("bt"),))
    assert [out[t] for t in sorted(out)]==sorted(out.values())
    return out


def trial(n=500):
    rng=Random(77105)
    labels=anchors()
    rev={b:y for y,b in labels.items()}
    ks=sorted(labels)
    high=normalize(st.Y_U)
    counts=Counter()
    def material():
        a=rng.choice(ks)
        other=rng.choice(ks)
        u=rng.choice([(),(1,),a,(1,2),a+(1,),max(a,other)+min(a,other)])
        return u

    def make(depth,k):
        j=rng.randrange(k+1)
        sub=() if not depth else tuple(make(depth-1,j) for _ in range(rng.randrange(3)))
        sub=tuple(sorted(sub,key=lambda x:dc.pack(False,x),reverse=True))
        return dc.Node(initial("y",j),sub,material())

    seen=set()
    for k in range(n):
        theta=bool(k%3)
        if theta:
            kids=tuple(make(1,3) for _ in range(rng.randrange(4)))
            kids=tuple(sorted(kids,key=lambda x:dc.pack(False,x),reverse=True))
            node=dc.Node(theta_head("y"),kids,material())
        else:node=make(2,3)
        y=dc.pack(False,node)
        if y in seen:continue
        seen.add(y)
        b=convert_letter("y",y,labels.__getitem__,theta=theta)
        assert convert_letter("bt",b,rev.__getitem__,theta=theta)==y
        ey=block_support("y",y)
        eb=block_support("bt",b)
        assert {labels[e] for e in ey}==eb
        if any(e>=high for e in ey):counts["high"]+=1
        if any(common.fixed2_bt(e) for e in eb):counts["theta-fixed"]+=1
        yword=(y,)
        bword=(b,)
        if k%5==0:
            if theta:
                yword=(theta_cutoff("y"),)+yword
                bword=(theta_cutoff("bt"),)+bword
            else:
                yword=(theta_head("y"),)+yword
                bword=(theta_head("bt"),)+bword
        ok=dc.admissible(False,yword)
        assert ok==dc.admissible(True,bword),(y,show_bt(ts.ROOT+b))
        counts["valid" if ok else "rejected"]+=1
        if ok:
            t=dc.decode(False,yword)
            z=dc.decode(True,bword)
            assert raw_support("y",t)==coded_support("y",t)
            assert raw_support("bt",z)==coded_support("bt",z)
            assert {labels[e] for e in raw_support("y",t)}==raw_support("bt",z)
            counts["theta" if theta else "plain"]+=1
    for n in range(1,22):
        for i in range(n):
            s={j for j in range(n) if rng.randrange(2)}
            assert detect(s,i,n-1)==(i in s)
            counts["probe"]+=1
    return counts


if __name__=="__main__":
    print(trial())
