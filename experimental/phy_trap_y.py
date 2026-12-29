"""压过同额发送者的候选 Y 端。直接用各实际父取得的最高地址写表。"""

from math import comb

from full import weak_y as raw


def h(i, d=0):
    return raw.extend((), i, d)


def after(v, x, d=1):
    return raw.extend(v, x, d) if d < raw.degree(v) else v


def entries(k, d, bad=False):
    L, B, P = h(0), h(1), h(2)
    e = [(), ((0, L),), ((1, B),)]

    def put(*r):
        z = len(e)
        e.append(r)
        return z

    def branch(v, x, body=None):
        put((x, v))
        put((x + 1, L), (x, after(v, x)))
        put((x + 2, L), (x, B)) if body is None else put((x + 2, L), (body, P))

    def straight(r, v):
        put((r, v))
        put((r + 1, v))
        branch(v, r + 2)

    for part in range(2):
        t = len(e) - 1
        r = t + 7
        assert not part or t == 4 * k + 19
        g0 = h(t, d + 2)
        q = h(t, d + 1)
        G = h(r, d + 2)
        straight(t, g0)
        put((t + 1, h(t)))
        put((t, q))
        straight(r, G)
        chain = [r + 1]
        for _ in range(k):
            i = put((chain[-1], q), (r, G))
            chain.append(i)
            branch(G, i)
        a = put((chain[-1], q))
        branch(q, a, chain[-1])
        if part == 0:
            put((2, P))
            continue
        for p in chain[-2:0:-1]:
            a = put((a + 1, L), (a, after(q, a, 0)), (p, q))
            branch(q, a, p)
        z = put((a + 1, L), (a, after(q, a, 0)), (r + 1, q), (r, G))
        branch(G, z)
        assert z == 12 * k + 32
        if bad:
            put((z, h(r)))
            put((r, G))
        else:
            first = put((z, q))
            branch(q, first)
    return e


def columns(k, d, bad=False):
    table = []
    profiles = []
    for segments in entries(k, d, bad):
        c = [()] * len(table)
        for father, top in segments:
            c[father] = top
            for i in range(father):
                c[i] = min(table[father][i], profiles[i].floor(top))
        c = tuple(c)
        value = raw._save(profiles, c, True)
        profiles.append(raw._profile(profiles, c, value))
        table.append(c)
    return tuple(table), profiles


def failures(A, P):
    out = []
    for z in range(3, len(A) - 1):
        for i in range(2, z):
            if A[z][:i] != A[i]:
                continue
            for j in range(z + 1, len(A)):
                predicted = raw._copy(P, A, A[j - z + i], i, z - i)
                if A[j] != predicted:
                    if A[j][::-1] > predicted[::-1]:
                        out.append((i, z, j))
                    break
    return out


def controllers(k, d, bad=False):
    """逐落点的最大返回根和首差步号。"""
    expected = {}
    M = 4 * k + 19
    expected[M] = (2, 4 * k + 16)
    for t in (2, M):
        u = t + 7
        q = t + 13
        for p in (t, u):
            for j, r, delta in [
                (1, p, 1),
                (2, p + 1, 2),
                (3, p + 2, 1),
                (4, p, 1),
                (5, 2, 1),
            ]:
                expected[p + j] = r, delta
        expected[t + 6] = t, 1
        expected[u] = t, 6
        for i in range(k):
            a = q + 4 * i
            expected[a] = (u + 1, 2) if not i else (a - 4, 4 * (k - i))
            expected[a + 1] = a, 1
            expected[a + 2] = u, 1
            expected[a + 3] = 2, 1
        for i in range(1 if t == 2 else k):
            a = q + 4 * k + 4 * i
            expected[a] = u, 1
            expected[a + 1] = a, 1
            expected[a + 2] = (t if d else a + 1), 1
            expected[a + 3] = t, 1
    z = 12 * k + 32
    expected[z] = 4 * k + 32, 4
    expected[z + 1] = z, 1
    expected[z + 2] = 4 * k + 26, 1
    expected[z + 3] = 2, 1
    expected[z + 4] = 4 * k + 26, 1
    if not bad:
        expected[z + 5] = z + 4, 1
        expected[z + 6] = (M if d else z + 5), 1
    return expected


def verify_controls(A, P, k, d, bad):
    expected = controllers(k, d, bad)
    assert set(expected) == set(range(3, len(A) - 1))
    for z, (i, n) in expected.items():
        r = next(root for root in range(z - 1, 1, -1) if A[z][:root] == A[root])
        assert i == r, (k, d, z, i, r)
        for j in range(z + 1, z + 1 + n):
            fc = raw._copy(P, A, A[j - z + i], i, z - i)
            if j < z + n:
                assert A[j] == fc
            elif bad and z == 12 * k + 32:
                assert A[j][::-1] > fc[::-1]
            else:
                assert A[j][::-1] < fc[::-1], (k, d, z, n, j)


def boundary(k, d):
    G, P = columns(k, d)
    A, C = columns(k, d, True)
    verify_controls(G, P, k, d, False)
    verify_controls(A, C, k, d, True)
    x = 4 * k + 32
    z = 12 * k + 32
    j = z + 4
    assert len(G) == z + 8 and len(A) == z + 6
    assert G[:j] == A[:j]
    assert not failures(G, P)
    assert failures(A, C) == [(x, z, j)]
    assert A[z][:x] == A[x]
    for i in (1, 2, 3):
        assert raw._copy(C, A, A[x + i], x, z - x) == A[z + i]
    forecast = raw._copy(C, A, A[x + 4], x, z - x)
    old = raw._save(C[:j], forecast, True)
    assert [i for i, (a, b) in enumerate(zip(forecast, A[j])) if a != b] == [x - 6, z]
    assert C[j].value == old + 1 and P[j].value == old - d - 3
    assert C[j + 1].value == 42 + 13 * d + 5 * comb(d, 2) + comb(d, 3)
    return tuple(t.value for t in P[2:]), tuple(t.value for t in C[2:])


if __name__ == "__main__":
    for k, d in [(2, 0), (2, 1), (5, 3), (7, 2)]:
        good, bad = boundary(k, d)
        print(k, d, len(good), len(bad), bad[-2:])
