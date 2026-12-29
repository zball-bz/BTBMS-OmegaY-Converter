"""同一内列写两枚裸外名。"""

from experimental import multik as mk
from experimental.m_open import bare
from full import grades as bt
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step


def raw(d):
    a = mk.basic(d, 2)
    return a + (a[-1],)


def target(d):
    return bt.decode(((), ((0, (d, (((1, bare), (0, bare), (0, bare)),))),)))


def D(x, p, d, i):
    h = (d, ())
    for j in range(i, -1, -1):
        b = x + 2 * j
        a = p if j == 0 else b - 1
        h = d, (((b, bare), (a, bare)), ((b + 1, h),))
    return h


def branch(d, i):
    return ((), ((0, D(1, 0, d, i)),))


def rep(d, N):
    def pairs(p, k):
        x = p + 1
        g = p + 2
        u = p + 3
        t = p + 4
        a = p - 1 if k == N else p - 2
        l = 3 * k + 2
        H = ((g, bare), (p, bare))
        tail = (((u, D(t, u, d, l - 2)),),) + (pairs(t + 1, k - 1) if k else ())
        J = d, (H,) + tail
        return (
            ((a, D(p, a, d, l)),),
            ((p, D(x, p, d, l)),),
            ((x, D(g, p, d, l)), (x, J)),
        )

    return ((), ((0, D(1, 0, d, 3 * N + 3)),)) + pairs(2, N)


def raised(d):
    a = mk.basic(d, 2)
    return a[:-1] + (a[-1] + 1,)


def rep4(d, N):
    def pairs(p, k):
        x = p + 1
        g = p + 2
        u = p + 3
        a = p - 1
        l = 2 * k + 2
        H = ((g, bare), (p, bare))
        tail = pairs(u + 1, k - 1) if k else (((g, bare),),)
        J = d, (H,) + tail
        return (
            ((a, D(p, a, d, l)),),
            ((p, D(x, p, d, l)),),
            ((x, D(g, p, d, l)), (x, J)),
        )

    return ((), ((0, D(1, 0, d, 2 * N + 3)),)) + pairs(2, N)


if __name__ == "__main__":
    for d in range(3):
        print(d, raw(d), normalize(raw(d)), bt_standard(target(d)))
        for n in range(5):
            assert bt.decode(branch(d, n)) == bt_step(target(d), n + 1)
            assert bt_standard(bt.decode(rep(d, n)))
            assert bt_standard(bt.decode(rep4(d, n)))
        print(raised(d), normalize(raised(d)))
