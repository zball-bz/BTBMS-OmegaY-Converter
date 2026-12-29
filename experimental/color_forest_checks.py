"""把纯裸、序数行和任意有限名 ε 低森林联合测试。"""
from collections import Counter
from random import Random
from low import static_norm as n
from .color_normal_checks import arbitrary
from .color_normal import support
from full.template_y_weak_epsilon import epsilon


def graft(t,labels):
    out=[]
    stack={}
    j=0
    while j<len(t):
        c=t[j]
        if len(c)==1 and c[0][1]==():
            i=j
            while j<len(t)and t[j]==c:j+=1
            z=stack[c[0][0]]
            a=len(out)
            for w in labels[j-i]:
                out.append(tuple((u+a,v)for u,v in w)if w else ((z,()),))
        else:
            stack[j]=len(out)
            out.append(tuple((stack[p],h)for p,h in c))
            j+=1
    return tuple(out)


def trial(count=15000,seed=1537):
    rng=Random(seed)
    seen=Counter()
    ex=((),((0,()),))
    e=epsilon(0,'bt')
    names=sorted({((),),((),)*3,ex,ex+((),),ex+(((0,()),),),e,e+((),),epsilon(1,'bt'),epsilon(2,'bt')})
    for a in arbitrary(count,seed,maxwidth=9):
        if n.ONE not in tuple(map(n.top,a)):continue
        def h(k):return ((),)*k if k<=1 else (((),)*(k-1),)
        t=n.parents(tuple(tuple(h(len(v))for v in c)for c in a))
        cur=sorted(support(a))
        nameset=dict(zip(cur,sorted(rng.sample(names,len(cur)))))
        b=n.normalize(t,verify=True)
        m=graft(t,nameset)
        v=graft(b,nameset)
        assert n.standard(n.rows(v))
        assert n.normalize(m,verify=True)==v,(a,t,b,m,v)
        seen['n']+=1
        seen['change']+=t!=b
    return seen


if __name__=='__main__':print(trial())
