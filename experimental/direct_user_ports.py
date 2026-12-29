"""检查真实的高边恢复、完整时钟所用的早段和两种首指标。"""
from full import weak_y as w, raw_steps as raw
from .direct_user import cases,one,two
from collections import Counter
from itertools import chain


def equal_below(A,a,B,b,H):
    u=raw.Lookup(A)
    v=raw.Lookup(B)
    assert A[:min(a,b)]==B[:min(a,b)]
    for i in range(min(a,b)):
        cut=u.floor(i,H,True)
        assert cut==v.floor(i,H,True)
        assert min(A[a][i],cut)==min(B[b][i],cut),(i,H,cut,A[a][i],B[b][i])

def witness(z,steps=7,cnt=None):
    if cnt is None:cnt=Counter()
    A=w.encode(z.y())
    N=max(9,steps+2)
    A=raw.step(A,N)
    G=3 if z.plus else 2
    # 取一个工作界及末端。留父时先插入完整主点，固定原位的普通早指标。
    if z.plus:
        p=G*2
        g=p+1
        q=G*N
        x=q
        u=one(p,z.D)
        i,j,k=z.ijk
        nu=one(p,j) if k==j else two(p,j,g,k)
        assert A[x][g]==nu and A[x][p]==one(p,i-1)
        a=raw.cap(A[:x+1],g,nu,2)
        h=x
        assert a[h][p]==u
        equal_below(A,x,a,h,nu)
        cnt['restored']+=1
        expect=nu
    else:
        q=N*G+1
        T=raw.cap(A[:q+1],0,one(0,z.D),2)
        p=q
        x=p+q-2
        u=one(p,z.D)
        a=T;h=x
        assert a[h][p]==u
        cnt['held']+=1
        expect=u
    assert a[h+1]==a[h]+(one(h,z.t),)
    S=raw.step(a[:h+2],steps)
    y=len(S)-1
    assert S[y][p]==u
    equal_below(a,h,S,y,expect)
    for j in range(h,y):
        assert S[j][p]==u
        for i in range(j+1,y+1):
            assert S[i][j]==(one(j,z.t-1) if z.t else u)
            for k in range(z.d+1):
                assert S[i][j]>=two(p,z.D,j,k)
                cnt['compound']+=1
        cnt['hot_marks']+=1
    # 在原 p 退到 P_d，仍保全部早根及以 (p,D) 为首对的真延长。
    B=raw.cap(S,p,u,2)
    shift=y-p
    q=y
    assert B[q][p]==one(p,z.d)
    equal_below(S,y,B,q,u)
    for i in range(p+1,y):
        for j,h0 in enumerate(S[i]):
            jj=j if j<p else j+shift
            assert B[i+shift][jj]==w.moved(h0,p,shift)
            cnt['moved']+=1
    Y=y+shift-1
    assert B[Y][q]==one(q,z.D)
    for j in range(h,y):
        assert B[Y][j]>=two(p,z.D,j,z.d)
    cnt['transfer']+=1
    return cnt


def run(D=5,steps=7):
    cnt=Counter()
    for z in cases(D):
        try:witness(z,steps,cnt)
        except:
            print(z,flush=True)
            raise
    return cnt

if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))

