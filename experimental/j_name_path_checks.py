"""在纯 J₂ 主干上附加弱降旧名链。"""

from itertools import combinations_with_replacement

from . import j_name_path as path


def words(size, length):
    for x in range(2, size + 1):
        for k in range(1, length + 1):
            for seq in combinations_with_replacement(range(1, x), k):
                yield x, seq[::-1]
                yield x, seq[::-1] + (0,)


def audit(size=4, length=4):
    pairs = {}
    for x, seq in words(size, length):
        t, y = path.pair(x, seq)
        assert path.invert(t) == y and path.predict(y) == t
        pairs[t] = y
        if len(seq) > 1 and seq[-1] and len(set(seq[1:])) == 1:
            s = seq[-1]
            coeff = path.coefficients(x, seq[0], s)
            assert len(coeff) == s + 4 + int(seq[0] + 1 == x)
            for k in range(1, len(seq)):
                assert y[-3 - len(seq) + k] == path.repeat_digit(x, seq[0], s, k)
    prev = ()
    for t in sorted(pairs):
        assert prev < pairs[t]
        prev = pairs[t]
    return len(pairs)


if __name__ == "__main__":
    print(audit())
