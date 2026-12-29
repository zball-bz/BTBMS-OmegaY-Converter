"""四点组末位的保留前缀重放。见 weak_payload.md。"""

from full import weak_y as w
from full.normal_y import normalize

from .single_bare import candidate


def branch(d, j):
    return w.step(candidate(d), j, check=False)


def frame(d, j, n):
    y = branch(d, j)
    table = w.encode(y, check=False)
    s = 1
    q = len(y) - 4
    u = q + 2
    ell = w.extend((), 0, 0)
    Q = w.extend((), s, 0)
    cut = tuple((Q if i == s else ell) if h else () for i, h in enumerate(table[-1]))
    assert w.bad_root(cut) == s and cut[u] == ell
    z = w.decode(table[:-1] + (cut,), check=False)
    assert z[:-1] == y[:-1] and z[-1] < y[-1]
    result = w.step(z, n, check=False)
    a = table[u]
    for k in range(1, n + 1):
        body = []
        for i in range(1, u + 1):
            row = tuple((ell if h else ()) for h in a) * k + (ell,)
            row += tuple(w.moved(h, 1, k * u) for h in table[i][1:])
            body.append(row)
        alt = w.encode(result, check=False)
        for i, c in enumerate(body, 1):
            assert alt[k * u + i] == c, (i, c, alt[k * u + i])
    return y, z, result


def check():
    for d in range(5):
        y = candidate(d)
        for j in range(8):
            a, b, v = frame(d, j, 4)
            assert normalize(a) < normalize(y)
    return True


if __name__ == "__main__":
    print(check())
