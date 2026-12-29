"""一处局部界的重复移低与晚到达反例的临时访问。"""

from collections import Counter

from full.normal_y import normalize

from .ledge_v_port import _run
from .m_ceiling_check import motion, one


def pair(d):
    if type(d) is not int or d < 0:
        raise ValueError("次数不得为负")
    return (1, 2, d + 5, d + 8, d + 10, d + 11), (
        1,
        d + 3,
        d + 4,
        2,
        d + 5,
        d + 8,
        d + 10,
        d + 11,
    )


def test(top=3, depth=2):
    score = Counter()
    for d in range(top + 1):
        raw, standard = pair(d)
        assert normalize(raw, shortcuts=False) == standard
        y = _run(raw, 4 * depth + 5)
        assert y == raw[:-2] + (d + 10,) * (4 * depth + 6)
        p, g, u = 1, 2, 3
        bank = tuple(range(4, len(y) - 1))
        sites = []

        def advance(c, a, key):
            nonlocal p, g, u, bank, sites, y
            y, tab, f = motion(y, c, a, key, bank[-1], score)
            p, g, u = f(p), f(g), f(u)
            bank = tuple(map(f, bank[:-1]))
            sites = [(f(s), f(v)) for s, v in sites]
            assert (
                tab[g][p] == one(p, d + 1)
                and tab[u][p] == one(p, 1)
                and tab[u][g] == one(0)
            )
            for j in bank + (len(y) - 1,):
                assert tab[j][p] == one(p) and tab[j][g] == tab[j][u] == one(0)
                for q, h in sites:
                    assert tab[j][q] >= one(q) and tab[j][h] == one(0)
            return tab

        for i in range(depth):
            witness = bank[-1]
            old_p, old_g = p, g
            tab = advance(u, len(y) - 1, one(0))
            assert witness < u
            assert tab[witness][g] == one(0) and not tab[u][witness]
            tab = advance(p, u, one(p, 1))
            assert tab[p][old_p] == one(old_p) and tab[p][old_g] == one(0)
            assert tab[witness][old_g] == one(0)
            sites.append((old_p, old_g))
            # 先恢复，随后在新旧界之间增加一个整块的实际槽。
            advance(u, len(y) - 1, one(0))
            x = p
            tab = advance(p, g, one(p, d + 1))
            assert old_g < x < p and tab[-1][x] == one(x, d)
            score["rounds"] += 1
            if not i:
                # 旧 J 的见证为 witness，晚到的 M 证据在右哨上。
                m = bank[-1]
                late, arr, h = motion(y, u, len(y) - 1, one(0), bank[-2], score)
                assert witness < m < h(u)
                issued, view, f = motion(
                    late, old_p, len(late) - 1, one(old_p), h(bank[-3]), score
                )
                assert f(m) > f(witness)
                assert view[f(old_g)][f(old_p)] == one(f(old_p), d + 1)
                assert view[-1][f(old_g)] == one(0)
                end, T, b = motion(
                    issued, f(old_g), len(issued) - 1, one(0), f(witness), score
                )
                assert f(m) < len(end) - 1
                assert T[b(f(old_g))][f(old_p)] == one(f(old_p), d + 1)
                assert T[f(m)][f(old_p)] >= one(f(old_p))
                score["late"] += 1
    return score


if __name__ == "__main__":
    print(test())
