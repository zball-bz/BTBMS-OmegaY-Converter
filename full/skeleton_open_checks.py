"""静态高度中弱区第一列的开启与此前真实预期。"""
from collections import Counter
from low.static_norm import rows, parents, standard, check, scan
from .terminal_grade_checks import prefix, tables, TWO, UNIT


def zones(A, q, owner):
    g = parents(A)
    blocks = {}
    for t in range(owner+2, len(A)):
        p = g[t][0][0]
        if A[t][q] != UNIT or p != owner and A[p][q] != TWO or p in blocks:
            continue
        end = t
        while end < len(A) and A[end][p]:
            if A[end][q] != UNIT:
                raise AssertionError(("弱区里再变强", q, t, p, end, g))
            end += 1
        def rename(r):
            if r < q: return r
            if r == p: return q
            if r < t: raise AssertionError(("弱区早父",q,t,p,end,r,g))
            return r-t+q+1
        key = tuple(tuple((rename(r),h) for r,h in c) for c in g[t:end])
        blocks[p] = (t, end, key)
    return {v[0]:(p,v[1],v[2]) for p,v in blocks.items()}


def inspect(A,q,owner,counts):
    g=parents(A)
    W=zones(A,q,owner)
    for start in W:
        t=start
        counts['zones']+=1
        while True:
            p,end,h=W[t]
            G=g[:t]+(((p,()),(q,())),)
            B=rows(G)
            if not check(B) or parents(B)!=G:
                raise AssertionError(("改头无序",q,p,t,g))
            gate=scan(B)
            if not gate:
                break
            counts['carried']+=1
            a,w,k,x,v,f=gate
            if x!=t or f not in W or W[f][2]<h:
                raise AssertionError(("传前",q,p,t,g,gate,W))
            if A[a][q]!=TWO or A[v][q]!=TWO:
                raise AssertionError(("弱控制",q,p,t,g,gate,W))
            t=f


def verify(width=4):
    c=Counter()
    for n in (1,2):
        for A in tables(prefix(n),n,width):
            if standard(A):
                c['tables']+=1
                for q in range(0,2*n,2):
                    inspect(A,q,2*n,c)
    print(dict(c))




def mixed(reps=900):
    from random import Random
    from .terminal_grade_checks import options
    rng=Random(42717)
    c=Counter()
    for _ in range(reps):
        n=rng.choice((1,2,3))
        g=prefix(n)
        for j in range(rng.randrange(6,16)):
            cols=list(options(len(g),n))
            rng.shuffle(cols)
            for col in cols:
                B=rows(g+(col,))
                if (B[-1][2*n]==UNIT and parents(B)==g+(col,) and standard(B)):
                    g+=(col,)
                    break
        A=rows(g)
        c['tables']+=1
        for q in range(0,2*n,2):
            inspect(A,q,2*n,c)
    print(dict(c))


if __name__ == "__main__":
    verify()
    mixed()
