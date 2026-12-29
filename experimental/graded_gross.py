"""全额表的路径式与最大返回。只从 Y 祖先表和实地址构造付费，不运行转换器。"""

from collections import Counter

from full import weak_y as w
from . import pulse_caps as pc, graded_gate as gate

DELTA = pc.price((((0, ()), (0, ())),), 0)
I = pc.price((((0, ()),),), 0)


def K(q, d):
    return DELTA * d + pc.price((((q + 1, ()), (q, ())),), q + 1)


def W(word):
    total = ()
    for _, fee in word:
        total = pc.raise_grade(total, fee)
    return total


def settle(items):
    out = []
    for q, fee in items:
        while out and out[-1][0] == q and out[-1][1] < fee:
            out.pop()
        out.append((q, fee))
    return tuple(out)


def earliest(h, q):
    if w.root(h) < q:
        return w.extend(h, q, 0)
    return h[:-2] + ((0, q, 0), w.END)


def experiment(h, mode=1):
    y = (1, 2) + h
    A = w.encode(y, check=False)
    R = w.rows(y, check=False)
    # 为每一枚由实际底父发出的低位登记一个价格，使用独立的两种开价和全裸价。
    # 只要求严格低于同一组的最高整次。
    rates = [{} for _ in A]
    nominal = []
    G = []
    widths = []
    for i, row in enumerate(R):
        if not row:
            nominal.append(())
            G.append(())
            widths.append(())
            continue
        p = row[0][1]
        rates[i] = dict(rates[p])
        for g, q in row:
            if p != q or not w.degree(g):
                continue
            low = earliest(g, q)
            if mode == 1:
                rates[i][low] = K(q, w.degree(g) - 1)
            elif mode == 2:
                rates[i][low] = DELTA * (w.degree(g) - 1) + I * (1 + (q + i) % 4)
        posted = []
        values = []
        prefix = ()
        for g, q in row:
            fee = DELTA * w.degree(g) if w.degree(g) else rates[i].get(g, ())
            posted.append((q, fee))
            prefix = pc.raise_grade(prefix, fee)
            values.append(prefix)
        nominal.append(tuple(posted))
        widths.append(tuple(values))
        G.append(settle(posted))

    def rest(v, Q):
        a = ()
        for k, (p, f) in enumerate(G[v]):
            a = pc.raise_grade(a, f)
            if a > Q:
                return G[v][k:]
        return ()

    c = Counter()
    for z, row in enumerate(R):
        for j, (cut, _) in enumerate(row):
            Q = widths[z][j]
            todo = [x for x, g in enumerate(A[z]) if g >= cut]
            visited = set()
            while todo:
                u = todo.pop()
                if u in visited:
                    continue
                visited.add(u)
                for (g, q), value in zip(R[u], widths[u]):
                    assert (value <= Q) == (g <= cut), (h, z, u, j, g)
                    c["threshold"] += 1
                want = settle(k for k, (g, q) in zip(nominal[u], R[u]) if g > cut)
                assert rest(u, Q) == want, (h, u, z, j)
                c["path"] += 1
                for x, v in enumerate(A[u]):
                    if v >= cut:
                        todo.append(x)
        root = gate.largest(A, z)
        for i in range(2, z):
            if not A[z][i]:
                continue
            k = next((j for j, (p, u) in enumerate(G[z]) if p < i), len(G[z]))
            assert k
            v = G[z][k - 1][0]
            Q = W(G[z][:k])
            while v > i:
                r = rest(v, Q)
                v = r[0][0] if r else -1
            if root == i:
                assert v == i, (h, i, z)
                c["maximum"] += 1
            if v == i:
                assert (G[z][k:] == rest(i, Q)) == (A[z][:i] == A[i]), (h, z, i)
                c["both"] += 1
    return c


def test(first=10, n=500, seed=675):
    c = Counter()
    for h in gate.samples(first, n, seed):
        for mode in range(3):
            c += experiment(h, mode)
            c["cases"] += 1
    return c


if __name__ == "__main__":
    import sys

    print(test(*map(int, sys.argv[1:])))
