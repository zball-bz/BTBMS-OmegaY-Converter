"""三位词 (1,d+3,2d+6) 的降长和两种位置移动的物理检查。"""
from collections import Counter
from functools import lru_cache
from random import Random

from experimental.fork_band import Fork, F, G, bare, gr
from experimental.m_open import add, named
from experimental.m_packets import cap
from full import weak_y as w
from low.native_bt import bt_step, _prefix, _word


@lru_cache(None)
def R(g, p, d, n):
    return tuple(F(d, d, t, p) + ((p, bare),) for t in range(g,g+n))


def check_body(f, d, j, count, stack=()):
    start = len(stack)
    stack = list(stack)
    L = (d, ())
    for q, c in enumerate(f):
        x = start+q
        stop = q+1
        while stop < len(f) and f[stop] and f[stop][0][0] >= x:
            stop += 1
        body = f[q+1:stop]
        assert body <= (G(d,x),) + R(x+1,x,d,j)
        price = ()
        stack.append(None)
        count['positions'] += 1
        if start:
            count['inner_positions'] += 1
        for idx, (p, h) in enumerate(c):
            assert h[0] <= d
            price = add(price, gr.key(h,x))
            maximum = (named(p,d), L, bare)
            assert price <= maximum
            count['slots'] += 1
            if price == maximum:
                count['full'] += 1
                assert idx+1 == len(c)
                assert body <= R(x,p,d,j)
                level = 0
                while level < len(body) and body[level] == R(x+level,p,d,1)[0]:
                    level += 1
                assert R(x,p,d,level) <= body < R(x,p,d,level+1)
                tracked = c[-2:] == ((p,L),(p,bare))
                stack[x] = (p,level,tracked)
                if not tracked:
                    count['untracked'] += 1
            if stack[p] is not None:
                a, n, tracked = stack[p]
                assert price <= (named(a,d),)
                if price == (named(a,d),) and tracked:
                    tail = c[idx+1:]
                    assert all(s == a for s,_ in tail)
                    assert tail <= ((a,L),(a,bare))
                    if not tail:
                        count['empty'] += 1
                    elif tail == ((a,L),(a,bare)):
                        count['alias'] += 1
                        assert body < R(x,a,d,n)
                        if idx:
                            count['switched'] += 1
                    elif tail == ((a,L),):
                        count['middle'] += 1
                    else:
                        count['lower'] += 1
            if h[1]:
                check_body(h[1],d,j,count,stack)


def run_bt(D=3, runs=20, seed=1289):
    rng = Random(seed)
    count = Counter()
    for d in range(1,D+1):
        term = Fork(d,None)
        for j in range(7):
            root = term.run(j)
            assert root == bt_step(term.bt(),j)
            for _ in range(runs):
                b = root
                for _step in range(45):
                    if not b:
                        break
                    f = gr.encode(b,check=False)
                    check_body(f,d,j,count)
                    count['tables'] += 1
                    b = bt_step(b,rng.choice([0,0,1,1,2,2,3]))
                    n = len(tuple(_word(b)))
                    if n > 850:
                        break
                    if n > 120 or n > 6 and rng.random() < .07:
                        b = _prefix(b,rng.randint(1,n-1))
    return dict(count)


def Q(p):
    return w.extend((),p,0)


def run_y(D=2):
    result = Counter()
    for d in range(1,D+1):
        high = lambda p: w.extend((),p,d+1)
        ordinary = lambda p: w.extend((),p,d)

        def step(y, right, root, fee, via=None):
            top = len(y)-1
            delta = top-root
            def move(i):
                return i if i < root else i+delta
            new = cap(y,root,fee,1,via)
            chain = tuple(move(i) for i in right[:-1])
            assert chain[-1] < len(new)
            result['steps'] += 1
            return new[:chain[-1]+1], chain, move

        def verify_core(y, right, p):
            t = w.encode(y,check=False)
            assert right[-1] == len(y)-1
            for i,b in enumerate(right):
                assert t[b][p] >= high(p)
                for c in right[:i]:
                    assert t[b][c] >= Q(p)
            result['max_width'] = max(result['max_width'],len(y))
            return t

        for size in range(6+d, 9+d):
            for start in [1]:
                y = w.step(Fork(d,None).y(),size)
                p = 0
                right = tuple(range(1,len(y)))
                alpha = []
                for _ in range(start):
                    alpha.append(p)
                    y,right,move = step(y,right,p,high(p))
                    p = move(p)
                t = verify_core(y,right,p)
                z = p
                g, c = right[:2]
                for a in alpha:
                    assert all(t[u][a] >= ordinary(a) for u in right)
                y,right,move = step(y,right,p,high(p))
                p = move(p)
                t = verify_core(y,right,p)
                assert t[g][z] >= high(z)
                for u in (p,)+right:
                    assert t[u][z] >= ordinary(z)
                    assert t[u][g] >= Q(z) and t[u][c] >= Q(z)
                # 在新主界之前插一枚普通满额首块的槽。
                a = p
                y,right,move = step(y,right,p,high(p))
                p = move(p)
                t = verify_core(y,right,p)
                assert z < a < p and all(t[u][a] >= ordinary(a) for u in right)
                # 由首号 z 的一笔 F(z) 逐级延长到末次。
                H = ordinary(z)
                charges = []
                for i in range(d):
                    H = w.extend(H,right[i],d-i-1)
                    charges.append((right[i],H))
                # 在 z 处按 F(z) 移低，保留原位的非空模式。
                old = z
                y,right,move = step(y,right,z,ordinary(z))
                z, p, g = move(z), move(p), move(g)
                t = verify_core(y,right,p)
                assert t[g][z] >= high(z) and t[z][old] >= Q(old)
                assert all(t[u][z] >= ordinary(z) for u in right)
                assert all(t[u][g] >= Q(z) for u in right)
                _, profiles = w.packed(y,check=False)
                for r, h in charges:
                    assert profiles[r].floor(h) == h
                    assert all(t[u][r] >= h for u in (z,p)+right)
                    result['retained'] += 1
                # 仍能在旧、新两界之间取得一枚普通满额位置。
                slot = z
                y,right,move = step(y,right,z,high(z),g)
                z,p,g = move(z),move(p),move(g)
                t = verify_core(y,right,p)
                assert old < slot < z and t[g][z] >= high(z)
                assert all(t[u][slot] >= ordinary(slot) for u in right)
                assert all(t[u][z] >= ordinary(z) for u in right)
                assert all(t[u][r] >= h for r,h in charges for u in right)
                result['scripts'] += 1
    return dict(result)


if __name__ == '__main__':
    import sys
    print(run_y())
    print(run_bt(*map(int,sys.argv[1:])))
